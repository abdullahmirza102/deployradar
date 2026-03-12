from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HealthHistoryPoint(BaseModel):
    checked_at: datetime
    health_score: float
    response_time_ms: float
    error_rate_percent: float
    cpu_percent: float
    memory_percent: float
