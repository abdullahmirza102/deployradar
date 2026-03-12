import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.redis_client import redis_client
from app.models.activity_event import ActivityEvent
from app.models.deployment import Deployment
from app.models.incident import Incident
from app.models.service import Service
from app.schemas.dashboard import DashboardOverview
from app.services.metrics import calculate_mttr_minutes, calculate_success_rate_7d

router = APIRouter()


@router.get("/overview", response_model=DashboardOverview)
def overview(db: Session = Depends(get_db)):
    cache_key = "dashboard:overview"
    cached = None
    try:
        cached = redis_client.get(cache_key)
    except Exception:
        cached = None
    if cached:
        return DashboardOverview.model_validate_json(cached)

    now = datetime.utcnow()
    start_today = datetime(now.year, now.month, now.day)
    week_ago = now - timedelta(days=7)

    total_services = db.query(func.count(Service.id)).scalar() or 0
    healthy_count = db.query(func.count(Service.id)).filter(Service.health_status == "healthy").scalar() or 0
    degraded_count = (
        db.query(func.count(Service.id)).filter(Service.health_status == "degraded").scalar() or 0
    )
    down_count = db.query(func.count(Service.id)).filter(Service.health_status == "down").scalar() or 0

    deployments_today = (
        db.query(func.count(Deployment.id)).filter(Deployment.started_at >= start_today).scalar() or 0
    )
    deployments_week = (
        db.query(func.count(Deployment.id)).filter(Deployment.started_at >= week_ago).scalar() or 0
    )

    open_incidents = (
        db.query(Incident.severity, func.count(Incident.id))
        .filter(Incident.status.in_(["open", "investigating"]))
        .group_by(Incident.severity)
        .all()
    )
    open_incidents_by_severity = {severity: count for severity, count in open_incidents}

    top_services_rows = (
        db.query(Service.name, func.count(Deployment.id).label("deploy_count"))
        .join(Deployment, Deployment.service_id == Service.id)
        .group_by(Service.id)
        .order_by(func.count(Deployment.id).desc())
        .limit(5)
        .all()
    )

    top_services = [{"name": row.name, "deploy_count": row.deploy_count} for row in top_services_rows]

    recent_events = db.query(ActivityEvent).order_by(ActivityEvent.created_at.desc()).limit(20).all()
    recent_activity = [
        {
            "id": e.id,
            "event_type": e.event_type,
            "service_name": e.service_name,
            "message": e.message,
            "payload": e.payload,
            "created_at": e.created_at,
        }
        for e in recent_events
    ]

    data = DashboardOverview(
        total_services=total_services,
        healthy_count=healthy_count,
        degraded_count=degraded_count,
        down_count=down_count,
        deployments_today=deployments_today,
        deployments_week=deployments_week,
        open_incidents_by_severity=open_incidents_by_severity,
        deployment_success_rate_7d=calculate_success_rate_7d(db),
        mttr_minutes=calculate_mttr_minutes(db),
        top_services=top_services,
        recent_activity=recent_activity,
    )

    try:
        redis_client.setex(cache_key, 60, data.model_dump_json())
    except Exception:
        pass
    return data
