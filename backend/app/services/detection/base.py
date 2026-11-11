"""Detector abstraction. The API/UI never depends on a concrete detector."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass
class RawDetection:
    class_id: int
    class_name: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float


class BaseDetector(ABC):
    name: str = "BaseDetector"
    version: str = "0"
    mode: str = "mock"  # mock | real

    @abstractmethod
    def predict(self, image: np.ndarray, conf_threshold: float, iou_threshold: float) -> list[RawDetection]:
        """image: BGR uint8 HxWx3. Returns detections in pixel coordinates."""

    def is_ready(self) -> tuple[bool, str]:
        return True, "ready"

    def info(self) -> dict:
        ready, msg = self.is_ready()
        return {"name": self.name, "version": self.version, "mode": self.mode, "ready": ready, "message": msg}
