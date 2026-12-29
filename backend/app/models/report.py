from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint("source IN ('manual', 'twitter', 'reddit', 'news', 'sms', 'live')", name="ck_reports_source"),
        CheckConstraint("length(title) >= 3 AND length(title) <= 255", name="ck_reports_title_len"),
        CheckConstraint("hazard_type IN ('oil_spill', 'flooding', 'storm_surge', 'tsunami')", name="ck_reports_hazard_type"),
        CheckConstraint("severity >= 1 AND severity <= 5", name="ck_reports_severity"),
        CheckConstraint("sentiment IS NULL OR (sentiment >= -1.0 AND sentiment <= 1.0)", name="ck_reports_sentiment"),
        CheckConstraint("lat IS NULL OR (lat >= -90.0 AND lat <= 90.0)", name="ck_reports_lat"),
        CheckConstraint("lng IS NULL OR (lng >= -180.0 AND lng <= 180.0)", name="ck_reports_lng"),
        Index("idx_reports_hazard_type", "hazard_type"),
        Index("idx_reports_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source: Mapped[str] = mapped_column(String(24), nullable=False, default="manual")
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    hazard_type: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[int] = mapped_column(Integer, nullable=False)
    sentiment: Mapped[float | None] = mapped_column(Float, nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    location_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
