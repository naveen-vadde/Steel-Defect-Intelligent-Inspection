"""Engine/session factory. Switch SQLite -> PostgreSQL by changing DATABASE_URL only."""
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import get_settings
from backend.app.db.base import Base


@lru_cache
def get_engine():
    url = get_settings().db_url
    kwargs = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {"pool_pre_ping": True}
    return create_engine(url, **kwargs)


def get_session_factory():
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def init_db() -> None:
    from backend.app.models import entities  # noqa: F401  (register tables)
    Base.metadata.create_all(get_engine())


def get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()
