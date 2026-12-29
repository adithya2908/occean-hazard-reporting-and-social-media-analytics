from typing import Any, Dict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.report import Report
from app.services.integrity import run_integrity_checks

router = APIRouter(prefix="/integrity", tags=["Data Integrity"])


@router.get("/summary")
def integrity_summary(db: Session = Depends(get_db)) -> Dict[str, Any]:
    reports = db.query(Report).order_by(Report.created_at.desc()).all()
    return run_integrity_checks(reports)
