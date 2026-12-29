from typing import List

from fastapi import APIRouter, Depends, Form
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.deps import get_current_admin
from app.db.session import get_db
from app.models.report import Report
from app.models.sms_message import SmsMessage
from app.models.user import User
from app.schemas.sms import SmsMessageOut
from app.services.sms_parser import mask_phone, parse_sms_body

router = APIRouter(prefix="/sms", tags=["SMS Reporting"])


@router.post("/inbound", response_class=PlainTextResponse)
def sms_inbound(
    Body: str = Form(default=""),
    From: str = Form(default=""),
    db: Session = Depends(get_db),
) -> str:
    parsed = parse_sms_body(Body)
    report_id = None
    if parsed["hazard_type"]:
        report = Report(
            source="sms",
            title=parsed["title"],
            body=parsed["raw_text"] or "Inbound SMS report",
            hazard_type=parsed["hazard_type"],
            severity=parsed["severity"],
            sentiment=-0.45,
            location_name=parsed["location_hint"],
        )
        db.add(report)
        db.flush()
        report_id = report.id

    sms = SmsMessage(
        phone_masked=mask_phone(From),
        raw_text=parsed["raw_text"][:300] or "(empty)",
        parsed_hazard=parsed["hazard_type"],
        status=parsed["status"],
        report_id=report_id,
    )
    db.add(sms)
    db.commit()
    db.refresh(sms)
    return f"Received. Ref {sms.id}. Stay safe."


@router.get("/messages", response_model=List[SmsMessageOut])
def list_sms_messages(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_current_admin),
) -> List[SmsMessageOut]:
    rows = db.query(SmsMessage).order_by(SmsMessage.received_at.desc()).limit(200).all()
    return [SmsMessageOut.model_validate(m) for m in rows]
