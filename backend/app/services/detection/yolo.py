"""Real detectors backed by Ultralytics YOLO weights (best.pt). Loaded lazily."""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

from backend.app.core.config import get_settings
from backend.app.core.exceptions import InferenceError, InvalidModelError, ModelNotFoundError
from backend.app.core.logging import log_event
from backend.app.services.detection.base import BaseDetector, RawDetection

log = logging.getLogger("app.detection")


class YOLODetector(BaseDetector):
    name = "YOLO"
    mode = "real"

    def __init__(self, model_path: Path | None = None, device: str | None = None):
        s = get_settings()
        self.model_path = Path(model_path or s.model_file)
        self.device = device or s.device
        self.version = s.resolved_model_version
        self._model = None

    def is_ready(self):
        if not self.model_path.exists():
            return False, "Model file not found. See docs/MODEL_SETUP.md"
        return True, "model file present"

    def _load(self):
        if self._model is not None:
            return self._model
        if not self.model_path.exists():
            log_event(log, "model_failed", reason="missing_file")
            raise ModelNotFoundError("Trained model not found. Place best.pt at the configured MODEL_PATH (see docs/MODEL_SETUP.md).")
        try:
            from ultralytics import YOLO  # optional dependency
        except ImportError:
            raise InvalidModelError("The 'ultralytics' package is not installed. Run: pip install ultralytics torch")
        try:
            self._model = YOLO(str(self.model_path))
        except Exception as exc:  # noqa: BLE001
            log_event(log, "model_failed", reason=type(exc).__name__)
            raise InvalidModelError("The model file could not be loaded. Check that it is a valid YOLO weights file.")
        log_event(log, "model_loaded", name=self.name, file=self.model_path.name)
        return self._model

    def _device_arg(self):
        if self.device != "auto":
            return self.device
        try:
            import torch
            return 0 if torch.cuda.is_available() else "cpu"  # CPU fallback
        except ImportError:
            return "cpu"

    def predict(self, image: np.ndarray, conf_threshold: float, iou_threshold: float) -> list[RawDetection]:
        model = self._load()
        s = get_settings()
        try:
            res = model.predict(image, conf=conf_threshold, iou=iou_threshold, device=self._device_arg(), verbose=False)[0]
        except Exception as exc:  # noqa: BLE001
            log_event(log, "inference_failed", reason=type(exc).__name__)
            raise InferenceError("Detection failed while running the model.")
        names = getattr(res, "names", {}) or {}
        out: list[RawDetection] = []
        for b in res.boxes:
            cid = int(b.cls.item())
            # Class names come from configs/classes.json (the mapping you control).
            cfg = next((c for c in s.classes if c.id == cid), None)
            cname = cfg.name if cfg else str(names.get(cid, f"class_{cid}"))
            x1, y1, x2, y2 = (float(v) for v in b.xyxy[0].tolist())
            out.append(RawDetection(cid, cname, float(b.conf.item()), x1, y1, x2, y2))
        return out


class SDFYOLOv8Detector(YOLODetector):
    """The research model (SDF-YOLOv8). Uses the same weights interface; swap in custom
    modules here if your network needs them to load."""
    name = "SDF-YOLOv8"
