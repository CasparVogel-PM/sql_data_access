from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.campaign import CampaignCreate, CampaignRead, CampaignUpdate, ValueCreate, ValueRead, ValueUpdate, StatusUpdate, LockUpdate, TokenResponse, AgentRegister
from ..services import campaign_service as svc
from .. import database_models as models
from ..auth import oauth
from ..config import settings

router = APIRouter(prefix="/api")


def _get_agent_from_token(token: str = Depends(lambda: None)):
    # Real dependency resolved in main via request state
    raise HTTPException(status_code=401, detail="Not implemented")


@router.post("/auth/register-agent")
def register_agent(payload: AgentRegister, db: Session = Depends(get_db)):
    client_id, client_secret = oauth.register_agent(db, payload.name, payload.scopes)
    return {"client_id": client_id, "client_secret": client_secret}


@router.post("/auth/token")
def token(form_data: dict, db: Session = Depends(get_db)):
    # Expecting JSON with client_id and client_secret for client credentials
    client_id = form_data.get("client_id")
    client_secret = form_data.get("client_secret")
    if not client_id or not client_secret:
        raise HTTPException(status_code=400, detail="client_id and client_secret required")
    agent = oauth.authenticate_client(db, client_id, client_secret)
    access_token, expires = oauth.create_access_token(agent)
    refresh_token = oauth.create_refresh_token(agent)
    return TokenResponse(access_token=access_token, expires_in=expires, refresh_token=refresh_token)


@router.post("/auth/refresh")
def refresh(payload: dict):
    token = payload.get("refresh_token")
    if not token:
        raise HTTPException(status_code=400, detail="refresh_token required")
    payload = oauth.verify_token(token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=400, detail="invalid refresh token")
    client_id = payload.get("sub")
    # create a new access token for the client
    from ..database import SessionLocal
    db = SessionLocal()
    try:
        access_token, expires = oauth.create_access_token_for_client(db, client_id)
    finally:
        db.close()
    return {"access_token": access_token, "expires_in": expires}


@router.post("/campaigns", response_model=CampaignRead)
def create_campaign(payload: CampaignCreate, db: Session = Depends(get_db)):
    created = svc.create_campaign(db, payload)
    return created


@router.get("/campaigns", response_model=List[CampaignRead])
def list_campaigns(db: Session = Depends(get_db)):
    return svc.list_campaigns(db)


@router.get("/campaigns/{campaign_id}", response_model=CampaignRead)
def get_campaign(campaign_id: str, db: Session = Depends(get_db)):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.put("/campaigns/{campaign_id}", response_model=CampaignRead)
def update_campaign(campaign_id: str, payload: CampaignUpdate, db: Session = Depends(get_db)):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return svc.update_campaign(db, campaign, payload)


@router.delete("/campaigns/{campaign_id}")
def delete_campaign(campaign_id: str, db: Session = Depends(get_db)):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    svc.delete_campaign(db, campaign)
    return {"status": "deleted"}


@router.post("/campaigns/{campaign_id}/values", response_model=ValueRead)
def create_value(campaign_id: str, payload: ValueCreate, db: Session = Depends(get_db)):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    val = svc.create_value(db, campaign, payload)
    return val


@router.get("/campaigns/{campaign_id}/values", response_model=List[ValueRead])
def list_values(campaign_id: str, db: Session = Depends(get_db)):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return svc.list_values(db, campaign)


@router.put("/campaigns/{campaign_id}/values/{value_id}", response_model=ValueRead)
def update_value(campaign_id: str, value_id: str, payload: ValueUpdate, db: Session = Depends(get_db)):
    val = db.query(models.CampaignValue).filter(models.CampaignValue.id == value_id, models.CampaignValue.campaign_id == campaign_id).one_or_none()
    if not val:
        raise HTTPException(status_code=404, detail="Value not found")
    try:
        updated = svc.update_value(db, val, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return updated


@router.delete("/campaigns/{campaign_id}/values/{value_id}")
def delete_value(campaign_id: str, value_id: str, db: Session = Depends(get_db)):
    val = db.query(models.CampaignValue).filter(models.CampaignValue.id == value_id, models.CampaignValue.campaign_id == campaign_id).one_or_none()
    if not val:
        raise HTTPException(status_code=404, detail="Value not found")
    svc.delete_value(db, val)
    return {"status": "deleted"}


@router.put("/campaigns/{campaign_id}/values/{value_id}/status")
def update_status(campaign_id: str, value_id: str, payload: StatusUpdate, db: Session = Depends(get_db)):
    val = db.query(models.CampaignValue).filter(models.CampaignValue.id == value_id, models.CampaignValue.campaign_id == campaign_id).one_or_none()
    if not val:
        raise HTTPException(status_code=404, detail="Value not found")
    try:
        updated = svc.update_status(db, val, payload.status)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return updated


@router.put("/campaigns/{campaign_id}/values/{value_id}/lock")
def toggle_lock(campaign_id: str, value_id: str, payload: LockUpdate, db: Session = Depends(get_db)):
    val = db.query(models.CampaignValue).filter(models.CampaignValue.id == value_id, models.CampaignValue.campaign_id == campaign_id).one_or_none()
    if not val:
        raise HTTPException(status_code=404, detail="Value not found")
    updated = svc.toggle_lock(db, val, payload.is_locked)
    return updated


@router.get("/campaigns/{campaign_id}/history")
def campaign_history(campaign_id: str, db: Session = Depends(get_db)):
    return svc.get_history(db, campaign_id)


@router.get("/campaigns/{campaign_id}/values/{value_id}/history")
def value_history(campaign_id: str, value_id: str, db: Session = Depends(get_db)):
    return svc.get_value_history(db, value_id)
