from fastapi import APIRouter, Depends
from fastapi.responses import Response

from backend.app.api.deps import current_user, inspection_service
from backend.app.core.exceptions import AppError
from backend.app.models.entities import User
from backend.app.services.inspection_service import InspectionService
from backend.app.services.reports.generator import build_report

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/{inspection_id}", summary="Generate and download the PDF inspection report",
            responses={200: {"content": {"application/pdf": {}}}})
def report(inspection_id: str, user: User = Depends(current_user), svc: InspectionService = Depends(inspection_service)):
    ins = svc.get(inspection_id)
    if ins.status != "completed":
        raise AppError("Run the inspection before generating a report.", "INSPECTION_NOT_COMPLETED", 409)
    pdf = build_report(ins)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{ins.code}-report.pdf"'})
