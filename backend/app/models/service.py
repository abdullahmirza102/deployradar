from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    repo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    language: Mapped[str | None] = mapped_column(String(100), nullable=True)
    team: Mapped[str | None] = mapped_column(String(100), nullable=True)
    owner_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    current_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    previous_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    health_status: Mapped[str] = mapped_column(String(20), default="unknown", nullable=False)
    health_score: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    last_health_check: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deployment_frequency: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    deployments = relationship("Deployment", back_populates="service", cascade="all, delete-orphan")
    health_checks = relationship("HealthCheck", back_populates="service", cascade="all, delete-orphan")
    incidents = relationship("Incident", back_populates="service", cascade="all, delete-orphan")
    rollbacks = relationship("Rollback", back_populates="service", cascade="all, delete-orphan")
