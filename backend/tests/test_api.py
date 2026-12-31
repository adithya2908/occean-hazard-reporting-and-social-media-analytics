import os
from pathlib import Path
import sys
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text
from fastapi.middleware.cors import CORSMiddleware

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "test_ohrsma.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-only-999999"
os.environ["LIVE_REFRESH_MINUTES"] = "60"
os.environ["CORS_ORIGINS"] = (
    "http://localhost:8000,http://127.0.0.1:8000,"
    "https://occean-hazard-reporting-and-social-media.onrender.com"
)

from app.core.config import get_settings
from app.core.security import hash_password, login_rate_limiter
from app.db.base import Base
from app.db.session import SessionLocal, engine, normalize_database_url
from app.models.user import User
from app.services import mailer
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
    assert r.json() == {
        "status": "ok",
        "version": "2.4",
        "service": "ocean-hazard-analytics",
    }


def test_docs_and_api_routes(client: TestClient):
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "swagger-ui" in docs.text

    paths = client.get("/openapi.json").json()["paths"]
    expected_paths = {
        "/api/health",
        "/api/auth/login",
        "/api/auth/forgot-password",
        "/api/auth/reset-password",
        "/api/auth/me",
        "/api/reports",
        "/api/reports/map",
        "/api/reports/{report_id}",
        "/api/analytics/summary",
        "/api/analytics/trend",
        "/api/analytics/map",
        "/api/analytics/hotspots",
        "/api/alerts/active",
        "/api/alerts",
        "/api/alerts/{alert_id}/deactivate",
        "/api/alerts/broadcast",
        "/api/live/events",
        "/api/live/refresh",
        "/api/integrity/summary",
        "/api/sms/inbound",
        "/api/sms/messages",
        "/api/modules",
    }
    assert expected_paths <= paths.keys()


@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "https://occean-hazard-reporting-and-social-media.onrender.com",
    ],
)
@pytest.mark.parametrize("method", ["GET", "POST"])
def test_cors_preflight_allows_configured_origins_and_methods(
    client: TestClient, origin: str, method: str
):
    response = client.options(
        "/api/health",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert "authorization" in response.headers["access-control-allow-headers"].lower()
    assert "content-type" in response.headers["access-control-allow-headers"].lower()
    assert "access-control-allow-credentials" not in response.headers


def test_cors_preflight_rejects_unconfigured_origin_and_method(client: TestClient):
    denied_origin = client.options(
        "/api/health",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    denied_method = client.options(
        "/api/health",
        headers={
            "Origin": "https://occean-hazard-reporting-and-social-media.onrender.com",
            "Access-Control-Request-Method": "DELETE",
        },
    )
    assert denied_origin.status_code == 400
    assert denied_method.status_code == 400


def test_database_connectivity(client: TestClient):
    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_render_postgres_database_urls_use_psycopg2():
    legacy_url = normalize_database_url("postgres://user:password@db.example.com/ocean")
    standard_url = normalize_database_url("postgresql://user:password@db.example.com/ocean")
    assert legacy_url.drivername == "postgresql+psycopg2"
    assert standard_url.drivername == "postgresql+psycopg2"


def test_render_external_url_is_allowed_for_cors(monkeypatch: pytest.MonkeyPatch):
    origin = "https://occean-hazard-reporting-and-social-media.onrender.com"
    monkeypatch.setenv("CORS_ORIGINS", "https://stale.example.com")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", origin)
    get_settings.cache_clear()
    try:
        test_app = create_app()
        cors_config = next(
            middleware.kwargs
            for middleware in test_app.user_middleware
            if middleware.cls is CORSMiddleware
        )
        assert cors_config["allow_origins"] == ["https://stale.example.com", origin]
    finally:
        get_settings.cache_clear()


@pytest.mark.parametrize(
    ("database_url", "jwt_secret", "cors_origins", "error_message"),
    [
        (
            "postgresql://db.example.com/ocean",
            None,
            "https://example.com",
            "JWT_SECRET to be set",
        ),
        (
            "postgresql://db.example.com/ocean",
            "replace-with-a-long-random-secret",
            "https://example.com",
            "JWT_SECRET",
        ),
        (
            "sqlite:///./ocean_hazard.db",
            "a-long-production-secret-for-tests-12345",
            "https://example.com",
            "PostgreSQL",
        ),
        (
            "postgresql://db.example.com/ocean",
            "a-long-production-secret-for-tests-12345",
            "*",
            "wildcard",
        ),
    ],
)
def test_production_rejects_unsafe_configuration(
    monkeypatch: pytest.MonkeyPatch,
    database_url: str,
    jwt_secret: str | None,
    cors_origins: str,
    error_message: str,
):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("DATABASE_URL", database_url)
    if jwt_secret is None:
        monkeypatch.delenv("JWT_SECRET", raising=False)
    else:
        monkeypatch.setenv("JWT_SECRET", jwt_secret)
    monkeypatch.setenv("CORS_ORIGINS", cors_origins)
    get_settings.cache_clear()
    try:
        with pytest.raises(RuntimeError, match=error_message):
            create_app()
    finally:
        get_settings.cache_clear()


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


@pytest.mark.parametrize("smtp_host", ["", "smtp.example.org"])
def test_production_mailer_never_logs_reset_link(
    smtp_host: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
):
    settings = SimpleNamespace(
        ENVIRONMENT="production",
        SMTP_HOST=smtp_host,
        SMTP_PORT=587,
        SMTP_USER="",
        SMTP_PASSWORD="",
        MAIL_FROM="noreply@oceanhazard.org",
    )
    monkeypatch.setattr(mailer, "get_settings", lambda: settings)
    caplog.set_level("ERROR")

    if smtp_host:
        def fail_smtp(*args, **kwargs):
            raise OSError("SMTP unavailable")

        monkeypatch.setattr(mailer.smtplib, "SMTP", fail_smtp)

    reset_link = "https://example.org/reset-password.html?token=one-time-secret"
    mailer.send_password_reset_email("responder@oceanhazard.org", reset_link)

    assert reset_link not in capsys.readouterr().out
    assert reset_link not in caplog.text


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
