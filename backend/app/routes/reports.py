from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.report import Report
from app.models.user import User
from app.schemas.report import ReportCreate, ReportOut

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("", response_model=List[ReportOut])
def list_reports(
    hazard_type: Optional[str] = Query(default=None),
    source: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> List[ReportOut]:
    query = db.query(Report)
    if hazard_type:
        query = query.filter(Report.hazard_type == hazard_type)
    if source:
        query = query.filter(Report.source == source)
    rows = query.order_by(Report.created_at.desc()).limit(limit).all()
    return [ReportOut.model_validate(r) for r in rows]


@router.get("/map", response_model=List[ReportOut])
def list_map_reports(
    days: Optional[int] = Query(default=None, ge=1, le=365),
    hazard_type: Optional[str] = Query(default=None),
    limit: int = Query(default=500, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> List[ReportOut]:
    query = db.query(Report).filter(Report.lat.is_not(None), Report.lng.is_not(None))
    if days is not None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = query.filter(Report.created_at >= cutoff)
    if hazard_type:
        query = query.filter(Report.hazard_type == hazard_type)
    rows = query.order_by(Report.created_at.desc()).limit(limit).all()
    return [ReportOut.model_validate(r) for r in rows]


@router.get("/{report_id}", response_model=ReportOut)
def get_report(report_id: int, db: Session = Depends(get_db)) -> ReportOut:
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    return ReportOut.model_validate(report)


@router.post("", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportOut:
    report = Report(
        source=payload.source,
        title=payload.title.strip(),
        body=payload.body.strip(),
        hazard_type=payload.hazard_type,
        severity=payload.severity,
        sentiment=payload.sentiment,
        lat=payload.lat,
        lng=payload.lng,
        location_name=payload.location_name.strip() if payload.location_name else None,
        created_by=current_user.id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ReportOut.model_validate(report)
