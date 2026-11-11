"""Explainable-AI layer.

DemoExplainer       -> explanation_type "DEMO / SIMULATED" (Gaussian blobs, NOT model attention)
DetectionExplainer  -> explanation_type "MODEL DERIVED" (built only from real detection outputs, no heatmap)
Add a Grad-CAM/EigenCAM explainer returning "MODEL GENERATED" when the real model supports it.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import cv2
import numpy as np

from backend.app.core.config import get_settings


@dataclass
class Explanation:
    explanation_type: str
    text: str
    heatmap_overlay: np.ndarray | None = None


class BaseExplainer(ABC):
    @abstractmethod
    def explain(self, image: np.ndarray, detections: list[dict]) -> Explanation: ...


def _summary(detections: list[dict]) -> str:
    if not detections:
        return "No defect regions exceeded the confidence threshold."
    s = get_settings()
    parts = [f"{s.display_name(d['class_name'])} ({d['confidence']:.0%}, {d['severity']})" for d in detections[:6]]
    return "Flagged regions: " + "; ".join(parts) + "."


class DemoExplainer(BaseExplainer):
    def explain(self, image, detections):
        h, w = image.shape[:2]
        heat = np.zeros((h, w), np.float32)
        for d in detections:
            cx, cy = (d["x1"] + d["x2"]) / 2, (d["y1"] + d["y2"]) / 2
            sx, sy = max((d["x2"] - d["x1"]) / 2.2, 4), max((d["y2"] - d["y1"]) / 2.2, 4)
            ys, xs = np.mgrid[0:h, 0:w]
            heat += d["confidence"] * np.exp(-(((xs - cx) / sx) ** 2 + ((ys - cy) / sy) ** 2) / 2)
        overlay = None
        if len(detections):
            heat = np.clip(heat / max(heat.max(), 1e-6), 0, 1)
            cmap = cv2.applyColorMap((heat * 255).astype(np.uint8), cv2.COLORMAP_JET)
            overlay = cv2.addWeighted(image, 0.55, cmap, 0.45, 0)
            cv2.putText(overlay, "DEMO / SIMULATED", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        text = ("SIMULATED explanation (demo mode). The highlighted areas are generated from the demo "
                "detections, not from model attention. " + _summary(detections))
        return Explanation("DEMO / SIMULATED", text, overlay)


class DetectionExplainer(BaseExplainer):
    """Honest fallback for the real model until a CAM method is implemented."""

    def explain(self, image, detections):
        overlay = image.copy()
        for d in detections:
            cv2.rectangle(overlay, (int(d["x1"]), int(d["y1"])), (int(d["x2"]), int(d["y2"])), (0, 200, 255), 2)
        text = ("Explanation derived from the model's detection outputs (boxes and confidence). "
                "No attention heatmap is available yet. " + _summary(detections))
        return Explanation("MODEL DERIVED", text, overlay if detections else None)


def get_explainer() -> BaseExplainer:
    return DemoExplainer() if get_settings().detection_mode == "mock" else DetectionExplainer()
