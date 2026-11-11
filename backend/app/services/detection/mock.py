"""MockDetector: works without any trained model. Output is SIMULATED (demo only).

If the image's SHA-256 is present in data/demo/annotations/index.json (seeded demo images) the
stored demo annotations are replayed so demo data is internally consistent. Any other image gets
deterministic pseudo-detections seeded by the image hash.
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from backend.app.core.config import ROOT, get_settings
from backend.app.services.detection.base import BaseDetector, RawDetection


@lru_cache
def _index(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def image_hash(image: np.ndarray) -> str:
    small = np.ascontiguousarray(image[::4, ::4])
    return hashlib.sha256(small.tobytes() + str(image.shape).encode()).hexdigest()


class MockDetector(BaseDetector):
    name = "MockDetector"
    version = "demo-0"
    mode = "mock"

    def __init__(self, annotation_index: Path | None = None):
        self.annotation_index = annotation_index or (get_settings().data_root_path / "annotations" / "index.json")

    def predict(self, image, conf_threshold, iou_threshold):
        s = get_settings()
        h, w = image.shape[:2]
        key = image_hash(image)
        known = _index(str(self.annotation_index)).get(key)
        classes = s.classes
        out: list[RawDetection] = []
        if known is not None:
            for d in known:
                cls = s.class_by_name(d["class_name"])
                if cls is None or d["confidence"] < conf_threshold:
                    continue
                x1, y1, x2, y2 = d["bbox"]
                out.append(RawDetection(cls.id, cls.name, float(d["confidence"]),
                                        x1 * w, y1 * h, x2 * w, y2 * h))
            return out
        rng = np.random.default_rng(int(key[:12], 16))
        n = int(rng.choice([0, 1, 1, 2, 3], p=[0.2, 0.3, 0.2, 0.2, 0.1]))
        for _ in range(n):
            cls = classes[int(rng.integers(0, len(classes)))]
            bw, bh = rng.uniform(0.08, 0.3) * w, rng.uniform(0.05, 0.25) * h
            x1, y1 = rng.uniform(0, w - bw), rng.uniform(0, h - bh)
            conf = float(np.round(rng.uniform(0.35, 0.96), 2))
            if conf >= conf_threshold:
                out.append(RawDetection(cls.id, cls.name, conf, float(x1), float(y1), float(x1 + bw), float(y1 + bh)))
        return out

    def info(self):
        d = super().info()
        d["message"] = "Simulated detections (demo). Not a trained model."
        return d
