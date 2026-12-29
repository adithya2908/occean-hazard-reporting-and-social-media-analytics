from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

HazardType = Literal["oil_spill", "flooding", "storm_surge", "tsunami"]
ReportSource = Literal["manual", "twitter", "reddit", "news", "sms", "live"]


class ReportCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    body: str = Field(..., min_length=3, max_length=5000)
    hazard_type: HazardType
    severity: int = Field(..., ge=1, le=5)
    sentiment: Optional[float] = Field(default=None, ge=-1.0, le=1.0)
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    location_name: Optional[str] = Field(default=None, max_length=255)
    source: ReportSource = "manual"


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    title: str
    body: str
    hazard_type: str
    severity: int
    sentiment: Optional[float] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    location_name: Optional[str] = None
    created_by: Optional[int] = None
    created_at: datetime
