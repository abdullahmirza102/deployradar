from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.deployment import Deployment
from app.models.health_check import HealthCheck
from app.models.incident import Incident
from app.models.service import Service
from app.services.event_bus import invalidate_dashboard_cache, publish_event


def severity_from_drop(drop: float) -> str:
    if drop >= 45:
        return "critical"
    if drop >= 30:
        return "high"
    if drop >= 20:
        return "medium"
    return "low"


def generate_root_cause_hint(
    service_name: str,
    old_score: float,
    new_score: float,
    minutes_since: int,
    deployment: Deployment,
    memory_delta: float,
) -> str:
    config_keys = ", ".join(sorted((deployment.config_changes or {}).keys())) or "none detected"
    return (
        f"Health score dropped from {old_score:.0f} to {new_score:.0f} within {minutes_since} minutes "
        f"of {deployment.version} deployment by {deployment.deployed_by or 'unknown'}. "
        f"Possible causes: config change in {config_keys}, memory increase detected (+{memory_delta:.0f}%)."
    )


def correlate_incidents(db: Session) -> list[Incident]:
    created: list[Incident] = []
    now = datetime.utcnow()
    services = db.query(Service).all()

    for service in services:
        latest_deploy = (
            db.query(Deployment)
            .filter(
                Deployment.service_id == service.id,
                Deployment.status == "success",
                Deployment.completed_at.isnot(None),
            )
            .order_by(Deployment.completed_at.desc())
            .first()
        )
        if not latest_deploy:
            continue

        if latest_deploy.completed_at and (now - latest_deploy.completed_at) > timedelta(minutes=10):
            continue

        checks = (
            db.query(HealthCheck)
            .filter(HealthCheck.service_id == service.id)
            .order_by(HealthCheck.checked_at.desc())
            .limit(12)
            .all()
        )
        if len(checks) < 2:
            continue

        newest = checks[0]
        prior = checks[-1]

        old_score_proxy = max(0.0, 100 - (prior.error_rate_percent * 5 + prior.response_time_ms / 100))
        new_score_proxy = max(0.0, 100 - (newest.error_rate_percent * 5 + newest.response_time_ms / 100))
        drop = old_score_proxy - new_score_proxy
        if drop <= 20:
            continue

        existing_open = (
            db.query(Incident)
            .filter(
                Incident.service_id == service.id,
                Incident.deployment_id == latest_deploy.id,
                Incident.status.in_(["open", "investigating"]),
            )
            .first()
        )
        if existing_open:
            continue

        memory_delta = max(0.0, newest.memory_percent - prior.memory_percent)
        minutes_since = (
            int((newest.checked_at - latest_deploy.completed_at).total_seconds() // 60)
            if latest_deploy.completed_at
            else 0
        )

        incident = Incident(
            service_id=service.id,
            deployment_id=latest_deploy.id,
            title=f"Post-deployment degradation detected in {service.name}",
            description="Automatic incident created by DeployRadar correlator",
            severity=severity_from_drop(drop),
            status="open",
            detected_at=now,
            is_deployment_caused=True,
            root_cause_hint=generate_root_cause_hint(
                service.name,
                old_score_proxy,
                new_score_proxy,
                max(minutes_since, 1),
                latest_deploy,
                memory_delta,
            ),
        )
        latest_deploy.caused_incident = True
        db.add(incident)
        db.commit()
        db.refresh(incident)

        publish_event(
            db,
            "incident_detected",
            f"[INCIDENT] Correlator linked {service.name} to deploy {latest_deploy.version}",
            {
                "incident_id": incident.id,
                "service_id": service.id,
                "service_name": service.name,
                "deployment_id": latest_deploy.id,
                "severity": incident.severity,
            },
        )
        invalidate_dashboard_cache()
        created.append(incident)

    return created
