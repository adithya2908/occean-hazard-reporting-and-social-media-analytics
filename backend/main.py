import asyncio
from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import SessionLocal, engine, normalize_database_url
from app.models import alert, live_event, report, reset_token, sms_message, user  # noqa: F401
from app.routes import analytics, alerts, auth, integrity, live, modules, reports, sms
from app.services.live_feeds import refresh_live_events

logger = logging.getLogger("ocean_hazard.main")
STATIC_DIR = Path(__file__).resolve().parent / "static"


async def _periodic_live_refresh(interval_minutes: int) -> None:
    interval_seconds = max(60, interval_minutes * 60)
    while True:
        try:
            db = SessionLocal()
            try:
                res = await refresh_live_events(db)
                live._last_offline_state = bool(res.get("offline", False))
            finally:
                db.close()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("Background live refresh failed: %s", exc)
        await asyncio.sleep(interval_seconds)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    task = asyncio.create_task(_periodic_live_refresh(get_settings().LIVE_REFRESH_MINUTES))
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


def create_app() -> FastAPI:
    settings = get_settings()
    if settings.ENVIRONMENT.lower() == "production":
        if "JWT_SECRET" not in settings.model_fields_set:
            raise RuntimeError("Production requires JWT_SECRET to be set in the environment.")
        if (
            len(settings.JWT_SECRET) < 32
            or settings.JWT_SECRET == "replace-with-a-long-random-secret"
        ):
            raise RuntimeError("Production requires a non-placeholder JWT_SECRET of at least 32 characters.")
        if normalize_database_url(settings.DATABASE_URL).get_backend_name() != "postgresql":
            raise RuntimeError("Production requires a PostgreSQL DATABASE_URL.")
        if "*" in settings.cors_origin_list:
            raise RuntimeError("Production CORS_ORIGINS must not contain a wildcard.")

    app = FastAPI(title="Ocean Hazard Analytics API", version="2.4.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/api/health", tags=["Health"])
    def health() -> dict:
        return {"status": "ok", "version": "2.4", "service": "ocean-hazard-analytics"}

    app.include_router(auth.router, prefix="/api")
    app.include_router(reports.router, prefix="/api")
    app.include_router(analytics.router, prefix="/api")
    app.include_router(alerts.router, prefix="/api")
    app.include_router(live.router, prefix="/api")
    app.include_router(integrity.router, prefix="/api")
    app.include_router(sms.router, prefix="/api")
    app.include_router(modules.router, prefix="/api")

    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc: HTTPException):
        if request.url.path.startswith("/api"):
            return JSONResponse(status_code=404, content={"detail": "Not found."})
        index_path = STATIC_DIR / "index.html"
        if index_path.exists():
            return FileResponse(index_path)
        return JSONResponse(status_code=404, content={"detail": "Not found."})

    if STATIC_DIR.exists():
        app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

    return app


app = create_app()
