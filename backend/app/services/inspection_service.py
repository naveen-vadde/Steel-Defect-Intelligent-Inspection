"""Orchestrates: validate -> enhance -> detect -> severity -> XAI -> persist."""
from __future__ import annotations

import logging
import time
from datetime import datetime

import numpy as np
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppError, NotFoundError
from backend.app.core.logging import log_event
from backend.app.models.entities import Batch, Detection, Inspection, InspectionImage, ModelVersion, User, utcnow
from backend.app.schemas.inspection import (BBox, DetectionOut, ImageRef, InspectionListItem, InspectionOut,
                                             ModelInfoOut, RunOptions, SummaryOut, XaiOut)
from backend.app.services.detection.base import BaseDetector, RawDetection
from backend.app.services.enhancement.pipeline import EnhancementPipeline
from backend.app.services.media import ImageStore, draw_annotations
from backend.app.services.severity.classifier import (RuleBasedSeverity, SeverityClassifier, highest, level_rank,
                                                      quality_from)
from backend.app.services.xai.explainer import BaseExplainer, get_explainer

log = logging.getLogger("app.inspection")


def enrich_detections(raws: list[RawDetection], shape, classifier: SeverityClassifier) -> list[dict]:
    h, w = shape[:2]
    total = len(raws)
    out = []
    for r in raws:
        x1, y1 = max(0.0, r.x1), max(0.0, r.y1)
        x2, y2 = min(float(w), r.x2), min(float(h), r.y2)
        area = max(0.0, x2 - x1) * max(0.0, y2 - y1)
        ratio = area / float(w * h)
        sev = classifier.classify(r.class_name, r.confidence, ratio, total)
        out.append(dict(class_name=r.class_name, confidence=round(r.confidence, 4), x1=round(x1, 1), y1=round(y1, 1),
                        x2=round(x2, 1), y2=round(y2, 1), area=round(area, 1), area_ratio=round(ratio, 5),
                        severity=sev.level, severity_reason=sev.reason))
    return out


def summarize(dets: list[dict]) -> dict:
    hi = highest([d["severity"] for d in dets])
    quality, verdict = quality_from(hi)
    avg = round(sum(d["confidence"] for d in dets) / len(dets), 4) if dets else 0.0
    return dict(total=len(dets), highest=hi, avg=avg, quality=quality, verdict=verdict)


