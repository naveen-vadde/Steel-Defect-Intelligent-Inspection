from datetime import datetime
from math import ceil

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse

from backend.app.api.deps import admin_user, current_user, inspection_service
from backend.app.models.entities import User
from backend.app.schemas.common import ApiResponse, ok
from backend.app.schemas.inspection import InspectionOut, RunOptions
from backend.app.services.inspection_service import InspectionService
from backend.app.services.media import validate_and_decode

router = APIRouter(prefix="/inspections", tags=["Inspections"])


@router.post("", summary="Upload an image and create a pending inspection", status_code=201)
async def create_inspection(file: UploadFile = File(...), operator: str | None = Form(None),
                            user: User = Depends(current_user), svc: InspectionService = Depends(inspection_service)):
    data = await file.read()
    img = validate_and_decode(file.filename or "", file.content_type, data)
    ins = svc.create(img, file.filename or "upload.jpg", user, operator)
    return ok(svc.to_out(svc.get(ins.id)).model_dump(mode="json"), "Image uploaded")


@router.post("/{inspection_id}/run", response_model=ApiResponse[InspectionOut],
             summary="Run enhancement, detection, severity and XAI on an inspection")
def run_inspection(inspection_id: str, options: RunOptions | None = None, user: User = Depends(current_user),
                   svc: InspectionService = Depends(inspection_service)):
    ins = svc.get(inspection_id)
    svc.run(ins, options or RunOptions())
    return ok(svc.to_out(svc.get(inspection_id)).model_dump(mode="json"), "Inspection completed successfully")


@router.get("/filters", summary="Values for history filter dropdowns")
def filters(user: User = Depends(current_user), svc: InspectionService = Depends(inspection_service)):
    return ok(svc.filter_options())


@router.get("", summary="Search and filter inspections (paginated)")
def list_inspections(page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=100), q: str | None = None,
                     defect: str | None = None, severity: str | None = None,
                     min_confidence: float | None = Query(None, ge=0, le=1), status: str | None = None,
                     batch: str | None = None, operator: str | None = None, date_from: datetime | None = None,
                     date_to: datetime | None = None, sort: str = "newest", user: User = Depends(current_user),
                     svc: InspectionService = Depends(inspection_service)):
    items, total = svc.list(page=page, page_size=page_size, q=q, defect=defect, severity=severity,
                            min_confidence=min_confidence, status=status, batch=batch, operator=operator,
                            date_from=date_from, date_to=date_to, sort=sort)
    return ok({"items": [i.model_dump(mode="json") for i in items], "total": total, "page": page,
               "page_size": page_size, "pages": max(1, ceil(total / page_size))})


@router.get("/{inspection_id}", response_model=ApiResponse[InspectionOut], summary="Inspection details")
def get_inspection(inspection_id: str, user: User = Depends(current_user), svc: InspectionService = Depends(inspection_service)):
    return ok(svc.to_out(svc.get(inspection_id)).model_dump(mode="json"))


@router.get("/{inspection_id}/images/{kind}", summary="Download an inspection image",
            responses={200: {"content": {"image/jpeg": {}, "image/png": {}}}})
def get_image(inspection_id: str, kind: str, user: User = Depends(current_user),
              svc: InspectionService = Depends(inspection_service)):
    path = svc.image_path(inspection_id, kind)
    return FileResponse(path, media_type="image/png" if path.suffix == ".png" else "image/jpeg")


@router.delete("/{inspection_id}", summary="Delete an inspection (administrators)")
def delete_inspection(inspection_id: str, user: User = Depends(admin_user), svc: InspectionService = Depends(inspection_service)):
    svc.delete(inspection_id)
    return ok(None, "Inspection deleted")
