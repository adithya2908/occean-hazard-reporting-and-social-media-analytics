from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class SmsMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phone_masked: str
    raw_text: str
    parsed_hazard: Optional[str] = None
    status: str
    report_id: Optional[int] = None
    received_at: datetime
