"""Upload validation and safe on-disk image storage."""
from __future__ import annotations

import io
import uuid
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppError, ImageProcessingError, InvalidImageError

ALLOWED_EXT = {".jpg", ".jpeg", ".png"}
ALLOWED_MIME = {"image/jpeg", "image/png", "image/jpg"}
MAX_SIDE = 8000


def validate_and_decode(filename: str, content_type: str | None, data: bytes) -> np.ndarray:
    s = get_settings()
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise InvalidImageError("Unsupported file type. Upload a .jpg, .jpeg or .png image.")
    if content_type and content_type.lower() not in ALLOWED_MIME:
        raise InvalidImageError("Unsupported content type. Upload a JPEG or PNG image.")
    if not data:
        raise InvalidImageError("The uploaded file is empty.")
    if len(data) > s.max_upload_mb * 1024 * 1024:
        raise AppError(f"File is larger than the {s.max_upload_mb} MB limit.", "FILE_TOO_LARGE", 413)
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            if im.format not in ("JPEG", "PNG"):
                raise InvalidImageError("File content is not a JPEG or PNG image.")
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise InvalidImageError("The image is corrupt or unreadable.")
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise InvalidImageError("The image is corrupt or unreadable.")
    h, w = img.shape[:2]
    if min(h, w) < 32 or max(h, w) > MAX_SIDE:
        raise InvalidImageError(f"Image dimensions must be between 32 and {MAX_SIDE} pixels.")
    return img


def safe_name(ext: str = ".png") -> str:
    return f"{uuid.uuid4().hex}{ext}"


class ImageStore:
    """Stores images under uploads/<inspection_code>/. Server generates all filenames."""

    def __init__(self):
        self.root = get_settings().uploads_path.resolve()

    def resolve(self, rel: str) -> Path:
        p = (self.root / rel).resolve()
        if self.root not in p.parents and p != self.root:
            raise AppError("Invalid file path.", "INVALID_PATH", 400)
        return p

    def save(self, code: str, kind: str, img: np.ndarray) -> str:
        folder = self.root / code
        folder.mkdir(parents=True, exist_ok=True)
        # originals are stored losslessly so the evidence image is never degraded
        ext, params = (".png", []) if kind == "original" else (".jpg", [cv2.IMWRITE_JPEG_QUALITY, 92])
        rel = f"{code}/{kind}_{uuid.uuid4().hex[:8]}{ext}"
        ok = cv2.imwrite(str(self.resolve(rel)), img, params)
        if not ok:
            raise ImageProcessingError("Could not store the image.")
        return rel

    def read(self, rel: str) -> np.ndarray:
        img = cv2.imread(str(self.resolve(rel)), cv2.IMREAD_COLOR)
        if img is None:
            raise ImageProcessingError("Stored image could not be read.")
        return img

    def delete_folder(self, code: str) -> None:
        import shutil
        folder = self.resolve(code)
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)


SEVERITY_COLORS_BGR = {"low": (94, 197, 34), "medium": (11, 158, 245), "high": (22, 115, 249), "critical": (68, 68, 239)}


def draw_annotations(img: np.ndarray, detections: list[dict], display) -> np.ndarray:
    out = img.copy()
    for d in detections:
        color = SEVERITY_COLORS_BGR.get(d["severity"], (200, 200, 200))
        p1, p2 = (int(d["x1"]), int(d["y1"])), (int(d["x2"]), int(d["y2"]))
        cv2.rectangle(out, p1, p2, color, 2)
        label = f"{display(d['class_name'])} {d['confidence']:.2f} {d['severity'].upper()}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        y0 = max(p1[1] - th - 6, 0)
        cv2.rectangle(out, (p1[0], y0), (p1[0] + tw + 6, y0 + th + 6), color, -1)
        cv2.putText(out, label, (p1[0] + 3, y0 + th + 1), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (20, 20, 20), 1, cv2.LINE_AA)
    return out
