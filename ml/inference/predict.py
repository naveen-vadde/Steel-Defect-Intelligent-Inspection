"""Command-line inference using the same detector the web app uses (honours .env).

    python -m ml.inference.predict path/to/image.jpg [more images or folders]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--conf", type=float, default=None)
    a = ap.parse_args(argv)
    from backend.app.core.config import get_settings
    from backend.app.services.detection.factory import get_detector
    s, det = get_settings(), get_detector()
    print(f"# detector={det.name} mode={s.detection_mode.upper()} data_mode={s.mode_label}", file=sys.stderr)
    files = []
    for p in a.paths:
        files += sorted(x for x in p.rglob("*") if x.suffix.lower() in {".jpg", ".jpeg", ".png"}) if p.is_dir() else [p]
    for f in files:
        img = cv2.imread(str(f))
        if img is None:
            print(json.dumps({"file": str(f), "error": "unreadable image"}))
            continue
        res = det.predict(img, a.conf or s.confidence_threshold, s.iou_threshold)
        print(json.dumps({"file": str(f), "detections": [r.__dict__ for r in res]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
