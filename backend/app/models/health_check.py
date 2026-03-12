from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class HealthCheck(Base):
    __tablename__ = "health_checks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), index=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    response_time_ms: Mapped[float] = mapped_column(Float, default=0)
    status_code: Mapped[int] = mapped_column(Integer, default=200)
    is_healthy: Mapped[bool] = mapped_column(Boolean, default=True)
    cpu_percent: Mapped[float] = mapped_column(Float, default=0)
    memory_percent: Mapped[float] = mapped_column(Float, default=0)
    error_rate_percent: Mapped[float] = mapped_column(Float, default=0)
    endpoint_checked: Mapped[str | None] = mapped_column(String(500), nullable=True)

    service = relationship("Service", back_populates="health_checks")
