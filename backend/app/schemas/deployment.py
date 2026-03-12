from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class DeploymentCreate(BaseModel):
    service_id: int
    version: str = Field(min_length=1, max_length=100)
    previous_version: str | None = None
    deployed_by: str | None = None
    deploy_source: str = "api"
    environment: str = "production"
    status: str = "pending"
    commit_sha: str | None = None
    commit_message: str | None = None
    branch: str | None = None
    pr_url: str | None = None
    config_changes: dict | None = None


class DeploymentStatusUpdate(BaseModel):
    status: str


class RollbackTrigger(BaseModel):
    triggered_by: str = "system"


class DeploymentOut(ORMBase):
    id: int
    service_id: int
    version: str
    previous_version: str | None
    deployed_by: str | None
    deploy_source: str
    environment: str
    status: str
    started_at: datetime
    completed_at: datetime | None
    duration_seconds: int | None
    commit_sha: str | None
    commit_message: str | None
    branch: str | None
    pr_url: str | None
    config_changes: dict | None
    caused_incident: bool
