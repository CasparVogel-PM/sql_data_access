import enum
import uuid
from sqlalchemy import Column, String, Date, DateTime, Boolean, ForeignKey, Enum, Numeric, func, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB
from sqlalchemy.orm import relationship
from .database import Base


class ValueTypeEnum(str, enum.Enum):
    budget_1 = "budget_1"
    budget_2 = "budget_2"
    budget_3 = "budget_3"
    budget_4 = "budget_4"


class ValueStatusEnum(str, enum.Enum):
    draft = "draft"
    ready = "ready"
    in_approval = "in_approval"
    approved = "approved"


class Agent(Base):
    __tablename__ = "agents"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    client_id = Column(String(255), unique=True, nullable=False)
    client_secret_hash = Column(String(255), nullable=False)
    scopes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Campaign(Base):
    __tablename__ = "campaigns"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    values = relationship("CampaignValue", back_populates="campaign", cascade="all, delete-orphan")


class CampaignValue(Base):
    __tablename__ = "campaign_values"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(PGUUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    value_type = Column(Enum(ValueTypeEnum), nullable=False)
    value = Column(Numeric(18, 4), nullable=False)
    is_locked = Column(Boolean, default=False, nullable=False)
    status = Column(Enum(ValueStatusEnum), default=ValueStatusEnum.draft, nullable=False)
    changed_by_user_id = Column(String(255), nullable=True)
    changed_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    campaign = relationship("Campaign", back_populates="values")
    audits = relationship("AuditLog", back_populates="value", cascade="all, delete-orphan")


class AuditActionEnum(str, enum.Enum):
    created = "created"
    updated = "updated"
    deleted = "deleted"


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(PGUUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    value_id = Column(PGUUID(as_uuid=True), ForeignKey("campaign_values.id", ondelete="SET NULL"), nullable=True)
    action = Column(Enum(AuditActionEnum), nullable=False)
    old_value = Column(JSONB, nullable=True)
    new_value = Column(JSONB, nullable=True)
    changed_by = Column(String(255), nullable=True)
    changed_at = Column(DateTime(timezone=True), server_default=func.now())

    value = relationship("CampaignValue", back_populates="audits")
