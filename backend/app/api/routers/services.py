from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analysis.health_scorer import score_service_health
from app.analysis.deployment_scorer import calculate_service_metrics
from app.core.database import get_db
from app.models.deployment import Deployment
from app.models.health_check import HealthCheck
from app.models.incident import Incident
from app.models.service import Service
from app.schemas.common import HealthHistoryPoint
from app.schemas.health import HealthCheckCreate, HealthCheckOut
from app.schemas.service import ServiceCreate, ServiceDetail, ServiceOut
from app.services.event_bus import invalidate_dashboard_cache, publish_event

router = APIRouter()


@router.get("", response_model=list[ServiceOut])
def list_services(db: Session = Depends(get_db)):
    services = db.query(Service).order_by(Service.name.asc()).all()
    for service in services:
        calculate_service_metrics(db, service.id)
    return services


@router.get("/{service_id}", response_model=ServiceDetail)
def get_service(service_id: int, db: Session = Depends(get_db)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    recent_deployments = (
        db.query(Deployment)
        .filter(Deployment.service_id == service_id)
        .order_by(Deployment.started_at.desc())
        .limit(20)
        .all()
    )
    active_incidents = (
        db.query(Incident)
        .filter(Incident.service_id == service_id, Incident.status.in_(["open", "investigating"]))
        .order_by(Incident.detected_at.desc())
        .all()
    )

    payload = ServiceDetail.model_validate(service)
    payload.recent_deployments = [
        {
            "id": d.id,
            "version": d.version,
            "status": d.status,
            "deployed_by": d.deployed_by,
            "started_at": d.started_at,
            "completed_at": d.completed_at,
            "duration_seconds": d.duration_seconds,
            "caused_incident": d.caused_incident,
        }
        for d in recent_deployments
    ]
    payload.active_incidents = [
        {
            "id": i.id,
            "title": i.title,
            "severity": i.severity,
            "status": i.status,
            "detected_at": i.detected_at,
            "root_cause_hint": i.root_cause_hint,
        }
        for i in active_incidents
    ]
    return payload


@router.post("", response_model=ServiceOut, status_code=201)
def create_service(data: ServiceCreate, db: Session = Depends(get_db)):
    if db.query(Service).filter(Service.name == data.name).first():
        raise HTTPException(status_code=409, detail="Service already exists")

    service = Service(
        name=data.name,
        repo_url=data.repo_url,
        language=data.language,
        team=data.team,
        owner_email=data.owner_email,
        current_version=data.current_version,
    )
    db.add(service)
    db.commit()
    db.refresh(service)

    publish_event(
        db,
        "service_registered",
        f"Service registered: {service.name}",
        {"service_id": service.id, "service_name": service.name},
    )
    invalidate_dashboard_cache()
    return service


@router.get("/{service_id}/health-history", response_model=list[HealthHistoryPoint])
def get_health_history(
    service_id: int,
    hours: int = Query(24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    since = datetime.utcnow() - timedelta(hours=hours)
    checks = (
        db.query(HealthCheck)
        .filter(HealthCheck.service_id == service_id, HealthCheck.checked_at >= since)
        .order_by(HealthCheck.checked_at.asc())
        .all()
    )
    points: list[HealthHistoryPoint] = []
    for c in checks:
        health_score = max(0.0, 100 - (c.error_rate_percent * 5 + c.response_time_ms / 100))
        points.append(
            HealthHistoryPoint(
                checked_at=c.checked_at,
                health_score=round(health_score, 2),
                response_time_ms=c.response_time_ms,
                error_rate_percent=c.error_rate_percent,
                cpu_percent=c.cpu_percent,
                memory_percent=c.memory_percent,
            )
        )
    return points


@router.post("/{service_id}/health-check", response_model=HealthCheckOut, status_code=201)
def create_health_check(service_id: int, data: HealthCheckCreate, db: Session = Depends(get_db)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    check = HealthCheck(service_id=service_id, **data.model_dump())
    db.add(check)
    db.commit()
    db.refresh(check)

    score_service_health(db, service)
    invalidate_dashboard_cache()
    return check
