from fastapi import HTTPException, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from .. import database_models as models
from ..config import settings
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta
import secrets
import json
from typing import Tuple

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _hash_secret(raw: str) -> str:
    return pwd_context.hash(raw)


def _verify_secret(raw: str, hashed: str) -> bool:
    return pwd_context.verify(raw, hashed)


def register_agent(db: Session, name: str, scopes: list) -> Tuple[str, str]:
    client_id = secrets.token_urlsafe(16)
    client_secret = secrets.token_urlsafe(32)
    hashed = _hash_secret(client_secret)
    agent = models.Agent(name=name, client_id=client_id, client_secret_hash=hashed, scopes=",".join(scopes))
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return client_id, client_secret


def _read_private_key() -> str:
    if settings.RSA_PRIVATE_KEY_PATH:
        return open(settings.RSA_PRIVATE_KEY_PATH).read()
    raise HTTPException(status_code=500, detail="Private key not configured")


def _read_public_key() -> str:
    if settings.RSA_PUBLIC_KEY_PATH:
        return open(settings.RSA_PUBLIC_KEY_PATH).read()
    raise HTTPException(status_code=500, detail="Public key not configured")


def authenticate_client(db: Session, client_id: str, client_secret: str) -> models.Agent:
    agent = db.query(models.Agent).filter(models.Agent.client_id == client_id).one_or_none()
    if not agent or not _verify_secret(client_secret, agent.client_secret_hash):
        raise HTTPException(status_code=401, detail="Invalid client credentials")
    return agent


def create_access_token(agent: models.Agent) -> Tuple[str, int]:
    private = _read_private_key()
    now = datetime.utcnow()
    exp = now + timedelta(seconds=settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    payload = {
        "sub": agent.client_id,
        "agent_id": str(agent.id),
        "scopes": agent.scopes.split(",") if agent.scopes else [],
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "type": "access",
    }
    token = jwt.encode(payload, private, algorithm="RS256")
    return token, settings.ACCESS_TOKEN_EXPIRE_SECONDS


def create_refresh_token(agent: models.Agent) -> str:
    private = _read_private_key()
    now = datetime.utcnow()
    exp = now + timedelta(seconds=settings.REFRESH_TOKEN_EXPIRE_SECONDS)
    payload = {"sub": agent.client_id, "agent_id": str(agent.id), "iat": int(now.timestamp()), "exp": int(exp.timestamp()), "type": "refresh"}
    return jwt.encode(payload, private, algorithm="RS256")


def verify_token(token: str):
    public = _read_public_key()
    try:
        payload = jwt.decode(token, public, algorithms=["RS256"])
        return payload
    except Exception as exc:
        raise HTTPException(status_code=401, detail=str(exc))


def create_access_token_for_client(db: Session, client_id: str):
    agent = db.query(models.Agent).filter(models.Agent.client_id == client_id).one_or_none()
    if not agent:
        raise HTTPException(status_code=401, detail="Agent not found")
    token, expires = create_access_token(agent)
    return token, expires