class InspectionService:
    def __init__(self, db: Session, detector: BaseDetector, explainer: BaseExplainer | None = None,
                 classifier: SeverityClassifier | None = None):
        self.db = db
        self.detector = detector
        self.explainer = explainer or get_explainer()
        self.classifier = classifier or RuleBasedSeverity()
        self.enhancer = EnhancementPipeline()
        self.store = ImageStore()
        self.s = get_settings()

    # ---------- creation ----------
    def _next_code(self) -> str:
        n = self.db.scalar(select(func.max(Inspection.id))) or 0
        return f"INS-{n + 1:06d}"

    def _model_version(self) -> ModelVersion:
        name, ver, mode = self.detector.name, self.detector.version, self.detector.mode
        mv = self.db.scalar(select(ModelVersion).where(ModelVersion.name == name, ModelVersion.version == ver))
        if not mv:
            mv = ModelVersion(name=name, version=ver, detection_mode=mode)
            self.db.add(mv)
            self.db.flush()
        return mv

    def _batch(self, code: str | None, line: str | None) -> Batch | None:
        if not code:
            return None
        b = self.db.scalar(select(Batch).where(Batch.code == code))
        if not b:
            b = Batch(code=code, production_line=line or "Line 1")
            self.db.add(b)
            self.db.flush()
        return b

    def create(self, image: np.ndarray, filename: str, user: User | None, operator: str | None = None,
               created_at: datetime | None = None, code: str | None = None) -> Inspection:
        h, w = image.shape[:2]
        ins = Inspection(code=code or self._next_code(), status="pending", data_source=self.s.data_mode,
                         detection_mode=self.detector.mode, operator=operator or (user.full_name if user else ""),
                         image_name=filename[:255], width=w, height=h, user_id=user.id if user else None,
                         confidence_threshold=self.s.confidence_threshold, created_at=created_at or utcnow())
        self.db.add(ins)
        self.db.flush()
        rel = self.store.save(ins.code, "original", image)
        ins.images.append(InspectionImage(kind="original", path=rel, source=self.s.data_mode))
        self.db.commit()
        log_event(log, "inspection_created", id=ins.code)
        return ins

    # ---------- pipeline ----------
    def run(self, ins: Inspection, opts: RunOptions) -> Inspection:
        log_event(log, "inspection_started", id=ins.code)
        t0 = time.perf_counter()
        try:
            original = self.store.read(self._path(ins, "original"))
            enhanced = None
            if opts.enhance:
                enhanced = self.enhancer.apply(original, opts.enhancement)
            source = enhanced if (opts.detect_on_enhanced and enhanced is not None) else original
            thr = opts.confidence_threshold or self.s.confidence_threshold
            raws = self.detector.predict(source, thr, self.s.iou_threshold)
            dets = enrich_detections(raws, source.shape, self.classifier)
            exp = self.explainer.explain(source, dets)
            annotated = draw_annotations(source, dets, self.s.display_name)

            self._clear_derived(ins)
            if enhanced is not None:
                ins.images.append(InspectionImage(kind="enhanced", path=self.store.save(ins.code, "enhanced", enhanced),
                                                  source=self.s.data_mode))
            ins.images.append(InspectionImage(kind="annotated", path=self.store.save(ins.code, "annotated", annotated),
                                              source=self.s.data_mode))
            if exp.heatmap_overlay is not None:
                ins.images.append(InspectionImage(kind="xai", path=self.store.save(ins.code, "xai", exp.heatmap_overlay),
                                                  source=self.s.data_mode))
            for d in list(ins.detections):
                self.db.delete(d)
            self.db.flush()
            for d in dets:
                ins.detections.append(Detection(**d))
            sm = summarize(dets)
            ins.model_version = self._model_version()
            ins.batch = self._batch(opts.batch_code, opts.production_line) or ins.batch
            ins.confidence_threshold = thr
            ins.enhancement_config = opts.enhancement.model_dump() if opts.enhance else None
            ins.total_defects, ins.highest_severity, ins.avg_confidence = sm["total"], sm["highest"], sm["avg"]
            ins.quality_status, ins.verdict = sm["quality"], sm["verdict"]
            ins.severity_method = self.classifier.method
            ins.xai_type, ins.xai_explanation = exp.explanation_type, exp.text
            ins.detection_mode = self.detector.mode
            ins.processing_ms = round((time.perf_counter() - t0) * 1000, 1)
            ins.status, ins.error_message = "completed", ""
            self.db.commit()
            log_event(log, "inspection_completed", id=ins.code, defects=sm["total"], ms=ins.processing_ms)
        except AppError as exc:
            self.db.rollback()
            ins = self.db.get(Inspection, ins.id)
            ins.status, ins.error_message = "failed", exc.message
            self.db.commit()
            raise
        return ins

    def _clear_derived(self, ins: Inspection) -> None:
        for im in list(ins.images):
            if im.kind != "original":
                try:
                    self.store.resolve(im.path).unlink(missing_ok=True)
                except OSError:
                    pass
                ins.images.remove(im)
        self.db.flush()

    @staticmethod
    def _path(ins: Inspection, kind: str) -> str:
        for im in ins.images:
            if im.kind == kind:
                return im.path
        raise NotFoundError(f"Image '{kind}' not available for this inspection.")

    # ---------- queries ----------
    def get(self, ident: str | int) -> Inspection:
        stmt = select(Inspection).options(selectinload(Inspection.detections), selectinload(Inspection.images),
                                          selectinload(Inspection.batch), selectinload(Inspection.model_version))
        stmt = stmt.where(Inspection.code == ident) if isinstance(ident, str) and not str(ident).isdigit() \
            else stmt.where(Inspection.id == int(ident))
        ins = self.db.scalar(stmt)
        if not ins:
            raise NotFoundError("Inspection not found.")
        return ins

    def image_path(self, ident, kind: str):
        ins = self.get(ident)
        return self.store.resolve(self._path(ins, kind))

    def delete(self, ident) -> None:
        ins = self.get(ident)
        code = ins.code
        self.db.delete(ins)
        self.db.commit()
        self.store.delete_folder(code)
        log_event(log, "inspection_deleted", id=code)

    def list(self, *, page=1, page_size=10, q=None, defect=None, severity=None, min_confidence=None,
             status=None, batch=None, operator=None, date_from=None, date_to=None, sort="newest"):
        stmt = select(Inspection).options(selectinload(Inspection.detections), selectinload(Inspection.batch))
        if q:
            like = f"%{q}%"
            stmt = stmt.outerjoin(Batch).where(or_(Inspection.code.ilike(like), Inspection.image_name.ilike(like),
                                                   Inspection.operator.ilike(like), Batch.code.ilike(like)))
        if defect:
            stmt = stmt.where(Inspection.id.in_(select(Detection.inspection_id).where(Detection.class_name == defect)))
        if severity:
            stmt = stmt.where(Inspection.highest_severity == severity)
        if min_confidence is not None:
            stmt = stmt.where(Inspection.avg_confidence >= min_confidence)
        if status:
            stmt = stmt.where(Inspection.status == status)
        if batch:
            stmt = stmt.where(Inspection.batch_id.in_(select(Batch.id).where(Batch.code == batch)))
        if operator:
            stmt = stmt.where(Inspection.operator == operator)
        if date_from:
            stmt = stmt.where(Inspection.created_at >= date_from)
        if date_to:
            stmt = stmt.where(Inspection.created_at < date_to)
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
        order = {"newest": Inspection.created_at.desc(), "oldest": Inspection.created_at.asc(),
                 "defects": Inspection.total_defects.desc(), "confidence": Inspection.avg_confidence.desc()}.get(
            sort, Inspection.created_at.desc())
        rows = self.db.scalars(stmt.order_by(order, Inspection.id.desc()).offset((page - 1) * page_size)
                               .limit(page_size)).unique().all()
        items = [self.to_list_item(r) for r in rows]
        return items, total

    def filter_options(self) -> dict:
        ops = [o for (o,) in self.db.execute(select(Inspection.operator).distinct()).all() if o]
        batches = [b for (b,) in self.db.execute(select(Batch.code).distinct()).all()]
        return {"operators": sorted(ops), "batches": sorted(batches),
                "defects": [{"name": c.name, "display": c.display} for c in self.s.classes],
                "severities": ["low", "medium", "high", "critical", "none"]}

    # ---------- mapping ----------
    def to_list_item(self, i: Inspection) -> InspectionListItem:
        return InspectionListItem(inspection_id=i.code, id=i.id, created_at=i.created_at, operator=i.operator,
                                  batch_code=i.batch.code if i.batch else None, image_name=i.image_name,
                                  status=i.status, total_defects=i.total_defects, highest_severity=i.highest_severity,
                                  average_confidence=i.avg_confidence, verdict=i.verdict, quality_status=i.quality_status,
                                  mode=i.data_source.upper(),
                                  defect_classes=sorted({d.class_name for d in i.detections}))

    def to_out(self, i: Inspection) -> InspectionOut:
        dets = [DetectionOut(id=d.id, class_name=d.class_name, display_name=self.s.display_name(d.class_name),
                             confidence=d.confidence, bbox=BBox(x1=d.x1, y1=d.y1, x2=d.x2, y2=d.y2), area=d.area,
                             area_ratio=d.area_ratio, severity=d.severity, severity_reason=d.severity_reason)
                for d in i.detections]
        mv = i.model_version
        ops = []
        if i.enhancement_config:
            from backend.app.services.enhancement.pipeline import EnhancementConfig
            ops = EnhancementConfig(**i.enhancement_config).operations()
        return InspectionOut(
            inspection_id=i.code, id=i.id, status=i.status, created_at=i.created_at, operator=i.operator,
            batch_code=i.batch.code if i.batch else None, production_line=i.batch.production_line if i.batch else None,
            image_name=i.image_name, width=i.width, height=i.height, mode=i.data_source.upper(),
            model=mv.name if mv else "Not run", model_version=mv.version if mv else "-",
            confidence_threshold=i.confidence_threshold, processing_ms=i.processing_ms, enhancement_ops=ops,
            detections=dets,
            summary=SummaryOut(total_defects=i.total_defects, highest_severity=i.highest_severity,
                               average_confidence=i.avg_confidence, quality_status=i.quality_status or "-",
                               verdict=i.verdict or "-"),
            images=[ImageRef(kind=im.kind, url=f"/api/v1/inspections/{i.code}/images/{im.kind}") for im in i.images],
            xai=XaiOut(explanation_type=i.xai_type, explanation=i.xai_explanation,
                       heatmap_available=any(im.kind == "xai" for im in i.images)),
            severity_method=i.severity_method, error_message=i.error_message)
