from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

HazardType = Literal["oil_spill", "flooding", "storm_surge", "tsunami"]


class AlertCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=120)
    message: str = Field(..., min_length=3, max_length=2000)
    hazard_type: Optional[HazardType] = None
    severity: int = Field(..., ge=1, le=5)
    expires_in_hours: int = Field(default=24, ge=1, le=720)


class BroadcastAlertCreate(BaseModel):
    hazard_type: HazardType
    severity: int = Field(..., ge=1, le=5)
    title: str = Field(..., min_length=3, max_length=120)
    message: str = Field(..., min_length=3, max_length=2000)
    expires_in_hours: int = Field(default=24, ge=1, le=720)


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    message: str
    hazard_type: Optional[str] = None
    severity: int
    is_active: bool
    created_by: Optional[int] = None
    created_at: datetime
    expires_at: datetime
