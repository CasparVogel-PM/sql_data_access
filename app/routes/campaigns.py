from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.campaign import (
    CampaignCreate, CampaignRead, CampaignUpdate,
    ValueCreate, ValueRead, ValueUpdate, StatusUpdate, LockUpdate,
    TokenResponse, AgentRegister, TokenRequest, RefreshRequest,
    CalendarCampaignRead,
)
from ..services import campaign_service as svc
from .. import database_models as models
from ..auth import oauth

router = APIRouter(prefix="/api")
_bearer = HTTPBearer(auto_error=False)


def _require_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authorization header required")
    return oauth.verify_token(credentials.credentials)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

@router.post("/auth/register-agent")
def register_agent(payload: AgentRegister, db: Session = Depends(get_db)):
    client_id, client_secret = oauth.register_agent(db, payload.name, payload.scopes)
    return {"client_id": client_id, "client_secret": client_secret}


@router.post("/auth/token", response_model=TokenResponse)
def get_token(payload: TokenRequest, db: Session = Depends(get_db)):
    agent = oauth.authenticate_client(db, payload.client_id, payload.client_secret)
    access_token, expires = oauth.create_access_token(agent)
    refresh_token = oauth.create_refresh_token(agent)
    return TokenResponse(access_token=access_token, expires_in=expires, refresh_token=refresh_token)


@router.post("/auth/refresh")
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    claims = oauth.verify_token(payload.refresh_token)
    if claims.get("type") != "refresh":
        raise HTTPException(status_code=400, detail="Invalid refresh token")
    access_token, expires = oauth.create_access_token_for_client(db, claims["sub"])
    return {"access_token": access_token, "token_type": "bearer", "expires_in": expires}


# ---------------------------------------------------------------------------
# Campaigns
# ---------------------------------------------------------------------------

@router.post("/campaigns", response_model=CampaignRead, status_code=201)
def create_campaign(
    payload: CampaignCreate,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    return svc.create_campaign(db, payload)


@router.get("/campaigns", response_model=List[CampaignRead])
def list_campaigns(
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    return svc.list_campaigns(db)


@router.get("/campaigns/calendar", response_model=List[CalendarCampaignRead])
def get_calendar(
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    return svc.list_campaigns_calendar(db)


@router.get("/campaigns/{campaign_id}", response_model=CampaignRead)
def get_campaign(
    campaign_id: UUID,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.put("/campaigns/{campaign_id}", response_model=CampaignRead)
def update_campaign(
    campaign_id: UUID,
    payload: CampaignUpdate,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return svc.update_campaign(db, campaign, payload)


@router.delete("/campaigns/{campaign_id}")
def delete_campaign(
    campaign_id: UUID,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    svc.delete_campaign(db, campaign)
    return {"status": "deleted"}


# ---------------------------------------------------------------------------
# Campaign Values
# ---------------------------------------------------------------------------

@router.post("/campaigns/{campaign_id}/values", response_model=ValueRead, status_code=201)
def create_value(
    campaign_id: UUID,
    payload: ValueCreate,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return svc.create_value(db, campaign, payload, changed_by=agent.get("agent_id"))


@router.get("/campaigns/{campaign_id}/values", response_model=List[ValueRead])
def list_values(
    campaign_id: UUID,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    campaign = svc.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return svc.list_values(db, campaign)


def _get_value(db: Session, campaign_id: UUID, value_id: str) -> models.CampaignValue:
    val = (
        db.query(models.CampaignValue)
        .filter(
            models.CampaignValue.id == value_id,
            models.CampaignValue.campaign_id == campaign_id,
        )
        .one_or_none()
    )
    if not val:
        raise HTTPException(status_code=404, detail="Value not found")
    return val


@router.put("/campaigns/{campaign_id}/values/{value_id}", response_model=ValueRead)
def update_value(
    campaign_id: UUID,
    value_id: UUID,
    payload: ValueUpdate,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    val = _get_value(db, campaign_id, value_id)
    try:
        return svc.update_value(db, val, payload, changed_by=agent.get("agent_id"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/campaigns/{campaign_id}/values/{value_id}")
def delete_value(
    campaign_id: UUID,
    value_id: UUID,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    val = _get_value(db, campaign_id, value_id)
    svc.delete_value(db, val, changed_by=agent.get("agent_id"))
    return {"status": "deleted"}


# ---------------------------------------------------------------------------
# Status / Lock
# ---------------------------------------------------------------------------

@router.put("/campaigns/{campaign_id}/values/{value_id}/status", response_model=ValueRead)
def update_status(
    campaign_id: UUID,
    value_id: UUID,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    val = _get_value(db, campaign_id, value_id)
    try:
        return svc.update_status(db, val, payload.status, changed_by=agent.get("agent_id"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/campaigns/{campaign_id}/values/{value_id}/lock", response_model=ValueRead)
def toggle_lock(
    campaign_id: UUID,
    value_id: UUID,
    payload: LockUpdate,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    val = _get_value(db, campaign_id, value_id)
    return svc.toggle_lock(db, val, payload.is_locked, changed_by=agent.get("agent_id"))


# ---------------------------------------------------------------------------
# History / Audit
# ---------------------------------------------------------------------------

@router.get("/campaigns/{campaign_id}/history")
def campaign_history(
    campaign_id: UUID,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    return svc.get_history(db, campaign_id)


@router.get("/campaigns/{campaign_id}/values/{value_id}/history")
def value_history(
    campaign_id: UUID,
    value_id: UUID,
    db: Session = Depends(get_db),
    agent: dict = Depends(_require_auth),
):
    return svc.get_value_history(db, value_id)
