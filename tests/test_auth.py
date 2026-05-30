import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db
from app.auth import oauth


@pytest.fixture
def client():
    db = MagicMock()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


def test_register_agent(client):
    with patch.object(oauth, "register_agent", return_value=("cid123", "csecret456")):
        resp = client.post(
            "/api/auth/register-agent",
            json={"name": "test-agent", "scopes": ["read", "write"]},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["client_id"] == "cid123"
    assert data["client_secret"] == "csecret456"


def test_get_token(client):
    fake_agent = MagicMock()
    with patch.object(oauth, "authenticate_client", return_value=fake_agent):
        with patch.object(oauth, "create_access_token", return_value=("access.tok.en", 3600)):
            with patch.object(oauth, "create_refresh_token", return_value="refresh.tok.en"):
                resp = client.post(
                    "/api/auth/token",
                    json={"client_id": "cid123", "client_secret": "csecret456"},
                )
    assert resp.status_code == 200
    data = resp.json()
    assert data["access_token"] == "access.tok.en"
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 3600


def test_refresh_token(client):
    claims = {"sub": "cid123", "agent_id": "aid", "type": "refresh"}
    with patch.object(oauth, "verify_token", return_value=claims):
        with patch.object(oauth, "create_access_token_for_client", return_value=("new.access.token", 3600)):
            resp = client.post(
                "/api/auth/refresh",
                json={"refresh_token": "old.refresh.token"},
            )
    assert resp.status_code == 200
    assert resp.json()["access_token"] == "new.access.token"


def test_refresh_with_access_token_rejected(client):
    claims = {"sub": "cid123", "type": "access"}
    with patch.object(oauth, "verify_token", return_value=claims):
        resp = client.post(
            "/api/auth/refresh",
            json={"refresh_token": "some.access.token"},
        )
    assert resp.status_code == 400
