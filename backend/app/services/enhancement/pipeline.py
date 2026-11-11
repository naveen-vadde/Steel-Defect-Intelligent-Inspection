"""Configurable image enhancement. The original image is never modified (works on copies)."""
from __future__ import annotations

import cv2
import numpy as np
from pydantic import BaseModel, Field


class EnhancementConfig(BaseModel):
    resize_max: int | None = Field(None, ge=64, le=4096, description="Resize so the longest side equals this")
    normalize: bool = False
    clahe: bool = True
    clahe_clip: float = Field(2.0, ge=0.5, le=10)
    denoise: bool = True
    denoise_strength: int = Field(5, ge=1, le=20)
    sharpen: bool = True
    sharpen_amount: float = Field(0.8, ge=0.0, le=3.0)
    brightness: int = Field(0, ge=-100, le=100)
    contrast: float = Field(1.0, ge=0.5, le=2.0)

    def operations(self) -> list[str]:
        ops = []
        if self.resize_max: ops.append(f"resize({self.resize_max})")
        if self.normalize: ops.append("normalize")
        if self.clahe: ops.append(f"clahe({self.clahe_clip})")
        if self.denoise: ops.append(f"denoise({self.denoise_strength})")
        if self.sharpen: ops.append(f"sharpen({self.sharpen_amount})")
        if self.brightness or self.contrast != 1.0: ops.append("brightness/contrast")
        return ops


class EnhancementPipeline:
    def apply(self, image: np.ndarray, cfg: EnhancementConfig) -> np.ndarray:
        img = image.copy()
        if cfg.resize_max:
            h, w = img.shape[:2]
            scale = cfg.resize_max / max(h, w)
            if scale != 1:
                interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
                img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=interp)
        if cfg.normalize:
            img = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX)
        if cfg.denoise:
            img = cv2.fastNlMeansDenoisingColored(img, None, cfg.denoise_strength, cfg.denoise_strength, 5, 15)
        if cfg.clahe:
            lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            l = cv2.createCLAHE(clipLimit=cfg.clahe_clip, tileGridSize=(8, 8)).apply(l)
            img = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
        if cfg.sharpen and cfg.sharpen_amount > 0:
            blur = cv2.GaussianBlur(img, (0, 0), 1.5)
            img = cv2.addWeighted(img, 1 + cfg.sharpen_amount, blur, -cfg.sharpen_amount, 0)
        if cfg.brightness or cfg.contrast != 1.0:
            img = cv2.convertScaleAbs(img, alpha=cfg.contrast, beta=cfg.brightness)
        return img
