import os
from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "test_ohrsma.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-only-999999"
os.environ["LIVE_REFRESH_MINUTES"] = "60"

from app.core.security import hash_password, login_rate_limiter
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User
from app.services.sms_parser import mask_phone, parse_sms_body
from main import create_app


@pytest.fixture(scope="module")
def client():
    if TEST_DB.exists():
        TEST_DB.unlink()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    db.add(User(username="ocean_analyst", email="responder@oceanhazard.org", password_hash=hash_password("OceanDemo2026"), is_admin=True))
    db.add(User(username="field_officer", email="officer@oceanhazard.org", password_hash=hash_password("OceanDemo2026"), is_admin=False))
    db.commit()
    db.close()

    with TestClient(create_app()) as tc:
        yield tc

    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture(autouse=True)
def _reset_limit():
    login_rate_limiter.reset()


def _token(client: TestClient, ident: str, pw: str) -> str:
    resp = client.post("/api/auth/login", json={"identifier": ident, "password": pw})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_health(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_login_and_wrong_password(client: TestClient):
    ok = client.post("/api/auth/login", json={"identifier": "responder@oceanhazard.org", "password": "OceanDemo2026"})
    assert ok.status_code == 200 and "access_token" in ok.json()

    bad1 = client.post("/api/auth/login", json={"identifier": "responder@oceanhazard.org", "password": "nope"})
    bad2 = client.post("/api/auth/login", json={"identifier": "missing@oceanhazard.org", "password": "nope"})
    assert bad1.status_code == 401 and bad2.status_code == 401
    assert bad1.json()["detail"] == bad2.json()["detail"] == "Incorrect username/email or password."


def test_forgot_password_generic(client: TestClient):
    r1 = client.post("/api/auth/forgot-password", json={"email": "responder@oceanhazard.org"})
    r2 = client.post("/api/auth/forgot-password", json={"email": "unknown@oceanhazard.org"})
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["message"] == r2.json()["message"]


def test_reports_create_and_list(client: TestClient):
    tok = _token(client, "field_officer", "OceanDemo2026")
    unauth = client.post("/api/reports", json={"title": "Test", "body": "Body", "hazard_type": "flooding", "severity": 2})
    assert unauth.status_code == 401

    created = client.post(
        "/api/reports",
        headers={"Authorization": f"Bearer {tok}"},
        json={"title": "Pier flooding test", "body": "High water on north pier.", "hazard_type": "flooding", "severity": 3, "lat": 13.08, "lng": 80.27, "location_name": "Bay of Bengal"},
    )
    assert created.status_code == 201
    rid = created.json()["id"]
    assert any(r["id"] == rid for r in client.get("/api/reports").json())
    assert any(r["id"] == rid for r in client.get("/api/reports/map?days=30").json())


def test_broadcast_admin_only(client: TestClient):
    officer_tok = _token(client, "field_officer", "OceanDemo2026")
    forb = client.post(
        "/api/alerts/broadcast",
        headers={"Authorization": f"Bearer {officer_tok}"},
        json={"hazard_type": "tsunami", "severity": 5, "title": "Blocked", "message": "Not allowed"},
    )
    assert forb.status_code == 403

    admin_tok = _token(client, "ocean_analyst", "OceanDemo2026")
    ok = client.post(
        "/api/alerts/broadcast",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"hazard_type": "tsunami", "severity": 5, "title": "Admin Warning Test", "message": "Move inland."},
    )
    assert ok.status_code == 201
    assert any(a["title"] == "Admin Warning Test" for a in client.get("/api/alerts/active").json())


def test_sms_parsing_and_inbound(client: TestClient):
    assert mask_phone("+1 555 0194") == "+1 •••• 0194"
    p = parse_sms_body("FLOOD Harbour Rd high water")
    assert p["hazard_type"] == "flooding" and p["keyword"] == "FLOOD"

    resp = client.post("/api/sms/inbound", data={"Body": "OIL Beach sheen", "From": "+15550194"})
    assert resp.status_code == 200
    assert resp.text.startswith("Received. Ref ") and resp.text.endswith(". Stay safe.")

    admin_tok = _token(client, "ocean_analyst", "OceanDemo2026")
    inbox = client.get("/api/sms/messages", headers={"Authorization": f"Bearer {admin_tok}"})
    assert inbox.status_code == 200
    assert inbox.json()[0]["phone_masked"] == "+1 •••• 0194"
