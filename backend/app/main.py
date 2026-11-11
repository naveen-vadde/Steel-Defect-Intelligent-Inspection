import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.v1 import auth, dashboard, inspections, reports, system, tools
from backend.app.core.config import get_settings
from backend.app.core.exceptions import register_handlers
from backend.app.core.logging import log_event, setup_logging
from backend.app.db.session import init_db
from backend.app.services.detection.factory import get_detector

setup_logging()
log = logging.getLogger("app")

DESCRIPTION = """
Backend for the **Steel Defect Intelligent Inspection Platform** (SDF-YOLOv8 research direction).

* `DETECTION_MODE=mock` runs with a simulated detector (**DEMO**, not validated results).
* `DETECTION_MODE=real` loads your trained model from `MODEL_PATH`.
* Every response uses `{success, message, data}`; errors use `{success:false, message, error_code}`.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    init_db()
    if s.environment != "development" and s.jwt_secret.startswith("change-me"):
        raise RuntimeError("Set a strong JWT_SECRET before running outside development.")
    det = get_detector()
    log_event(log, "startup", data_mode=s.data_mode, detection_mode=s.detection_mode, detector=det.name)
    yield


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title=s.app_name, version=s.app_version, description=DESCRIPTION, lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=s.cors_list, allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    register_handlers(app)
    for r in (auth.router, inspections.router, dashboard.router, tools.enh_router, tools.det_router,
              tools.cam_router, reports.router, system.router):
        app.include_router(r, prefix="/api/v1")
    return app


app = create_app()
