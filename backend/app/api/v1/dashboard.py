from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import current_user, inspection_service
from backend.app.db.session import get_db
from backend.app.models.entities import User
from backend.app.schemas.common import ok
from backend.app.services.dashboard.service import DashboardService
from backend.app.services.inspection_service import InspectionService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", summary="KPI cards and quality score")
def summary(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return ok(DashboardService(db).summary())


@router.get("/defects", summary="Defect distribution by class")
def defects(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return ok(DashboardService(db).defects())


@router.get("/severity", summary="Severity distribution")
def severity(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return ok(DashboardService(db).severity())


@router.get("/trends", summary="Inspection trend (daily, weekly, monthly)")
def trends(period: str = Query("daily", pattern="^(daily|weekly|monthly)$"), db: Session = Depends(get_db),
           user: User = Depends(current_user)):
    return ok(DashboardService(db).trends(period))


@router.get("/recent", summary="Most recent inspections")
def recent(limit: int = Query(8, ge=1, le=50), db: Session = Depends(get_db), user: User = Depends(current_user),
           svc: InspectionService = Depends(inspection_service)):
    return ok([svc.to_list_item(i).model_dump(mode="json") for i in DashboardService(db).recent(limit)])


@router.get("/analytics", summary="Class/severity matrix, batches and operators")
def analytics(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return ok(DashboardService(db).analytics())
