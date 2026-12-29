"""CLI user creator for Ocean Hazard Analytics.

Usage (from backend/):
    python -m app.utils.create_user <username> <email> <password> [--admin]
"""

import argparse
import sys

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User


def main() -> int:
    parser = argparse.ArgumentParser(description="Create an Ocean Hazard Analytics user.")
    parser.add_argument("username")
    parser.add_argument("email")
    parser.add_argument("password")
    parser.add_argument("--admin", action="store_true")
    args = parser.parse_args()

    if len(args.password) < 8:
        print("Error: Password must be at least 8 characters.", file=sys.stderr)
        return 1

    email = args.email.strip().lower()
    username = args.username.strip()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        exists = db.query(User).filter((User.username == username) | (User.email == email)).first()
        if exists:
            print(f"Error: User '{username}' or '{email}' already exists.", file=sys.stderr)
            return 1
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(args.password),
            is_admin=bool(args.admin),
            is_active=True,
        )
        db.add(user)
        db.commit()
        print(f"Created {'admin' if user.is_admin else 'officer'} user '{user.username}' <{user.email}> (id={user.id}).")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
