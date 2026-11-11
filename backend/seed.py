"""Seed demo data. Safe to re-run: existing records are skipped.   python -m backend.seed"""
from __future__ import annotations

import sys
from datetime import datetime

import cv2
from sqlalchemy import select

from backend import demo_data
from backend.app.core.config import get_settings
from backend.app.core.logging import setup_logging
from backend.app.core.security import hash_password
from backend.app.db.session import get_session_factory, init_db
from backend.app.models.entities import Inspection, User
from backend.app.schemas.inspection import RunOptions
from backend.app.services.detection.mock import MockDetector
from backend.app.services.inspection_service import InspectionService


def main() -> int:
    setup_logging()
    s = get_settings()
    if s.data_mode != "demo":
        print(f"Refusing to seed: DATA_MODE={s.data_mode}. Demo data is only seeded when DATA_MODE=demo.")
        return 1
    init_db()
    records = demo_data.generate()
    db = get_session_factory()()
    try:
        users = {}
        for email, name, role, pw in [(s.demo_user_email.lower(), "Demo Admin", "admin", s.demo_user_password),
                                      ("operator@steel-inspect.local", "Demo Operator", "operator", s.demo_user_password)]:
            u = db.scalar(select(User).where(User.email == email))
            if not u:
                u = User(email=email, full_name=name, role=role, hashed_password=hash_password(pw))
                db.add(u)
                db.commit()
            users[role] = u
        svc = InspectionService(db, MockDetector())
        created = 0
        for r in records:
            if db.scalar(select(Inspection).where(Inspection.code == r["code"])):
                continue
            img = cv2.imread(str(demo_data.DEMO / "images" / r["image"]))
            ins = svc.create(img, r["image"], None, r["operator"], datetime.fromisoformat(r["created_at"]), r["code"])
            ins.user_id = users["admin"].id
            svc.run(ins, RunOptions(batch_code=r["batch"], production_line=r["line"]))
            ins.created_at = datetime.fromisoformat(r["created_at"])
            db.commit()
            created += 1
        print(f"Seed complete: {created} new inspections, {len(records) - created} already present. "
              f"Demo login: {s.demo_user_email}")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
