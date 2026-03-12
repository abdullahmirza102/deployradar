from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMBase


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    repo_url: str | None = None
    language: str | None = None
    team: str | None = None
    owner_email: EmailStr | None = None
    current_version: str | None = None


class ServiceOut(ORMBase):
    id: int
    name: str
    repo_url: str | None
    language: str | None
    team: str | None
    owner_email: str | None
    current_version: str | None
    previous_version: str | None
    health_status: str
    health_score: float
    last_health_check: datetime | None
    deployment_frequency: float
    created_at: datetime


class ServiceDetail(ServiceOut):
    recent_deployments: list[dict]
    active_incidents: list[dict]
