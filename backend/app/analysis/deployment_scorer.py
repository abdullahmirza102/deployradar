from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.deployment import Deployment
from app.models.incident import Incident
from app.models.rollback import Rollback
from app.models.service import Service


def calculate_service_metrics(db: Session, service_id: int) -> dict:
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        return {}

    now = datetime.utcnow()
    week_ago = now - timedelta(days=7)

    weekly_deploys = (
        db.query(func.count(Deployment.id))
        .filter(Deployment.service_id == service_id, Deployment.started_at >= week_ago)
        .scalar()
        or 0
    )
    service.deployment_frequency = float(weekly_deploys)

    recent_30 = (
        db.query(Deployment)
        .filter(Deployment.service_id == service_id)
        .order_by(Deployment.started_at.desc())
        .limit(30)
        .all()
    )
    success_rate = 0.0
    mean_duration = 0.0
    if recent_30:
        success = len([d for d in recent_30 if d.status == "success"])
        success_rate = round((success / len(recent_30)) * 100, 2)
        durations = [d.duration_seconds for d in recent_30 if d.duration_seconds is not None]
        mean_duration = round(sum(durations) / len(durations), 2) if durations else 0.0

    rollback_count = db.query(func.count(Rollback.id)).filter(Rollback.service_id == service_id).scalar() or 0
    rollback_rate = round((rollback_count / max(len(recent_30), 1)) * 100, 2)

    resolved = (
        db.query(Incident)
        .filter(
            Incident.service_id == service_id,
            Incident.status == "resolved",
            Incident.duration_minutes.isnot(None),
        )
        .all()
    )
    mttr = round(sum(i.duration_minutes or 0 for i in resolved) / len(resolved), 2) if resolved else 0.0

    db.commit()

    return {
        "deployment_frequency": float(weekly_deploys),
        "success_rate": success_rate,
        "mean_deployment_duration": mean_duration,
        "rollback_rate": rollback_rate,
        "mttr_minutes": mttr,
        "dora": {
            "deployment_frequency": float(weekly_deploys),
            "change_failure_rate": round(100 - success_rate, 2),
            "mttr_minutes": mttr,
            "lead_time_hours": round(mean_duration / 3600, 3),
        },
    }
