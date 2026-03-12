from celery.utils.log import get_task_logger
from sqlalchemy.orm import Session

from app.analysis.deployment_scorer import calculate_service_metrics
from app.analysis.health_scorer import score_service_health
from app.analysis.incident_correlator import correlate_incidents
from app.core.database import SessionLocal
from app.models.service import Service
from app.workers.celery_app import celery_app

logger = get_task_logger(__name__)


def _db() -> Session:
    return SessionLocal()


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 5})
def run_health_scoring(self):
    db = _db()
    try:
        services = db.query(Service).all()
        for service in services:
            score_service_health(db, service)
        logger.info("Scored %s services", len(services))
        return {"scored": len(services)}
    finally:
        db.close()


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 5})
def run_incident_correlation(self):
    db = _db()
    try:
        incidents = correlate_incidents(db)
        logger.info("Created %s incidents", len(incidents))
        return {"incidents_created": len(incidents)}
    finally:
        db.close()


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 5})
def run_deployment_scoring(self):
    db = _db()
    try:
        services = db.query(Service).all()
        result = {}
        for service in services:
            result[service.name] = calculate_service_metrics(db, service.id)
        logger.info("Updated deployment metrics for %s services", len(services))
        return result
    finally:
        db.close()
