from functools import lru_cache

from backend.app.core.config import get_settings
from backend.app.services.detection.base import BaseDetector
from backend.app.services.detection.mock import MockDetector
from backend.app.services.detection.yolo import SDFYOLOv8Detector


@lru_cache
def get_detector() -> BaseDetector:
    s = get_settings()
    if s.detection_mode == "real":
        d = SDFYOLOv8Detector()
        d.name = s.model_name
        return d
    return MockDetector()
