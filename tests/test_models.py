import pytest
from pydantic import ValidationError
from app.models.campaign import CampaignCreate, CampaignUpdate, ValueCreate, ValueUpdate, TokenRequest
from datetime import date


def test_campaign_end_before_start_raises():
    with pytest.raises(ValidationError):
        CampaignCreate(name="A", start_date=date(2024, 1, 10), end_date=date(2024, 1, 1))


def test_campaign_same_date_raises():
    with pytest.raises(ValidationError):
        CampaignCreate(name="A", start_date=date(2024, 1, 1), end_date=date(2024, 1, 1))


def test_campaign_valid():
    c = CampaignCreate(name="Q3", start_date=date(2024, 7, 1), end_date=date(2024, 9, 30))
    assert c.name == "Q3"


def test_value_negative_raises():
    with pytest.raises(ValidationError):
        ValueCreate(value_type="budget_1", value=-10)


def test_value_zero_ok():
    v = ValueCreate(value_type="budget_1", value=0)
    assert v.value == 0


def test_value_update_partial():
    u = ValueUpdate(value=500.0)
    assert u.value == 500.0
    assert u.is_locked is None


def test_token_request_fields():
    t = TokenRequest(client_id="abc", client_secret="xyz")
    assert t.client_id == "abc"
