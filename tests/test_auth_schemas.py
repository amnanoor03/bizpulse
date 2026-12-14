import pytest
from pydantic import ValidationError

from app.schemas.auth import RegisterRequest


def test_valid_registration():
    data = RegisterRequest(business_name="Ahmed Store", email="a@b.com", password="Test1234")
    assert data.business_name == "Ahmed Store"


def test_short_password_rejected():
    with pytest.raises(ValidationError):
        RegisterRequest(business_name="Ahmed Store", email="a@b.com", password="Ab1")


def test_password_without_number_rejected():
    with pytest.raises(ValidationError):
        RegisterRequest(business_name="Ahmed Store", email="a@b.com", password="NoNumbersHere")


def test_invalid_email_rejected():
    with pytest.raises(ValidationError):
        RegisterRequest(business_name="Ahmed Store", email="not-an-email", password="Test1234")