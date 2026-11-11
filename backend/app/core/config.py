"""Environment-based configuration. All paths resolve relative to the project root."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


def _abs(p: str) -> Path:
    path = Path(p)
    return path if path.is_absolute() else (ROOT / path).resolve()


class ClassInfo(BaseModel):
    id: int
    name: str
    display: str
    severity_weight: int = 1


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    app_name: str = "Steel Defect Intelligent Inspection Platform"
    app_version: str = "1.0.0"
    environment: str = "development"

    data_mode: Literal["demo", "research", "production"] = "demo"
    data_root: str = "./data/demo"
    database_url: str = ""
    upload_directory: str = "./storage/uploads"
    report_directory: str = "./storage/reports"
    classes_file: str = "./configs/classes.json"

    detection_mode: Literal["mock", "real"] = "mock"
    model_path: str = "models/production/sdf-yolov8/best.pt"
    model_name: str = "SDF-YOLOv8"
    model_version: str = ""
    confidence_threshold: float = 0.25
    iou_threshold: float = 0.45
    device: str = "auto"

    jwt_secret: str = "change-me-before-production"
    jwt_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_mb: int = 10

    allow_demo_login: bool = True
    demo_user_email: str = "demo@steel-inspect.local"
    demo_user_password: str = "demo-pass-123"

    @property
    def data_root_path(self) -> Path:
        return _abs(self.data_root)

    @property
    def uploads_path(self) -> Path:
        return _abs(self.upload_directory) / self.data_mode

    @property
    def reports_path(self) -> Path:
        return _abs(self.report_directory) / self.data_mode

    @property
    def model_file(self) -> Path:
        return _abs(self.model_path)

    @property
    def db_url(self) -> str:
        if self.database_url:
            return self.database_url
        db = ROOT / "storage" / f"{self.data_mode}.db"
        db.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db.as_posix()}"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def mode_label(self) -> str:
        return self.data_mode.upper()

    @property
    def class_config(self) -> dict:
        return _load_json(str(_abs(self.classes_file)))

    @property
    def classes(self) -> list[ClassInfo]:
        return [ClassInfo(**c) for c in self.class_config["classes"]]

    @property
    def resolved_model_version(self) -> str:
        if self.model_version:
            return self.model_version
        return "demo-0" if self.detection_mode == "mock" else "unversioned"

    def class_by_name(self, name: str) -> ClassInfo | None:
        return next((c for c in self.classes if c.name == name), None)

    def display_name(self, name: str) -> str:
        c = self.class_by_name(name)
        return c.display if c else name


@lru_cache
def _load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.uploads_path.mkdir(parents=True, exist_ok=True)
    s.reports_path.mkdir(parents=True, exist_ok=True)
    return s
