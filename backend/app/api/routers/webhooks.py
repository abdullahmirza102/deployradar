from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.deployment import Deployment
from app.models.service import Service
from app.schemas.webhooks import GitHubWebhook, GitLabWebhook
from app.services.event_bus import invalidate_dashboard_cache, publish_event

router = APIRouter()


def _ensure_service(db: Session, name: str, repo_url: str | None = None) -> Service:
    service = db.query(Service).filter(Service.name == name).first()
    if service:
        return service
    service = Service(name=name, repo_url=repo_url, health_status="unknown", health_score=100)
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@router.post("/github")
def github_webhook(payload: GitHubWebhook, db: Session = Depends(get_db)):
    repo = payload.repository
    deploy = payload.deployment
    actor = (payload.sender or {}).get("login") or deploy.get("creator", {}).get("login")

    service = _ensure_service(db, repo.get("name", "unknown-service"), repo.get("html_url"))
    deployment = Deployment(
        service_id=service.id,
        version=deploy.get("ref", "unknown"),
        previous_version=service.current_version,
        deployed_by=actor,
        deploy_source="github_actions",
        environment=deploy.get("environment", "production"),
        status="running",
        started_at=datetime.utcnow(),
        commit_sha=deploy.get("sha"),
        commit_message=deploy.get("description"),
        branch=deploy.get("ref"),
        config_changes={"task": "github_actions_webhook"},
    )
    service.previous_version = service.current_version
    service.current_version = deployment.version
    db.add(deployment)
    db.commit()
    db.refresh(deployment)

    publish_event(
        db,
        "webhook_github",
        f"GitHub webhook deployment received for {service.name} ({deployment.version})",
        {
            "service_id": service.id,
            "service_name": service.name,
            "deployment_id": deployment.id,
            "source": "github_actions",
        },
    )
    invalidate_dashboard_cache()
    return {"status": "accepted", "deployment_id": deployment.id}


@router.post("/gitlab")
def gitlab_webhook(payload: GitLabWebhook, db: Session = Depends(get_db)):
    project = payload.project
    attrs = payload.object_attributes
    user = payload.user or {}

    service = _ensure_service(db, project.get("name", "unknown-service"), project.get("web_url"))
    deployment = Deployment(
        service_id=service.id,
        version=attrs.get("ref", "unknown"),
        previous_version=service.current_version,
        deployed_by=user.get("username") or attrs.get("user", {}).get("name"),
        deploy_source="gitlab_ci",
        environment="production",
        status="running",
        started_at=datetime.utcnow(),
        commit_sha=attrs.get("sha"),
        commit_message=attrs.get("detailed_status") or attrs.get("status"),
        branch=attrs.get("ref"),
        config_changes={"task": "gitlab_ci_webhook"},
    )
    service.previous_version = service.current_version
    service.current_version = deployment.version
    db.add(deployment)
    db.commit()
    db.refresh(deployment)

    publish_event(
        db,
        "webhook_gitlab",
        f"GitLab webhook deployment received for {service.name} ({deployment.version})",
        {
            "service_id": service.id,
            "service_name": service.name,
            "deployment_id": deployment.id,
            "source": "gitlab_ci",
        },
    )
    invalidate_dashboard_cache()
    return {"status": "accepted", "deployment_id": deployment.id}
