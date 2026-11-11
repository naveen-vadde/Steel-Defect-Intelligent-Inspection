"""Dashboard aggregations. All values come from the database; labelled by data source."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.models.entities import Detection, Inspection, utcnow

SEV_ORDER = ["low", "medium", "high", "critical"]


class DashboardService:
    def __init__(self, db: Session):
        self.db = db
        self.s = get_settings()

    def _label(self) -> dict:
        demo = self.s.data_mode == "demo"
        return {"data_source": self.s.mode_label, "is_demo": demo,
                "note": "Demo metrics: simulated data, not model performance." if demo else ""}

    def summary(self) -> dict:
        done = Inspection.status == "completed"
        total = self.db.scalar(select(func.count()).where(done)) or 0
        defects = self.db.scalar(select(func.coalesce(func.sum(Inspection.total_defects), 0)).where(done)) or 0
        clean = self.db.scalar(select(func.count()).where(done, Inspection.total_defects == 0)) or 0
        critical = self.db.scalar(select(func.count(Detection.id)).where(Detection.severity == "critical")) or 0
        avg_conf = self.db.scalar(select(func.avg(Detection.confidence))) or 0
        avg_ms = self.db.scalar(select(func.avg(Inspection.processing_ms)).where(done)) or 0
        return {
            "total_inspections": total, "defects_detected": int(defects), "defect_free": clean,
            "critical_defects": critical, "average_confidence": round(float(avg_conf), 4),
            "average_inspection_ms": round(float(avg_ms), 1),
            "quality": self._quality(total, clean, critical),
            "system": {"detection_mode": self.s.detection_mode, "data_mode": self.s.data_mode},
            **self._label()}

    def _quality(self, total: int, clean: int, critical: int) -> dict:
        if total == 0:
            return {"label": "No data", "score": None, "method": "Demo calculation"}
        recent = self.db.scalars(select(Inspection).where(Inspection.status == "completed")
                                 .order_by(Inspection.created_at.desc()).limit(50)).all()
        n = len(recent)
        score = 100 * sum({"PASS": 1.0, "REVIEW": 0.5}.get(i.verdict, 0.0) for i in recent) / n
        crit = sum(1 for i in recent if i.highest_severity == "critical") / n
        label = "Critical" if crit >= 0.15 or score < 40 else "Warning" if score < 65 else "Good" if score < 85 else "Excellent"
        return {"label": label, "score": round(score, 1), "window": f"last {n} inspections",
                "method": "Demo calculation: PASS=1, REVIEW=0.5, FAIL=0, averaged"}

    def defects(self) -> dict:
        rows = dict(self.db.execute(select(Detection.class_name, func.count()).group_by(Detection.class_name)).all())
        items = [{"class_name": c.name, "display": c.display, "count": rows.get(c.name, 0)} for c in self.s.classes]
        return {"items": items, **self._label()}

    def severity(self) -> dict:
        rows = dict(self.db.execute(select(Detection.severity, func.count()).group_by(Detection.severity)).all())
        return {"items": [{"severity": s, "count": rows.get(s, 0)} for s in SEV_ORDER], **self._label()}

    def trends(self, period: str = "daily") -> dict:
        now = utcnow()
        span = {"daily": 14, "weekly": 12, "monthly": 6}.get(period, 14)
        step = {"daily": 1, "weekly": 7, "monthly": 30}.get(period, 1)
        start = (now - timedelta(days=span * step)).replace(hour=0, minute=0, second=0, microsecond=0)
        rows = self.db.scalars(select(Inspection).where(Inspection.created_at >= start,
                                                        Inspection.status == "completed")).all()
        buckets: dict[int, dict] = defaultdict(lambda: {"inspections": 0, "defects": 0})
        for r in rows:
            idx = min(int((r.created_at - start).total_seconds() // (86400 * step)), span - 1)
            buckets[idx]["inspections"] += 1
            buckets[idx]["defects"] += r.total_defects
        points = []
        for i in range(span):
            d = start + timedelta(days=i * step)
            label = d.strftime("%d %b") if period != "monthly" else d.strftime("%b %Y")
            points.append({"label": label, **buckets.get(i, {"inspections": 0, "defects": 0})})
        return {"period": period, "points": points, **self._label()}

    def recent(self, limit: int = 8) -> list[Inspection]:
        return list(self.db.scalars(select(Inspection).order_by(Inspection.created_at.desc()).limit(limit)))

    def analytics(self) -> dict:
        """Class x severity matrix and per-operator / per-batch stats."""
        matrix: dict[str, Counter] = defaultdict(Counter)
        for cls, sev in self.db.execute(select(Detection.class_name, Detection.severity)).all():
            matrix[cls][sev] += 1
        cls_sev = [{"class_name": c.name, "display": c.display, **{s: matrix[c.name][s] for s in SEV_ORDER}}
                   for c in self.s.classes]
        batches = []
        for code, n, d in self.db.execute(
                select(Inspection.batch_id, func.count(), func.sum(Inspection.total_defects)).group_by(Inspection.batch_id)).all():
            batches.append((code, n, int(d or 0)))
        from backend.app.models.entities import Batch
        bmap = {b.id: b.code for b in self.db.scalars(select(Batch))}
        batch_rows = [{"batch": bmap.get(i, "Unassigned"), "inspections": n, "defects": d,
                       "defects_per_inspection": round(d / n, 2) if n else 0} for i, n, d in batches]
        ops = [{"operator": o or "Unknown", "inspections": n} for o, n in
               self.db.execute(select(Inspection.operator, func.count()).group_by(Inspection.operator)).all()]
        return {"class_severity": cls_sev, "batches": sorted(batch_rows, key=lambda x: x["batch"]),
                "operators": ops, **self._label()}
