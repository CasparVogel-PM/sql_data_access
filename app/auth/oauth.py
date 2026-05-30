from fastapi import HTTPException
from sqlalchemy.orm import Session
from .. import database_models as models
from ..config import settings
import bcrypt
import jwt as pyjwt
from jwt.exceptions import InvalidTokenError
from cryptography.hazmat.primitives.serialization import load_pem_private_key, load_pem_public_key
from datetime import datetime, timedelta, timezone
import secrets
from typing import Tuple


def _hash_secret(raw: str) -> str:
    return bcrypt.hashpw(raw.encode(), bcrypt.gensalt()).decode()


def _verify_secret(raw: str, hashed: str) -> bool:
    return bcrypt.checkpw(raw.encode(), hashed.encode())


def _read_private_key():
    path = settings.RSA_PRIVATE_KEY_PATH
    if not path.exists():
        raise HTTPException(status_code=500, detail=f"RSA private key not found at {path}")
    return load_pem_private_key(path.read_bytes(), password=None)


def _read_public_key():
    path = settings.RSA_PUBLIC_KEY_PATH
    if not path.exists():
        raise HTTPException(status_code=500, detail=f"RSA public key not found at {path}")
    return load_pem_public_key(path.read_bytes())


def register_agent(db: Session, name: str, scopes: list) -> Tuple[str, str]:
    client_id = secrets.token_urlsafe(16)
    client_secret = secrets.token_urlsafe(32)
    agent = models.Agent(
        name=name,
        client_id=client_id,
        client_secret_hash=_hash_secret(client_secret),
        scopes=",".join(scopes),
    )
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return client_id, client_secret


def authenticate_client(db: Session, client_id: str, client_secret: str) -> models.Agent:
    agent = db.query(models.Agent).filter(models.Agent.client_id == client_id).one_or_none()
    if not agent or not _verify_secret(client_secret, agent.client_secret_hash):
        raise HTTPException(status_code=401, detail="Invalid client credentials")
    return agent


def create_access_token(agent: models.Agent) -> Tuple[str, int]:
    private_key = _read_private_key()
    now = datetime.now(timezone.utc)
    exp = now + timedelta(seconds=settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    payload = {
        "sub": agent.client_id,
        "agent_id": str(agent.id),
        "scopes": agent.scopes.split(",") if agent.scopes else [],
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "type": "access",
    }
    token = pyjwt.encode(payload, private_key, algorithm="RS256")
    return token, settings.ACCESS_TOKEN_EXPIRE_SECONDS


def create_refresh_token(agent: models.Agent) -> str:
    private_key = _read_private_key()
    now = datetime.now(timezone.utc)
    exp = now + timedelta(seconds=settings.REFRESH_TOKEN_EXPIRE_SECONDS)
    payload = {
        "sub": agent.client_id,
        "agent_id": str(agent.id),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "type": "refresh",
    }
    return pyjwt.encode(payload, private_key, algorithm="RS256")


def verify_token(token: str) -> dict:
    public_key = _read_public_key()
    try:
        return pyjwt.decode(token, public_key, algorithms=["RS256"])
    except InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}")


def create_access_token_for_client(db: Session, client_id: str) -> Tuple[str, int]:
    agent = db.query(models.Agent).filter(models.Agent.client_id == client_id).one_or_none()
    if not agent:
        raise HTTPException(status_code=401, detail="Agent not found")
    return create_access_token(agent)
