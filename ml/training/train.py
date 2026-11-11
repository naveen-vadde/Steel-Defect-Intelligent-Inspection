"""Train a YOLO-family detector on the processed dataset (requires: pip install ultralytics torch).

    python -m ml.training.train --model yolov8n.pt --epochs 100
    python -m ml.training.train --model path/to/sdf-yolov8.yaml --epochs 200 --install

For the SDF-YOLOv8 research network pass your own model YAML (and make sure any custom modules are
importable). Nothing here reports performance: run ml.evaluation.evaluate afterwards.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "processed" / "dataset.yaml")
    ap.add_argument("--model", default="yolov8n.pt", help="weights (.pt) or model definition (.yaml)")
    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default="auto", help="auto | cpu | 0")
    ap.add_argument("--project", type=Path, default=ROOT / "runs")
    ap.add_argument("--name", default="sdf-yolov8")
    ap.add_argument("--install", action="store_true", help="copy best.pt to models/production/sdf-yolov8/ when done")
    a = ap.parse_args(argv)
    if not a.data.exists():
        raise SystemExit(f"{a.data} not found. Run: python -m ml.training.prepare_dataset")
    try:
        from ultralytics import YOLO
        import torch
    except ImportError:
        raise SystemExit("Install training dependencies first: pip install ultralytics torch")
    device = a.device
    if device == "auto":
        device = 0 if torch.cuda.is_available() else "cpu"
        print(f"Using device: {device}" + (" (CUDA not available, CPU fallback is slow)" if device == "cpu" else ""))
    model = YOLO(a.model)
    model.train(data=str(a.data), epochs=a.epochs, imgsz=a.imgsz, batch=a.batch, device=device,
                project=str(a.project), name=a.name, exist_ok=True)
    best = a.project / a.name / "weights" / "best.pt"
    print(f"Training finished. Weights: {best}")
    if a.install and best.exists():
        dest = ROOT / "models" / "production" / "sdf-yolov8"
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(best, dest / "best.pt")
        print(f"Installed to {dest / 'best.pt'}. Set DETECTION_MODE=real in .env.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
