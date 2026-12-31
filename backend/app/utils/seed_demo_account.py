"""Create the demo responder account in the configured PostgreSQL database."""

from getpass import getpass
import secrets
import sys

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal, engine
from app.models.user import User

DEMO_USERNAME = "ocean_analyst"
DEMO_EMAIL = "responder@oceanhazard.org"


def create_demo_account(db: Session, password: str) -> None:
    if not 8 <= len(password) <= 128:
        raise ValueError("Password must be between 8 and 128 characters.")

    existing = (
        db.query(User)
        .filter(or_(User.username == DEMO_USERNAME, User.email == DEMO_EMAIL))
        .first()
    )
    if existing:
        raise ValueError("The demo email or username already exists; no changes were made.")

    db.add(
        User(
            username=DEMO_USERNAME,
            email=DEMO_EMAIL,
            password_hash=hash_password(password),
            is_admin=True,
            is_active=True,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ValueError("The demo email or username already exists; no changes were made.") from None


def main() -> int:
    if engine.dialect.name != "postgresql":
        print("Refusing to seed: DATABASE_URL must point to PostgreSQL.", file=sys.stderr)
        return 1
    if not sys.stdin.isatty():
        print("Run this command in an interactive terminal; passwords are not accepted as arguments.", file=sys.stderr)
        return 1

    try:
        password = getpass(f"Password for {DEMO_EMAIL}: ")
        confirmation = getpass("Confirm password: ")
    except (EOFError, KeyboardInterrupt):
        print("Cancelled; no account was created.", file=sys.stderr)
        return 1

    if not secrets.compare_digest(password, confirmation):
        print("Passwords did not match; no account was created.", file=sys.stderr)
        return 1

    db = SessionLocal()
    try:
        create_demo_account(db, password)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(f"Created active admin account {DEMO_EMAIL}. Password was not displayed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
