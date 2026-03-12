from pydantic import BaseModel


class DashboardOverview(BaseModel):
    total_services: int
    healthy_count: int
    degraded_count: int
    down_count: int
    deployments_today: int
    deployments_week: int
    open_incidents_by_severity: dict
    deployment_success_rate_7d: float
    mttr_minutes: float
    top_services: list[dict]
    recent_activity: list[dict]
