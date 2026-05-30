from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional
from .. import database_models as models
from ..models.campaign import CampaignCreate, CampaignUpdate, ValueCreate, ValueUpdate
from datetime import datetime, timezone


VALID_TRANSITIONS = {
    "draft": ["ready"],
    "ready": ["in_approval"],
    "in_approval": ["approved"],
    "approved": [],
}


def _now():
    return datetime.now(timezone.utc)


def create_campaign(db: Session, data: CampaignCreate) -> models.Campaign:
    campaign = models.Campaign(name=data.name, start_date=data.start_date, end_date=data.end_date)
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def list_campaigns(db: Session) -> List[models.Campaign]:
    return db.query(models.Campaign).all()


def list_campaigns_calendar(db: Session) -> List[models.Campaign]:
    from sqlalchemy.orm import joinedload
    return (
        db.query(models.Campaign)
        .options(joinedload(models.Campaign.values))
        .all()
    )


def get_campaign(db: Session, campaign_id) -> Optional[models.Campaign]:
    return db.query(models.Campaign).filter(models.Campaign.id == campaign_id).one_or_none()


def update_campaign(db: Session, campaign: models.Campaign, patch: CampaignUpdate) -> models.Campaign:
    if patch.name is not None:
        campaign.name = patch.name
    if patch.start_date is not None:
        campaign.start_date = patch.start_date
    if patch.end_date is not None:
        campaign.end_date = patch.end_date
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def delete_campaign(db: Session, campaign: models.Campaign) -> None:
    db.delete(campaign)
    db.commit()


def create_value(
    db: Session,
    campaign: models.Campaign,
    data: ValueCreate,
    changed_by: Optional[str] = None,
) -> models.CampaignValue:
    val = models.CampaignValue(
        campaign_id=campaign.id,
        value_type=data.value_type,
        value=data.value,
        changed_by_user_id=changed_by,
    )
    db.add(val)
    db.flush()
    record_audit(db, campaign.id, val.id, "created", None, _serialize_value(val), changed_by)
    db.commit()
    db.refresh(val)
    return val


def list_values(db: Session, campaign: models.Campaign) -> List[models.CampaignValue]:
    return db.query(models.CampaignValue).filter(models.CampaignValue.campaign_id == campaign.id).all()


def update_value(
    db: Session,
    value: models.CampaignValue,
    patch: ValueUpdate,
    changed_by: Optional[str] = None,
) -> models.CampaignValue:
    if value.is_locked:
        raise ValueError("Value is locked and cannot be edited")
    old = _serialize_value(value)
    if patch.value is not None:
        value.value = patch.value
    if patch.is_locked is not None:
        value.is_locked = patch.is_locked
    value.changed_by_user_id = changed_by
    value.changed_at = _now()
    db.add(value)
    db.flush()
    record_audit(db, value.campaign_id, value.id, "updated", old, _serialize_value(value), changed_by)
    db.commit()
    db.refresh(value)
    return value


def delete_value(
    db: Session,
    value: models.CampaignValue,
    changed_by: Optional[str] = None,
) -> None:
    old = _serialize_value(value)
    cid = value.campaign_id
    vid = value.id
    record_audit(db, cid, vid, "deleted", old, None, changed_by)
    db.delete(value)
    db.commit()


def update_status(
    db: Session,
    value: models.CampaignValue,
    new_status: str,
    changed_by: Optional[str] = None,
) -> models.CampaignValue:
    cur = value.status.value if hasattr(value.status, "value") else value.status
    if new_status not in VALID_TRANSITIONS.get(cur, []):
        raise ValueError(f"Invalid status transition: {cur} -> {new_status}")
    old = _serialize_value(value)
    value.status = new_status
    value.changed_by_user_id = changed_by
    value.changed_at = _now()
    db.add(value)
    db.flush()
    record_audit(db, value.campaign_id, value.id, "updated", old, _serialize_value(value), changed_by)
    db.commit()
    db.refresh(value)
    return value


def toggle_lock(
    db: Session,
    value: models.CampaignValue,
    is_locked: bool,
    changed_by: Optional[str] = None,
) -> models.CampaignValue:
    old = _serialize_value(value)
    value.is_locked = is_locked
    value.changed_by_user_id = changed_by
    value.changed_at = _now()
    db.add(value)
    db.flush()
    record_audit(db, value.campaign_id, value.id, "updated", old, _serialize_value(value), changed_by)
    db.commit()
    db.refresh(value)
    return value


def get_history(db: Session, campaign_id):
    logs = (
        db.query(models.AuditLog)
        .filter(models.AuditLog.campaign_id == campaign_id)
        .order_by(models.AuditLog.changed_at.desc())
        .all()
    )
    agent_ids = {l.changed_by for l in logs if l.changed_by}
    name_map: dict = {}
    if agent_ids:
        all_agents = db.query(models.Agent).all()
        name_map = {str(a.id): a.name for a in all_agents if str(a.id) in agent_ids}
    return [
        {
            "id": str(l.id),
            "campaign_id": str(l.campaign_id),
            "value_id": str(l.value_id) if l.value_id else None,
            "action": l.action.value if hasattr(l.action, "value") else l.action,
            "old_value": l.old_value,
            "new_value": l.new_value,
            "changed_by": l.changed_by,
            "changed_by_name": name_map.get(l.changed_by) if l.changed_by else None,
            "changed_at": l.changed_at.isoformat() if l.changed_at else None,
        }
        for l in logs
    ]


def get_value_history(db: Session, value_id):
    return (
        db.query(models.AuditLog)
        .filter(models.AuditLog.value_id == value_id)
        .order_by(models.AuditLog.changed_at.desc())
        .all()
    )


def record_audit(db, campaign_id, value_id, action, old_value, new_value, changed_by=None):
    log = models.AuditLog(
        campaign_id=campaign_id,
        value_id=value_id,
        action=action,
        old_value=old_value,
        new_value=new_value,
        changed_by=changed_by,
    )
    db.add(log)
    db.flush()


def _serialize_value(value: models.CampaignValue) -> dict:
    return {
        "id": str(value.id),
        "campaign_id": str(value.campaign_id),
        "value_type": value.value_type.value if hasattr(value.value_type, "value") else value.value_type,
        "value": float(value.value),
        "is_locked": bool(value.is_locked),
        "status": value.status.value if hasattr(value.status, "value") else value.status,
        "changed_by_user_id": value.changed_by_user_id,
        "changed_at": value.changed_at.isoformat() if value.changed_at else None,
    }
