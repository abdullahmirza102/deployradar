from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Deployment(Base):
    __tablename__ = "deployments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), index=True)
    version: Mapped[str] = mapped_column(String(100), nullable=False)
    previous_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    deployed_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    deploy_source: Mapped[str] = mapped_column(String(40), default="api", nullable=False)
    environment: Mapped[str] = mapped_column(String(40), default="production", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    commit_sha: Mapped[str | None] = mapped_column(String(120), nullable=True)
    commit_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pr_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    config_changes: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    caused_incident: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    service = relationship("Service", back_populates="deployments")
    incidents = relationship("Incident", back_populates="deployment")
    rollbacks = relationship("Rollback", back_populates="deployment")
