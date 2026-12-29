from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        CheckConstraint("length(title) >= 3 AND length(title) <= 120", name="ck_alerts_title_len"),
        CheckConstraint(
            "hazard_type IS NULL OR hazard_type IN ('oil_spill', 'flooding', 'storm_surge', 'tsunami')",
            name="ck_alerts_hazard_type",
        ),
        CheckConstraint("severity >= 1 AND severity <= 5", name="ck_alerts_severity"),
        Index("idx_alerts_is_active", "is_active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    hazard_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    severity: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
