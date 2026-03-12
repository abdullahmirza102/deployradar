from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.activity_event import ActivityEvent
from app.models.incident import Incident
from app.schemas.incident import IncidentOut, IncidentUpdate
from app.services.event_bus import invalidate_dashboard_cache, publish_event

router = APIRouter()


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    status: str | None = "open",
    severity: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Incident)
    if status:
        query = query.filter(Incident.status == status)
    if severity:
        query = query.filter(Incident.severity == severity)
    return query.order_by(Incident.detected_at.desc()).all()


@router.patch("/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: int, data: IncidentUpdate, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    if data.status:
        incident.status = data.status
        if data.status == "resolved" and not incident.resolved_at:
            incident.resolved_at = datetime.utcnow()
            incident.duration_minutes = int(
                (incident.resolved_at - incident.detected_at).total_seconds() // 60
            )
    if data.resolution_notes is not None:
        incident.resolution_notes = data.resolution_notes

    db.commit()
    db.refresh(incident)

    publish_event(
        db,
        "incident_update",
        f"Incident {incident.id} status={incident.status}",
        {
            "incident_id": incident.id,
            "service_id": incident.service_id,
            "status": incident.status,
            "severity": incident.severity,
        },
    )
    invalidate_dashboard_cache()
    return incident


@router.get("/{incident_id}/timeline")
def incident_timeline(incident_id: int, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    events = (
        db.query(ActivityEvent)
        .filter(ActivityEvent.created_at >= incident.detected_at)
        .order_by(ActivityEvent.created_at.asc())
        .all()
    )

    # Portable fallback filtering in Python because JSON operators vary between SQLite/Postgres.
    timeline = []
    for event in events:
        payload = event.payload or {}
        if payload.get("incident_id") == incident.id or payload.get("service_id") == incident.service_id:
            timeline.append(
                {
                    "event_type": event.event_type,
                    "message": event.message,
                    "payload": payload,
                    "created_at": event.created_at,
                }
            )
    return timeline
