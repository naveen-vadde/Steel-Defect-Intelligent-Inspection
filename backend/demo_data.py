"""Generates the DEMO dataset: synthetic steel-like textures with drawn defects.
All images are synthetic (source=demo) and are NOT original research images."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

import cv2
import numpy as np

from backend.app.core.config import get_settings
from backend.app.services.detection.mock import image_hash

DEMO = get_settings().data_root_path
SIZE = 400
OPERATORS = ["A. Rahman", "S. Iyer", "M. Costa", "L. Chen"]
LINES = ["Line 1", "Line 2", "Line 3"]


def _base(rng: np.random.Generator) -> np.ndarray:
    g = rng.normal(128, 14, (SIZE, SIZE)).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    streak = cv2.GaussianBlur(rng.normal(0, 18, (SIZE, 1)).astype(np.float32), (0, 0), 3)
    g += np.tile(streak, (1, SIZE))
    g += cv2.GaussianBlur(rng.normal(0, 30, (SIZE, SIZE)).astype(np.float32), (0, 0), 40) * 3
    g = np.clip(g, 0, 255).astype(np.uint8)
    return cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)


def _draw(img, cls: str, box, rng):
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    ov = img.copy()
    if cls == "scratches":
        for _ in range(int(rng.integers(2, 5))):
            p = (int(x1 + rng.uniform(0, 0.2) * w), int(y1 + rng.uniform(0, 1) * h))
            q = (int(x2 - rng.uniform(0, 0.2) * w), int(y1 + rng.uniform(0, 1) * h))
            cv2.line(ov, p, q, (60, 60, 60), 1, cv2.LINE_AA)
        cv2.addWeighted(ov, 0.8, img, 0.2, 0, img)
    elif cls == "crazing":
        for _ in range(int(w * h / 60)):
            p = (int(rng.uniform(x1, x2)), int(rng.uniform(y1, y2)))
            a = rng.uniform(0, 6.28)
            q = (int(p[0] + 14 * np.cos(a)), int(p[1] + 14 * np.sin(a)))
            cv2.line(ov, p, q, (85, 85, 85), 1, cv2.LINE_AA)
        cv2.addWeighted(ov, 0.6, img, 0.4, 0, img)
    elif cls == "inclusion":
        for _ in range(int(rng.integers(5, 9))):
            c = (int(rng.uniform(x1, x2)), int(rng.uniform(y1, y2)))
            cv2.ellipse(ov, c, (int(rng.uniform(3, w / 6)), int(rng.uniform(2, h / 8))), rng.uniform(0, 180), 0, 360, (45, 50, 55), -1)
        cv2.addWeighted(ov, 0.85, img, 0.15, 0, img)
    elif cls == "patches":
        m = np.zeros(img.shape[:2], np.uint8)
        pts = np.array([[x1 + rng.uniform(0, 0.3) * w, y1 + rng.uniform(0, 0.3) * h], [x2 - rng.uniform(0, 0.2) * w, y1 + rng.uniform(0, 0.2) * h],
                        [x2 - rng.uniform(0, 0.2) * w, y2 - rng.uniform(0, 0.3) * h], [x1 + rng.uniform(0, 0.2) * w, y2 - rng.uniform(0, 0.2) * h]], np.int32)
        cv2.fillPoly(m, [pts], 255)
        m = cv2.GaussianBlur(m, (0, 0), 3)[..., None] / 255.0
        img[:] = (img * (1 - 0.55 * m) + 40 * 0.55 * m).astype(np.uint8)
    elif cls == "pitted_surface":
        for _ in range(int(w * h / 45)):
            c = (int(rng.uniform(x1, x2)), int(rng.uniform(y1, y2)))
            cv2.circle(ov, c, int(rng.integers(1, 3)), (35, 35, 35), -1)
        cv2.addWeighted(ov, 0.85, img, 0.15, 0, img)
    elif cls == "rolled-in_scale":
        for _ in range(int(rng.integers(8, 14))):
            c = (int(rng.uniform(x1, x2)), int(rng.uniform(y1, y2)))
            cv2.ellipse(ov, c, (int(rng.uniform(4, w / 5)), int(rng.uniform(2, 6))), rng.uniform(-20, 20), 0, 360, (70, 80, 95), -1)
        cv2.addWeighted(ov, 0.7, img, 0.3, 0, img)


def _specs(n: int):
    """Deterministic list of demo samples. Defect-free samples included; severity emerges from sizes."""
    rng = np.random.default_rng(2024)
    classes = [c.name for c in get_settings().classes]
    specs = []
    for i in range(n):
        k = int(rng.choice([0, 1, 1, 2, 3], p=[0.17, 0.35, 0.2, 0.18, 0.10]))
        dets = []
        for _ in range(k):
            cls = classes[int(rng.integers(0, len(classes)))]
            scale = float(rng.choice([0.08, 0.14, 0.22, 0.34], p=[0.35, 0.3, 0.2, 0.15]))
            bw, bh = scale * SIZE * rng.uniform(0.8, 1.4), scale * SIZE * rng.uniform(0.6, 1.2)
            bw, bh = min(bw, SIZE * 0.6), min(bh, SIZE * 0.6)
            x1, y1 = rng.uniform(8, SIZE - bw - 8), rng.uniform(8, SIZE - bh - 8)
            dets.append({"class_name": cls, "bbox": [x1, y1, x1 + bw, y1 + bh],
                         "confidence": round(float(rng.uniform(0.52, 0.97)), 2)})
        specs.append({"seed": 1000 + i, "detections": dets})
    return specs


def generate(n: int = 48) -> list[dict]:
    """Create images + annotations + index.json + inspection metadata. Idempotent and deterministic."""
    for sub in ("images", "annotations", "inspections", "users"):
        (DEMO / sub).mkdir(parents=True, exist_ok=True)
    from backend.app.models.entities import utcnow
    now = utcnow().replace(hour=15, minute=0, second=0, microsecond=0)
    index, records = {}, []
    brng = np.random.default_rng(7)
    for i, spec in enumerate(_specs(n), 1):
        rng = np.random.default_rng(spec["seed"])
        img = _base(rng)
        for d in spec["detections"]:
            _draw(img, d["class_name"], d["bbox"], rng)
        name = f"demo_{i:03d}.jpg"
        path = DEMO / "images" / name
        cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        stored = cv2.imread(str(path))
        norm = [{"class_name": d["class_name"], "confidence": d["confidence"],
                 "bbox": [v / SIZE for v in d["bbox"]]} for d in spec["detections"]]
        index[image_hash(stored)] = norm
        # YOLO-format label + json annotation
        cls_ids = {c.name: c.id for c in get_settings().classes}
        yolo = [f"{cls_ids[d['class_name']]} {(d['bbox'][0]+d['bbox'][2])/2/SIZE:.6f} {(d['bbox'][1]+d['bbox'][3])/2/SIZE:.6f} "
                f"{(d['bbox'][2]-d['bbox'][0])/SIZE:.6f} {(d['bbox'][3]-d['bbox'][1])/SIZE:.6f}" for d in spec["detections"]]
        (DEMO / "annotations" / f"demo_{i:03d}.txt").write_text("\n".join(yolo), encoding="utf-8")
        days_ago = int((n - i) * 55 / n) + int(brng.integers(0, 2))
        ts = now - timedelta(days=days_ago, hours=int(brng.integers(0, 9)), minutes=int(brng.integers(0, 60)))
        records.append({"code": f"INS-{i:06d}", "image": name, "created_at": ts.isoformat(),
                        "operator": OPERATORS[int(brng.integers(0, len(OPERATORS)))],
                        "batch": f"B-{ts.strftime('%y%m')}-{(i % 4) + 1:02d}", "line": LINES[i % len(LINES)],
                        "source": "demo"})
    (DEMO / "annotations" / "index.json").write_text(json.dumps(index), encoding="utf-8")
    (DEMO / "inspections" / "inspections.json").write_text(json.dumps(records, indent=1), encoding="utf-8")
    (DEMO / "users" / "users.json").write_text(json.dumps(
        [{"note": "Demo user is created from DEMO_USER_EMAIL / DEMO_USER_PASSWORD in .env (development only)."}], indent=1))
    return records
