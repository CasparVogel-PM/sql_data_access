import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch
from app.main import app
from app.database import get_db
from app.auth import oauth


FAKE_CLAIMS = {
    "sub": "test-client",
    "agent_id": "agent-123",
    "scopes": ["read", "write"],
    "type": "access",
}


@pytest.fixture
def db_session():
    return MagicMock()


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    with patch.object(oauth, "verify_token", return_value=FAKE_CLAIMS):
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c
    app.dependency_overrides.clear()
