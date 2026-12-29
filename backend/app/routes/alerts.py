from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_admin, get_current_user
from app.db.session import get_db
from app.models.alert import Alert
from app.models.report import Report
from app.models.user import User
from app.schemas.alert import AlertCreate, AlertOut, BroadcastAlertCreate

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("/active", response_model=List[AlertOut])
def get_active_alerts(db: Session = Depends(get_db)) -> List[AlertOut]:
    now = datetime.now(timezone.utc)
    rows = (
        db.query(Alert)
        .filter(Alert.is_active.is_(True), Alert.expires_at > now)
        .order_by(Alert.severity.desc(), Alert.created_at.desc())
        .all()
    )
    return [AlertOut.model_validate(a) for a in rows]


@router.post("", response_model=AlertOut, status_code=status.HTTP_201_CREATED)
def create_alert(
    payload: AlertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AlertOut:
    alert = Alert(
        title=payload.title.strip(),
        message=payload.message.strip(),
        hazard_type=payload.hazard_type,
        severity=payload.severity,
        is_active=True,
        created_by=current_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=payload.expires_in_hours),
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return AlertOut.model_validate(alert)


@router.post("/{alert_id}/deactivate", response_model=AlertOut)
def deactivate_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AlertOut:
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    alert.is_active = False
    db.commit()
    db.refresh(alert)
    return AlertOut.model_validate(alert)


@router.post("/broadcast", response_model=AlertOut, status_code=status.HTTP_201_CREATED)
def broadcast_alert(
    payload: BroadcastAlertCreate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_current_admin),
) -> AlertOut:
    alert = Alert(
        title=payload.title.strip(),
        message=payload.message.strip(),
        hazard_type=payload.hazard_type,
        severity=payload.severity,
        is_active=True,
        created_by=admin_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=payload.expires_in_hours),
    )
    db.add(alert)
    db.add(
        Report(
            source="manual",
            title=payload.title.strip(),
            body=payload.message.strip(),
            hazard_type=payload.hazard_type,
            severity=payload.severity,
            sentiment=-0.65,
            lat=14.82,
            lng=88.45,
            location_name="Bay of Bengal",
            created_by=admin_user.id,
        )
    )
    db.commit()
    db.refresh(alert)
    return AlertOut.model_validate(alert)
