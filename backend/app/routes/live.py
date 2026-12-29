from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_admin
from app.db.session import get_db
from app.models.live_event import LiveEvent
from app.models.user import User
from app.services.live_feeds import refresh_live_events

router = APIRouter(prefix="/live", tags=["Live Feed"])

_last_offline_state = False


@router.get("/events")
def list_live_events(
    source: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    query = db.query(LiveEvent)
    if source:
        query = query.filter(LiveEvent.source == source)
    rows = query.order_by(LiveEvent.issued_at.desc()).limit(limit).all()
    events = [
        {
            "id": e.id,
            "external_id": e.external_id,
            "source": e.source,
            "event_type": e.event_type,
            "title": e.title,
            "lat": e.lat,
            "lng": e.lng,
            "magnitude": e.magnitude,
            "severity": e.severity,
            "issued_at": e.issued_at.isoformat(),
            "fetched_at": e.fetched_at.isoformat(),
        }
        for e in rows
    ]
    return {
        "events": events,
        "offline": _last_offline_state,
        "count": len(events),
        "server_time": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/refresh")
async def trigger_refresh(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_current_admin),
) -> Dict[str, Any]:
    global _last_offline_state
    res = await refresh_live_events(db)
    _last_offline_state = bool(res.get("offline", False))
    return res
