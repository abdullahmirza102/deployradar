from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class HealthCheckCreate(BaseModel):
    response_time_ms: float = Field(ge=0)
    status_code: int = Field(ge=100, le=599)
    is_healthy: bool
    cpu_percent: float = Field(ge=0, le=100)
    memory_percent: float = Field(ge=0, le=100)
    error_rate_percent: float = Field(ge=0)
    endpoint_checked: str | None = None


class HealthCheckOut(ORMBase):
    id: int
    service_id: int
    checked_at: datetime
    response_time_ms: float
    status_code: int
    is_healthy: bool
    cpu_percent: float
    memory_percent: float
    error_rate_percent: float
    endpoint_checked: str | None
