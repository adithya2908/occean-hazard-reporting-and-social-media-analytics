from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LiveEvent(Base):
    __tablename__ = "live_events"
    __table_args__ = (
        CheckConstraint("source IN ('usgs', 'gdacs', 'noaa')", name="ck_live_events_source"),
        CheckConstraint("lat >= -90.0 AND lat <= 90.0", name="ck_live_events_lat"),
        CheckConstraint("lng >= -180.0 AND lng <= 180.0", name="ck_live_events_lng"),
        CheckConstraint("severity >= 1 AND severity <= 5", name="ck_live_events_severity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    external_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    magnitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    severity: Mapped[int] = mapped_column(Integer, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
