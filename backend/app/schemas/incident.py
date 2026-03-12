from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import ORMBase


class IncidentUpdate(BaseModel):
    status: str | None = None
    resolution_notes: str | None = None


class IncidentOut(ORMBase):
    id: int
    service_id: int
    deployment_id: int | None
    title: str
    description: str | None
    severity: str
    status: str
    detected_at: datetime
    resolved_at: datetime | None
    duration_minutes: int | None
    is_deployment_caused: bool
    root_cause_hint: str | None
    resolution_notes: str | None
