import time

import bcrypt
import jwt

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AuthError


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def create_token(user_id: int, role: str, remember: bool = False) -> str:
    s = get_settings()
    minutes = s.jwt_expire_minutes * (7 if remember else 1)
    payload = {"sub": str(user_id), "role": role, "exp": int(time.time()) + minutes * 60}
    return jwt.encode(payload, s.jwt_secret, algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise AuthError("Session expired or invalid. Please sign in again.")
