"""What happens to a room when its incident is closed.

Resolving an incident means the fire is out. In this simulation the room's sensors then settle back
to normal (cooler, little smoke) and its risk is recomputed with the same risk engine, so the fire,
the smoke and the red risk colour disappear from the building. (With real sensors the next real
readings would do this; here it is a simulated recovery.)
"""
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import models as m
from app.services.risk_engine import calculate_risk

RECOVERED_TEMP_MAX = 30.0
RECOVERED_SMOKE_MAX = 8.0


def other_active_incident(db: Session, room_id: str, ignore_id: str = None) -> bool:
    q = db.query(m.Incident).filter(m.Incident.room_id == room_id, m.Incident.status == "active")
    if ignore_id:
        q = q.filter(m.Incident.incident_id != ignore_id)
    return db.query(q.exists()).scalar()


def extinguish_room(db: Session, room: m.Room, actor: str, incident_id: str = None) -> None:
    """Fire out: no fire status, normal temperature/smoke, risk recomputed. Adds one timeline line."""
    if room is None:
        return
    was_burning = room.fire_status in ("active", "smoke", "contained") or (room.risk_level in ("High Risk", "Critical"))
    room.fire_status = "none"
    room.temperature = min(room.temperature if room.temperature is not None else RECOVERED_TEMP_MAX, RECOVERED_TEMP_MAX)
    room.smoke_level = min(room.smoke_level if room.smoke_level is not None else RECOVERED_SMOKE_MAX, RECOVERED_SMOKE_MAX)
    room.risk_level = calculate_risk(room.temperature, room.smoke_level, 0.0, False, "none",
                                     room.occupants_count or 0)["risk_level"]
    if was_burning:
        db.add(m.IncidentTimeline(
            incident_id=incident_id, timestamp=datetime.utcnow(), actor=actor,
            event=f"Fire out in {room.room_id} - room readings back to normal (simulated recovery)"))