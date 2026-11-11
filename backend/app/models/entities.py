"""SQLAlchemy models. Images are stored on disk; only relative paths live in the DB."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="operator")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    inspections: Mapped[list["Inspection"]] = relationship(back_populates="user")


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    version: Mapped[str] = mapped_column(String(40))
    detection_mode: Mapped[str] = mapped_column(String(10))  # mock | real
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    inspections: Mapped[list["Inspection"]] = relationship(back_populates="model_version")


class Batch(Base):
    __tablename__ = "batches"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    production_line: Mapped[str] = mapped_column(String(60), default="Line 1")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    inspections: Mapped[list["Inspection"]] = relationship(back_populates="batch")


class Inspection(Base):
    __tablename__ = "inspections"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)  # pending|completed|failed
    data_source: Mapped[str] = mapped_column(String(12), default="demo")  # DEMO/RESEARCH/PRODUCTION (lowercase)
    detection_mode: Mapped[str] = mapped_column(String(10), default="mock")
    operator: Mapped[str] = mapped_column(String(120), default="")
    image_name: Mapped[str] = mapped_column(String(255), default="")
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    confidence_threshold: Mapped[float] = mapped_column(Float, default=0.25)
    enhancement_config: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    total_defects: Mapped[int] = mapped_column(Integer, default=0)
    highest_severity: Mapped[str] = mapped_column(String(10), default="none", index=True)
    avg_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    quality_status: Mapped[str] = mapped_column(String(12), default="")
    verdict: Mapped[str] = mapped_column(String(10), default="")  # PASS | REVIEW | FAIL
    processing_ms: Mapped[float] = mapped_column(Float, default=0.0)
    severity_method: Mapped[str] = mapped_column(String(30), default="DEMO RULE-BASED")
    xai_type: Mapped[str] = mapped_column(String(20), default="NONE")
    xai_explanation: Mapped[str] = mapped_column(Text, default="")
    error_message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)

    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("batches.id"), nullable=True)
    model_version_id: Mapped[int | None] = mapped_column(ForeignKey("model_versions.id"), nullable=True)

    user: Mapped[User | None] = relationship(back_populates="inspections")
    batch: Mapped[Batch | None] = relationship(back_populates="inspections")
    model_version: Mapped[ModelVersion | None] = relationship(back_populates="inspections")
    images: Mapped[list["InspectionImage"]] = relationship(back_populates="inspection", cascade="all, delete-orphan")
    detections: Mapped[list["Detection"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan", order_by="Detection.id"
    )


class InspectionImage(Base):
    __tablename__ = "inspection_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(12))  # original|enhanced|annotated|xai
    path: Mapped[str] = mapped_column(String(500))  # relative to uploads dir
    source: Mapped[str] = mapped_column(String(12), default="demo")
    inspection: Mapped[Inspection] = relationship(back_populates="images")


class Detection(Base):
    __tablename__ = "detections"
    id: Mapped[int] = mapped_column(primary_key=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id", ondelete="CASCADE"), index=True)
    class_name: Mapped[str] = mapped_column(String(60), index=True)
    confidence: Mapped[float] = mapped_column(Float)
    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)
    area: Mapped[float] = mapped_column(Float)
    area_ratio: Mapped[float] = mapped_column(Float, default=0.0)
    severity: Mapped[str] = mapped_column(String(10), index=True)
    severity_reason: Mapped[str] = mapped_column(Text, default="")
    inspection: Mapped[Inspection] = relationship(back_populates="detections")
