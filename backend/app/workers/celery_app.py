from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "deployradar",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "score-services-every-minute": {
            "task": "app.workers.tasks.run_health_scoring",
            "schedule": 60.0,
        },
        "correlate-incidents-every-2-min": {
            "task": "app.workers.tasks.run_incident_correlation",
            "schedule": 120.0,
        },
        "update-deployment-metrics-every-5-min": {
            "task": "app.workers.tasks.run_deployment_scoring",
            "schedule": 300.0,
        },
    },
    task_default_retry_delay=5,
    task_routes={
        "app.workers.tasks.run_health_scoring": {"queue": "health"},
        "app.workers.tasks.run_incident_correlation": {"queue": "incidents"},
        "app.workers.tasks.run_deployment_scoring": {"queue": "metrics"},
    },
)
