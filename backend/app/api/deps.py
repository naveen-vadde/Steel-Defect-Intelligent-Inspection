from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AuthError, ForbiddenError
from backend.app.core.security import decode_token
from backend.app.db.session import get_db
from backend.app.models.entities import User
from backend.app.services.detection.base import BaseDetector
from backend.app.services.detection.factory import get_detector
from backend.app.services.inspection_service import InspectionService

bearer = HTTPBearer(auto_error=False)


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if not creds:
        raise AuthError("Authentication required.")
    payload = decode_token(creds.credentials)
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        raise AuthError("Account not available.")
    return user


def admin_user(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise ForbiddenError("This action requires an administrator.")
    return user


def detector_dep() -> BaseDetector:
    return get_detector()


def inspection_service(db: Session = Depends(get_db), detector: BaseDetector = Depends(detector_dep)) -> InspectionService:
    return InspectionService(db, detector)
