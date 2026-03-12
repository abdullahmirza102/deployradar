from datetime import datetime
import json

from sqlalchemy.orm import Session

from app.core.redis_client import redis_client
from app.models.activity_event import ActivityEvent

EVENT_CHANNEL = "deployradar.events"


def publish_event(db: Session, event_type: str, message: str, payload: dict | None = None):
    payload = payload or {}
    event = ActivityEvent(
        event_type=event_type,
        service_name=payload.get("service_name"),
        message=message,
        payload=payload,
        created_at=datetime.utcnow(),
    )
    db.add(event)
    db.commit()

    wire_payload = {
        "event_type": event_type,
        "message": message,
        "payload": payload,
        "created_at": event.created_at.isoformat(),
    }
    try:
        redis_client.publish(EVENT_CHANNEL, json.dumps(wire_payload))
    except Exception:
        # Keep API write-path resilient even when Redis is unavailable.
        pass


def invalidate_dashboard_cache():
    try:
        redis_client.delete("dashboard:overview")
    except Exception:
        pass
