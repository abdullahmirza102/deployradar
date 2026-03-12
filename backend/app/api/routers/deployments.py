from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analysis.deployment_scorer import calculate_service_metrics
from app.core.database import get_db
from app.models.deployment import Deployment
from app.models.rollback import Rollback
from app.models.service import Service
from app.schemas.deployment import (
    DeploymentCreate,
    DeploymentOut,
    DeploymentStatusUpdate,
    RollbackTrigger,
)
from app.services.event_bus import invalidate_dashboard_cache, publish_event

router = APIRouter()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@router.get("", response_model=list[DeploymentOut])
def list_deployments(
    service_id: int | None = None,
    env: str | None = None,
    status: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(Deployment)
    if service_id:
        query = query.filter(Deployment.service_id == service_id)
    if env:
        query = query.filter(Deployment.environment == env)
    if status:
        query = query.filter(Deployment.status == status)
    return query.order_by(Deployment.started_at.desc()).limit(limit).all()


@router.post("", response_model=DeploymentOut, status_code=201)
def create_deployment(data: DeploymentCreate, db: Session = Depends(get_db)):
    service = db.query(Service).filter(Service.id == data.service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    deployment = Deployment(**data.model_dump())
    db.add(deployment)

    service.previous_version = service.current_version
    service.current_version = data.version
    db.commit()
    db.refresh(deployment)

    publish_event(
        db,
        "deployment_started",
        f"{service.name} {data.version} -> {data.status.upper()}",
        {
            "deployment_id": deployment.id,
            "service_id": service.id,
            "service_name": service.name,
            "version": deployment.version,
            "status": deployment.status,
        },
    )
    invalidate_dashboard_cache()
    calculate_service_metrics(db, service.id)
    return deployment


@router.patch("/{deployment_id}/status", response_model=DeploymentOut)
def update_deployment_status(
    deployment_id: int,
    data: DeploymentStatusUpdate,
    db: Session = Depends(get_db),
):
    deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    deployment.status = data.status
    if data.status in {"success", "failed", "rolled_back"}:
        deployment.completed_at = now_utc()
        started_at = as_utc(deployment.started_at)
        deployment.duration_seconds = int((deployment.completed_at - started_at).total_seconds())

    db.commit()
    db.refresh(deployment)

    service = db.query(Service).filter(Service.id == deployment.service_id).first()
    publish_event(
        db,
        "deployment_completed" if data.status in {"success", "failed", "rolled_back"} else "deployment_update",
        f"{service.name if service else 'service'} deployment {deployment.version} status={data.status}",
        {
            "deployment_id": deployment.id,
            "service_id": deployment.service_id,
            "service_name": service.name if service else None,
            "status": deployment.status,
            "version": deployment.version,
        },
    )
    invalidate_dashboard_cache()
    if service:
        calculate_service_metrics(db, service.id)
    return deployment


@router.post("/{deployment_id}/rollback")
def trigger_rollback(
    deployment_id: int,
    request: RollbackTrigger,
    db: Session = Depends(get_db),
):
    deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    service = db.query(Service).filter(Service.id == deployment.service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    target = deployment.previous_version or service.previous_version or "unknown"
    rollback = Rollback(
        deployment_id=deployment.id,
        service_id=service.id,
        triggered_by=request.triggered_by,
        target_version=target,
        rollback_status="completed",
        completed_at=now_utc(),
        success=True,
    )
    deployment.status = "rolled_back"
    deployment.completed_at = deployment.completed_at or now_utc()
    if deployment.duration_seconds is None:
        started_at = as_utc(deployment.started_at)
        deployment.duration_seconds = int((deployment.completed_at - started_at).total_seconds())

    service.current_version = target
    db.add(rollback)
    db.commit()

    publish_event(
        db,
        "rollback_triggered",
        f"Rollback triggered for {service.name} to {target}",
        {
            "deployment_id": deployment.id,
            "service_id": service.id,
            "service_name": service.name,
            "target_version": target,
            "triggered_by": request.triggered_by,
        },
    )
    invalidate_dashboard_cache()
    calculate_service_metrics(db, service.id)

    return {
        "rollback_id": rollback.id,
        "service_id": service.id,
        "deployment_id": deployment.id,
        "target_version": target,
        "success": True,
    }


@router.get("/{deployment_id}/diff")
def deployment_diff(deployment_id: int, db: Session = Depends(get_db)):
    deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    previous = (
        db.query(Deployment)
        .filter(
            Deployment.service_id == deployment.service_id,
            Deployment.id < deployment.id,
        )
        .order_by(Deployment.id.desc())
        .first()
    )

    return {
        "deployment_id": deployment.id,
        "current_version": deployment.version,
        "previous_version": previous.version if previous else deployment.previous_version,
        "config_changes": deployment.config_changes or {},
        "commit_sha": deployment.commit_sha,
        "branch": deployment.branch,
        "message": deployment.commit_message,
    }
