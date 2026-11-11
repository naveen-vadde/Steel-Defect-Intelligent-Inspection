"""Evaluate a trained model on the held-out test split. Writes REAL measured metrics only.

    python -m ml.evaluation.evaluate --weights models/production/sdf-yolov8/best.pt
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--weights", type=Path, default=ROOT / "models" / "production" / "sdf-yolov8" / "best.pt")
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "processed" / "dataset.yaml")
    ap.add_argument("--split", default="test", choices=["val", "test"])
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--out", type=Path, default=ROOT / "ml" / "evaluation" / "results" / "metrics.json")
    a = ap.parse_args(argv)
    for p in (a.weights, a.data):
        if not p.exists():
            raise SystemExit(f"Not found: {p}")
    try:
        from ultralytics import YOLO
    except ImportError:
        raise SystemExit("Install: pip install ultralytics torch")
    m = YOLO(str(a.weights)).val(data=str(a.data), split=a.split, imgsz=a.imgsz)
    out = {"weights": str(a.weights), "split": a.split, "precision": float(m.box.mp), "recall": float(m.box.mr),
           "mAP50": float(m.box.map50), "mAP50_95": float(m.box.map),
           "per_class_mAP50_95": {str(k): float(v) for k, v in zip(m.box.ap_class_index, m.box.maps[m.box.ap_class_index])},
           "note": "Measured on your dataset by this script. Not a published or demo value."}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
