from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from backend.app.services.enhancement.pipeline import EnhancementConfig


class BBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class DetectionOut(BaseModel):
    id: int | None = None
    class_name: str
    display_name: str
    confidence: float
    bbox: BBox
    area: float
    area_ratio: float
    severity: str
    severity_reason: str = ""


class SummaryOut(BaseModel):
    total_defects: int
    highest_severity: str
    average_confidence: float
    quality_status: str
    verdict: str


class ImageRef(BaseModel):
    kind: str
    url: str


class XaiOut(BaseModel):
    explanation_type: str
    explanation: str
    heatmap_available: bool


class ModelInfoOut(BaseModel):
    name: str
    version: str
    detection_mode: str
    data_source: str
    severity_method: str


class InspectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    inspection_id: str
    id: int
    status: str
    created_at: datetime
    operator: str
    batch_code: str | None = None
    production_line: str | None = None
    image_name: str
    width: int
    height: int
    mode: str
    model: str
    model_version: str
    confidence_threshold: float
    processing_ms: float
    enhancement_ops: list[str] = []
    detections: list[DetectionOut] = []
    summary: SummaryOut
    images: list[ImageRef] = []
    xai: XaiOut
    severity_method: str
    error_message: str = ""


class InspectionListItem(BaseModel):
    inspection_id: str
    id: int
    created_at: datetime
    operator: str
    batch_code: str | None
    image_name: str
    status: str
    total_defects: int
    highest_severity: str
    average_confidence: float
    verdict: str
    quality_status: str
    mode: str
    defect_classes: list[str]


class RunOptions(BaseModel):
    enhance: bool = True
    enhancement: EnhancementConfig = Field(default_factory=EnhancementConfig)
    detect_on_enhanced: bool = False
    confidence_threshold: float | None = Field(None, ge=0.01, le=0.99)
    batch_code: str | None = Field(None, max_length=40, pattern=r"^[A-Za-z0-9_\-]*$")
    production_line: str | None = Field(None, max_length=60)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=200)
    remember: bool = False


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
