from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.deployment import Deployment
from app.models.incident import Incident


def calculate_mttr_minutes(db: Session) -> float:
    rows = (
        db.query(Incident)
        .filter(Incident.status == "resolved", Incident.duration_minutes.isnot(None))
        .all()
    )
    if not rows:
        return 0.0
    return round(sum(r.duration_minutes or 0 for r in rows) / len(rows), 2)


def calculate_success_rate_7d(db: Session) -> float:
    cutoff = datetime.utcnow() - timedelta(days=7)
    total = db.query(func.count(Deployment.id)).filter(Deployment.started_at >= cutoff).scalar() or 0
    if total == 0:
        return 0.0
    success = (
        db.query(func.count(Deployment.id))
        .filter(Deployment.started_at >= cutoff, Deployment.status == "success")
        .scalar()
        or 0
    )
    return round(success * 100 / total, 2)
