"""Stateless processing endpoints: enhancement preview, raw detection, camera frames."""
import base64
import json
import time

import cv2
from fastapi import APIRouter, Depends, File, Form, UploadFile

from backend.app.api.deps import current_user, detector_dep, inspection_service
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppError
from backend.app.models.entities import User
from backend.app.schemas.common import ok
from backend.app.services.camera.processor import decode_frame, reset_session, session_for
from backend.app.services.detection.base import BaseDetector
from backend.app.services.enhancement.pipeline import EnhancementConfig, EnhancementPipeline
from backend.app.services.inspection_service import InspectionService, enrich_detections, summarize
from backend.app.services.media import validate_and_decode
from backend.app.services.severity.classifier import RuleBasedSeverity

enh_router = APIRouter(prefix="/enhancement", tags=["Enhancement"])
det_router = APIRouter(prefix="/detection", tags=["Detection"])
cam_router = APIRouter(prefix="/camera", tags=["Camera"])


def _data_url(img) -> str:
    ok_, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()


def _parse_cfg(raw: str | None) -> EnhancementConfig:
    try:
        return EnhancementConfig(**json.loads(raw)) if raw else EnhancementConfig()
    except (ValueError, TypeError):
        raise AppError("Enhancement settings are invalid.", "VALIDATION_ERROR", 422)


@enh_router.post("/process", summary="Preview enhancement (original is never modified)")
async def enhance(file: UploadFile = File(...), config: str | None = Form(None), user: User = Depends(current_user)):
    img = validate_and_decode(file.filename or "", file.content_type, await file.read())
    cfg = _parse_cfg(config)
    out = EnhancementPipeline().apply(img, cfg)
    return ok({"enhanced": _data_url(out), "operations": cfg.operations(), "width": out.shape[1], "height": out.shape[0]},
              "Image enhanced")


def _detect(file_bytes_img, detector: BaseDetector, thr: float | None):
    s = get_settings()
    t0 = time.perf_counter()
    thr = thr or s.confidence_threshold
    raws = detector.predict(file_bytes_img, thr, s.iou_threshold)
    dets = enrich_detections(raws, file_bytes_img.shape, RuleBasedSeverity())
    for d in dets:
        d["display_name"] = s.display_name(d["class_name"])
    return dets, summarize(dets), round((time.perf_counter() - t0) * 1000, 1), thr


@det_router.post("/predict", summary="Run detection only (nothing is saved)")
async def predict(file: UploadFile = File(...), confidence: float | None = Form(None), user: User = Depends(current_user),
                  detector: BaseDetector = Depends(detector_dep)):
    img = validate_and_decode(file.filename or "", file.content_type, await file.read())
    dets, sm, ms, thr = _detect(img, detector, confidence)
    s = get_settings()
    return ok({"mode": s.mode_label, "model": detector.name, "model_version": detector.version, "threshold": thr,
               "width": img.shape[1], "height": img.shape[0], "detections": dets, "summary": sm,
               "processing_ms": ms, "severity_method": RuleBasedSeverity.method})


@cam_router.post("/inspect", summary="Inspect one camera frame (optionally save as an inspection)")
async def camera_inspect(file: UploadFile = File(...), confidence: float | None = Form(None), save: bool = Form(False),
                         user: User = Depends(current_user), detector: BaseDetector = Depends(detector_dep),
                         svc: InspectionService = Depends(inspection_service)):
    frame = decode_frame(await file.read())
    dets, sm, ms, thr = _detect(frame, detector, confidence)
    stats = session_for(user.id).tick(len(dets))
    saved = None
    if save:
        ins = svc.create(frame, "camera-capture.jpg", user)
        from backend.app.schemas.inspection import RunOptions
        svc.run(ins, RunOptions(enhance=False, confidence_threshold=thr))
        saved = ins.code
    s = get_settings()
    return ok({"mode": s.mode_label, "model": detector.name, "width": frame.shape[1], "height": frame.shape[0],
               "detections": dets, "summary": sm, "processing_ms": ms, "stats": stats, "saved_inspection": saved})


@cam_router.post("/reset", summary="Reset live camera session counters")
def camera_reset(user: User = Depends(current_user)):
    reset_session(user.id)
    return ok(None, "Camera session reset")
