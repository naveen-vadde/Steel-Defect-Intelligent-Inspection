from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.deps import current_user
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AuthError, ForbiddenError
from backend.app.core.logging import log_event
from backend.app.core.security import create_token, verify_password
from backend.app.db.session import get_db
from backend.app.models.entities import User
from backend.app.schemas.common import ApiResponse, ok
from backend.app.schemas.inspection import LoginRequest, TokenOut, UserOut
import logging

router = APIRouter(prefix="/auth", tags=["Authentication"])
log = logging.getLogger("app.auth")


def _token_response(user: User, remember: bool) -> dict:
    return ok(TokenOut(access_token=create_token(user.id, user.role, remember), user=UserOut.model_validate(user)).model_dump(),
              "Signed in")


@router.post("/login", response_model=ApiResponse[TokenOut], summary="Sign in with email and password")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower().strip()))
    if not user or not user.is_active or not verify_password(body.password, user.hashed_password):
        log.warning("event=login_failed")
        raise AuthError("Incorrect email or password.")
    log_event(log, "login_ok", user_id=user.id)
    return _token_response(user, body.remember)


@router.post("/demo-login", response_model=ApiResponse[TokenOut], summary="Sign in as the demo user (demo mode only)")
def demo_login(db: Session = Depends(get_db)):
    s = get_settings()
    if not (s.allow_demo_login and s.data_mode == "demo"):
        raise ForbiddenError("Demo login is disabled for this environment.")
    user = db.scalar(select(User).where(User.email == s.demo_user_email.lower()))
    if not user:
        raise AuthError("Demo user not found. Run: python -m backend.seed")
    return _token_response(user, False)


@router.get("/me", response_model=ApiResponse[UserOut], summary="Current user")
def me(user: User = Depends(current_user)):
    return ok(UserOut.model_validate(user).model_dump())
