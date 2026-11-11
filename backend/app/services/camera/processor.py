"""Camera frame processing, kept separate from detection logic. Tracks session stats (FPS, counts)."""
from __future__ import annotations

import time
from collections import deque

import cv2
import numpy as np

from backend.app.core.exceptions import CameraError


def decode_frame(data: bytes) -> np.ndarray:
    if not data:
        raise CameraError("Empty camera frame received.")
    arr = np.frombuffer(data, np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise CameraError("Camera frame could not be decoded. Check the camera feed.")
    return frame


class CameraSessionStats:
    def __init__(self):
        self.times: deque[float] = deque(maxlen=20)
        self.inspections = 0
        self.defects = 0

    def tick(self, defect_count: int) -> dict:
        now = time.time()
        self.times.append(now)
        self.inspections += 1
        self.defects += defect_count
        fps = 0.0
        if len(self.times) > 1 and self.times[-1] > self.times[0]:
            fps = (len(self.times) - 1) / (self.times[-1] - self.times[0])
        return {"fps": round(fps, 1), "inspection_count": self.inspections, "defect_count": self.defects}


_sessions: dict[int, CameraSessionStats] = {}


def session_for(user_id: int) -> CameraSessionStats:
    return _sessions.setdefault(user_id, CameraSessionStats())


def reset_session(user_id: int) -> None:
    _sessions.pop(user_id, None)
