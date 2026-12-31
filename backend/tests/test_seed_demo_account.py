from pathlib import Path
import sys

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password, verify_password
from app.db.base import Base
from app.models.user import User
from app.utils.seed_demo_account import create_demo_account


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_create_demo_account_hashes_password_and_sets_admin(db: Session):
    password = "test-only-demo-password"

    create_demo_account(db, password)

    user = db.query(User).filter_by(email="responder@oceanhazard.org").one()
    assert user.username == "ocean_analyst"
    assert user.is_admin is True
    assert user.is_active is True
    assert user.password_hash != password
    assert verify_password(password, user.password_hash)


@pytest.mark.parametrize(
    ("username", "email"),
    [
        ("another_user", "responder@oceanhazard.org"),
        ("ocean_analyst", "another@example.org"),
    ],
)
def test_existing_email_or_username_is_never_overwritten(
    db: Session, username: str, email: str
):
    original_hash = hash_password("existing-user-password")
    existing = User(
        username=username,
        email=email,
        password_hash=original_hash,
        is_admin=False,
        is_active=False,
    )
    db.add(existing)
    db.commit()

    with pytest.raises(ValueError, match="no changes were made"):
        create_demo_account(db, "replacement-password")

    db.refresh(existing)
    assert db.query(User).count() == 1
    assert existing.password_hash == original_hash
    assert existing.is_admin is False
    assert existing.is_active is False


@pytest.mark.parametrize("password", ["short", "x" * 129])
def test_rejects_invalid_password_length_without_writing_user(db: Session, password: str):
    with pytest.raises(ValueError, match="between 8 and 128"):
        create_demo_account(db, password)
    assert db.query(User).count() == 0
