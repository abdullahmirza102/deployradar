from datetime import datetime, timedelta

from app.analysis.incident_correlator import correlate_incidents
from app.models.deployment import Deployment
from app.models.health_check import HealthCheck


def test_correlator_links_recent_deploy_to_incident(db_session, service_factory):
    service = service_factory("payment-gateway")
    deployment = Deployment(
        service_id=service.id,
        version="2.4.1",
        previous_version="2.4.0",
        deployed_by="john.doe",
        deploy_source="github_actions",
        environment="production",
        status="success",
        started_at=datetime.utcnow() - timedelta(minutes=7),
        completed_at=datetime.utcnow() - timedelta(minutes=6),
        duration_seconds=120,
        config_changes={"DB_CONNECTION_POOL_SIZE": "70"},
    )
    db_session.add(deployment)
    db_session.commit()

    db_session.add_all(
        [
            HealthCheck(
                service_id=service.id,
                checked_at=datetime.utcnow() - timedelta(minutes=10),
                response_time_ms=140,
                status_code=200,
                is_healthy=True,
                cpu_percent=40,
                memory_percent=52,
                error_rate_percent=0.2,
                endpoint_checked="/health",
            ),
            HealthCheck(
                service_id=service.id,
                checked_at=datetime.utcnow() - timedelta(minutes=2),
                response_time_ms=2200,
                status_code=503,
                is_healthy=False,
                cpu_percent=90,
                memory_percent=86,
                error_rate_percent=6.0,
                endpoint_checked="/health",
            ),
        ]
    )
    db_session.commit()

    incidents = correlate_incidents(db_session)

    assert len(incidents) == 1
    assert incidents[0].deployment_id == deployment.id
    assert incidents[0].is_deployment_caused is True
