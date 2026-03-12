from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.health_check import HealthCheck
from app.models.service import Service
from app.services.event_bus import invalidate_dashboard_cache, publish_event


def compute_health_score(
    response_time_ms: float,
    error_rate_percent: float,
    cpu_percent: float,
    memory_percent: float,
    consecutive_failures: int,
) -> float:
    response_penalty = min(max((response_time_ms - 200) / 1800, 0), 1) * 30
    error_penalty = min(max(error_rate_percent / 10, 0), 1) * 40
    cpu_penalty = min(max((cpu_percent - 60) / 40, 0), 1) * 15
    memory_penalty = min(max((memory_percent - 70) / 30, 0), 1) * 15
    failure_penalty = min(consecutive_failures * 4, 20)

    score = 100 - (response_penalty + error_penalty + cpu_penalty + memory_penalty + failure_penalty)
    return round(max(0, min(score, 100)), 2)


def score_service_health(db: Session, service: Service) -> float:
    latest = (
        db.query(HealthCheck)
        .filter(HealthCheck.service_id == service.id)
        .order_by(HealthCheck.checked_at.desc())
        .first()
    )
    if not latest:
        service.health_status = "unknown"
        service.health_score = 100.0
        db.commit()
        return service.health_score

    window_start = datetime.utcnow() - timedelta(hours=1)
    recent = (
        db.query(HealthCheck)
        .filter(HealthCheck.service_id == service.id, HealthCheck.checked_at >= window_start)
        .order_by(HealthCheck.checked_at.desc())
        .limit(20)
        .all()
    )
    consecutive_failures = 0
    for check in recent:
        if check.is_healthy:
            break
        consecutive_failures += 1

    old_status = service.health_status
    old_score = service.health_score

    score = compute_health_score(
        response_time_ms=latest.response_time_ms,
        error_rate_percent=latest.error_rate_percent,
        cpu_percent=latest.cpu_percent,
        memory_percent=latest.memory_percent,
        consecutive_failures=consecutive_failures,
    )
    service.health_score = score
    service.last_health_check = latest.checked_at

    if score < 40:
        service.health_status = "down"
    elif score < 70:
        service.health_status = "degraded"
    else:
        service.health_status = "healthy"

    db.commit()

    if old_status != service.health_status or abs(old_score - score) >= 8:
        publish_event(
            db,
            "health_change",
            f"{service.name} health changed {old_score:.0f} -> {score:.0f} ({service.health_status})",
            {
                "service_id": service.id,
                "service_name": service.name,
                "old_score": old_score,
                "new_score": score,
                "status": service.health_status,
            },
        )
        invalidate_dashboard_cache()

    return score
