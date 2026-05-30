import pytest
import uuid
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from datetime import date, datetime
from app.main import app
from app.database import get_db
from app.auth import oauth
from app.services import campaign_service as svc

CAMPAIGN_ID = str(uuid.uuid4())
VALUE_ID = str(uuid.uuid4())

FAKE_CLAIMS = {
    "sub": "test-client",
    "agent_id": "agent-123",
    "scopes": [],
    "type": "access",
}


def _make_campaign():
    c = MagicMock()
    c.id = uuid.UUID(CAMPAIGN_ID)
    c.name = "Test Campaign"
    c.start_date = date(2024, 1, 1)
    c.end_date = date(2024, 12, 31)
    c.created_at = datetime(2024, 1, 1)
    c.updated_at = datetime(2024, 1, 1)
    return c


def _make_value(locked=False, status="draft"):
    v = MagicMock()
    v.id = uuid.UUID(VALUE_ID)
    v.campaign_id = uuid.UUID(CAMPAIGN_ID)
    v.value_type = "budget_1"
    v.value = 1000.0
    v.is_locked = locked
    v.status = status
    v.changed_by_user_id = None
    v.changed_at = datetime(2024, 1, 1)
    return v


@pytest.fixture
def client():
    db = MagicMock()
    app.dependency_overrides[get_db] = lambda: db
    with patch.object(oauth, "verify_token", return_value=FAKE_CLAIMS):
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c
    app.dependency_overrides.clear()


AUTH = {"Authorization": "Bearer fake-token"}


def test_create_campaign(client):
    with patch.object(svc, "create_campaign", return_value=_make_campaign()):
        resp = client.post(
            "/api/campaigns",
            json={"name": "Test Campaign", "start_date": "2024-01-01", "end_date": "2024-12-31"},
            headers=AUTH,
        )
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test Campaign"


def test_create_campaign_invalid_dates(client):
    resp = client.post(
        "/api/campaigns",
        json={"name": "Bad", "start_date": "2024-12-31", "end_date": "2024-01-01"},
        headers=AUTH,
    )
    assert resp.status_code == 422


def test_list_campaigns(client):
    with patch.object(svc, "list_campaigns", return_value=[_make_campaign()]):
        resp = client.get("/api/campaigns", headers=AUTH)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_get_campaign_not_found(client):
    with patch.object(svc, "get_campaign", return_value=None):
        resp = client.get(f"/api/campaigns/{CAMPAIGN_ID}", headers=AUTH)
    assert resp.status_code == 404


def test_unauthorized_without_token(client):
    resp = client.get("/api/campaigns")
    assert resp.status_code == 401


def test_create_value(client):
    with patch.object(svc, "get_campaign", return_value=_make_campaign()):
        with patch.object(svc, "create_value", return_value=_make_value()):
            resp = client.post(
                f"/api/campaigns/{CAMPAIGN_ID}/values",
                json={"value_type": "budget_1", "value": 1000.0},
                headers=AUTH,
            )
    assert resp.status_code == 201


def test_update_locked_value_rejected(client):
    with patch("app.routes.campaigns._get_value", return_value=_make_value(locked=True)):
        with patch.object(svc, "update_value", side_effect=ValueError("Value is locked")):
            resp = client.put(
                f"/api/campaigns/{CAMPAIGN_ID}/values/{VALUE_ID}",
                json={"value": 500.0},
                headers=AUTH,
            )
    assert resp.status_code == 400
    assert "locked" in resp.json()["error"]


def test_delete_campaign(client):
    with patch.object(svc, "get_campaign", return_value=_make_campaign()):
        with patch.object(svc, "delete_campaign", return_value=None):
            resp = client.delete(f"/api/campaigns/{CAMPAIGN_ID}", headers=AUTH)
    assert resp.status_code == 200
    assert resp.json()["status"] == "deleted"
