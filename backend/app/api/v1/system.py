from fastapi import APIRouter, Depends

from backend.app.api.deps import current_user, detector_dep
from backend.app.core.config import get_settings
from backend.app.models.entities import User
from backend.app.schemas.common import ok
from backend.app.services.detection.base import BaseDetector
from backend.app.services.enhancement.pipeline import EnhancementConfig

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/health", summary="Liveness probe (public)")
def health():
    s = get_settings()
    return ok({"status": "ok", "version": s.app_version, "data_mode": s.data_mode, "detection_mode": s.detection_mode,
               "demo_login_available": s.allow_demo_login and s.data_mode == "demo"})


@router.get("/config", summary="Non-sensitive runtime configuration")
def config(user: User = Depends(current_user), detector: BaseDetector = Depends(detector_dep)):
    s = get_settings()
    return ok({"app_name": s.app_name, "version": s.app_version, "data_mode": s.data_mode, "mode_label": s.mode_label,
               "detection_mode": s.detection_mode, "confidence_threshold": s.confidence_threshold,
               "iou_threshold": s.iou_threshold, "max_upload_mb": s.max_upload_mb,
               "classes": [c.model_dump() for c in s.classes], "model": detector.info(),
               "severity_method": "DEMO RULE-BASED", "enhancement_defaults": EnhancementConfig().model_dump(),
               "allowed_formats": [".jpg", ".jpeg", ".png"]})
