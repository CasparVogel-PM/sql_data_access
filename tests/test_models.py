import pytest
from pydantic import ValidationError
from app.models.campaign import CampaignCreate, ValueCreate
from datetime import date


def test_campaign_date_validation():
    with pytest.raises(ValidationError):
        CampaignCreate(name="A", start_date=date(2023,1,10), end_date=date(2023,1,1))


def test_value_negative_validation():
    with pytest.raises(ValidationError):
        ValueCreate(value_type="budget_1", value=-10)
