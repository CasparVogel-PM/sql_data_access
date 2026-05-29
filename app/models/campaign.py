from pydantic import BaseModel, Field, validator
from typing import Optional, List
from uuid import UUID
from datetime import date, datetime


class CampaignBase(BaseModel):
    name: str = Field(..., min_length=1)
    start_date: date
    end_date: date

    @validator("end_date")
    def end_after_start(cls, v, values):
        start = values.get("start_date")
        if start and v <= start:
            raise ValueError("end_date must be after start_date")
        return v


class CampaignCreate(CampaignBase):
    pass


class CampaignUpdate(BaseModel):
    name: Optional[str]
    start_date: Optional[date]
    end_date: Optional[date]

    @validator("end_date")
    def end_after_start(cls, v, values):
        start = values.get("start_date")
        if start and v and v <= start:
            raise ValueError("end_date must be after start_date")
        return v


class CampaignRead(CampaignBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class ValueBase(BaseModel):
    value_type: str
    value: float = Field(..., ge=0)


class ValueCreate(ValueBase):
    pass


class ValueUpdate(BaseModel):
    value: Optional[float] = Field(None, ge=0)
    is_locked: Optional[bool]


class ValueRead(ValueBase):
    id: UUID
    campaign_id: UUID
    is_locked: bool
    status: str
    changed_by_user_id: Optional[str]
    changed_at: Optional[datetime]

    class Config:
        orm_mode = True


class StatusUpdate(BaseModel):
    status: str


class LockUpdate(BaseModel):
    is_locked: bool


class AgentRegister(BaseModel):
    name: str
    scopes: List[str] = []


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_token: Optional[str]
