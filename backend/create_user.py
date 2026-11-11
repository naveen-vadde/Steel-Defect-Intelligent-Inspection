"""Create a real user (research / production modes).

    python -m backend.create_user --email you@company.com --name "Your Name" --role admin
The password is prompted (hidden) and stored as a bcrypt hash.
"""
import argparse
import getpass
import sys

from sqlalchemy import select

from backend.app.core.security import hash_password
from backend.app.db.session import get_session_factory, init_db
from backend.app.models.entities import User


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--email", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--role", choices=["admin", "operator"], default="operator")
    a = ap.parse_args()
    pw = getpass.getpass("Password (min 10 chars): ")
    if len(pw) < 10 or pw != getpass.getpass("Repeat password: "):
        print("Passwords must match and be at least 10 characters.")
        return 1
    init_db()
    db = get_session_factory()()
    if db.scalar(select(User).where(User.email == a.email.lower())):
        print("A user with that email already exists.")
        return 1
    db.add(User(email=a.email.lower(), full_name=a.name, role=a.role, hashed_password=hash_password(pw)))
    db.commit()
    print(f"User {a.email} created.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
