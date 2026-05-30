from pydantic import BaseModel, Field, model_validator, ConfigDict
from typing import Optional, List
from uuid import UUID
from datetime import date, datetime


class CampaignBase(BaseModel):
    name: str = Field(..., min_length=1)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def end_after_start(self) -> "CampaignBase":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class CampaignCreate(CampaignBase):
    pass


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    @model_validator(mode="after")
    def end_after_start(self) -> "CampaignUpdate":
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class CampaignRead(CampaignBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ValueBase(BaseModel):
    value_type: str
    value: float = Field(..., ge=0)


class ValueCreate(ValueBase):
    pass


class ValueUpdate(BaseModel):
    value: Optional[float] = Field(None, ge=0)
    is_locked: Optional[bool] = None


class ValueRead(BaseModel):
    id: UUID
    campaign_id: UUID
    value_type: str
    value: float
    is_locked: bool
    status: str
    changed_by_user_id: Optional[str] = None
    changed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class StatusUpdate(BaseModel):
    status: str


class LockUpdate(BaseModel):
    is_locked: bool


class CalendarValueRead(BaseModel):
    id: UUID
    value_type: str
    value: float
    is_locked: bool
    status: str

    model_config = ConfigDict(from_attributes=True)


class CalendarCampaignRead(BaseModel):
    id: UUID
    name: str
    start_date: date
    end_date: date
    values: List[CalendarValueRead]

    model_config = ConfigDict(from_attributes=True)


class TokenRequest(BaseModel):
    client_id: str
    client_secret: str


class RefreshRequest(BaseModel):
    refresh_token: str


class AgentRegister(BaseModel):
    name: str
    scopes: List[str] = []


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_token: Optional[str] = None
