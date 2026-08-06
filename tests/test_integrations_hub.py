import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from src.domain.integrations.main import app
from src.domain.integrations.application.services import CircuitBreaker, CircuitBreakerOpenException

from src.shared.auth.dependencies import require_auth

client = TestClient(app)

@pytest.fixture(autouse=True)
def mock_integration_adapters():
    app.dependency_overrides[require_auth] = lambda: {"sub": "test_user_id", "tenant_id": "test_tenant"}

    with patch("src.domain.integrations.infrastructure.adapters.RazorpayAdapter.process_payment") as mock_pay, \
         patch("src.domain.integrations.infrastructure.adapters.GoogleLoginAdapter.authenticate_token") as mock_auth, \
         patch("src.domain.integrations.infrastructure.adapters.FirebasePushAdapter.send_push_notification") as mock_push, \
         patch("src.domain.integrations.infrastructure.adapters.SendGridEmailAdapter.send_email") as mock_email, \
         patch("src.domain.integrations.infrastructure.adapters.GoogleMeetAdapter.create_meeting_room") as mock_meet, \
         patch("src.domain.integrations.infrastructure.adapters.TwilioSmsAdapter.send_sms") as mock_sms, \
         patch("src.domain.integrations.infrastructure.adapters.TwilioWhatsAppAdapter.send_whatsapp") as mock_wa:
         
        mock_pay.return_value = {
            "id": "pay_123",
            "amount": 1500.0,
            "currency": "INR",
            "status": "authorized",
            "provider": "razorpay"
        }
        mock_auth.return_value = {
            "email": "user@gmail.com",
            "name": "Test User",
            "sub": "google-oauth2|123456",
            "issuer": "accounts.google.com",
            "picture": "http://image",
            "email_verified": True
        }
        mock_push.return_value = True
        mock_email.return_value = True
        mock_sms.return_value = True
        mock_wa.return_value = True
        mock_meet.return_value = {
            "meeting_id": "meet-abc-xyz-123",
            "join_url": "https://meet.google.com/abc-xyz-123",
            "topic": "Organic Chemistry Lab 2",
            "html_link": "http://calendar"
        }
        yield

def test_list_providers():
    res = client.get("/api/v1/integrations/providers")
    assert res.status_code == 200
    providers = res.json()
    assert len(providers) >= 5
    names = [p["name"] for p in providers]
    assert "razorpay" in names
    assert "google_meet" in names


def test_provider_health():
    res = client.get("/api/v1/integrations/providers/razorpay/health")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "razorpay"
    assert data["status"] == "healthy"
    assert data["circuit_breaker_state"] == "CLOSED"


def test_payment_execution():
    payload = {
        "provider_name": "razorpay",
        "amount": 1500.0,
        "currency": "INR",
        "metadata": {"student_id": "std_1"}
    }
    res = client.post("/api/v1/integrations/pay", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["provider"] == "razorpay"
    assert data["amount"] == 1500.0
    assert data["status"] == "authorized"


def test_google_login_auth():
    payload = {
        "provider_name": "google_login",
        "token": "google_oauth_token_123"
    }
    res = client.post("/api/v1/integrations/auth", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["email"] == "user@gmail.com"
    assert "google-oauth2" in data["sub"]


def test_firebase_push():
    payload = {
        "provider_name": "firebase_push",
        "recipient_id": "usr_kofi",
        "title": "PTM Update",
        "body": "Meeting starts in 10 minutes."
    }
    res = client.post("/api/v1/integrations/broadcast", json=payload)
    assert res.status_code == 200
    assert res.json()["success"] is True


def test_sendgrid_email():
    payload = {
        "provider_name": "sendgrid_email",
        "recipient": "parent@school.com",
        "subject": "Fee Payment Approved",
        "body": "Your payment of $120.00 has been verified."
    }
    res = client.post("/api/v1/integrations/email", json=payload)
    assert res.status_code == 200
    assert res.json()["success"] is True


def test_google_meet_creation():
    payload = {
        "provider_name": "google_meet",
        "topic": "Organic Chemistry Lab 2",
        "start_time": "2026-07-28T10:30:00Z",
        "duration_minutes": 60
    }
    res = client.post("/api/v1/integrations/meeting", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "meet.google.com" in data["join_url"]
    assert data["meeting_id"] == "meet-abc-xyz-123"


def test_twilio_sms():
    payload = {
        "provider_name": "twilio_sms",
        "recipient": "+1234567890",
        "body": "Your child was marked absent."
    }
    res = client.post("/api/v1/integrations/sms", json=payload)
    assert res.status_code == 200
    assert res.json()["success"] is True


def test_twilio_whatsapp():
    payload = {
        "provider_name": "twilio_whatsapp",
        "recipient": "+1234567890",
        "body": "Fee payment reminder."
    }
    res = client.post("/api/v1/integrations/whatsapp", json=payload)
    assert res.status_code == 200
    assert res.json()["success"] is True


def test_circuit_breaker_behavior():
    cb = CircuitBreaker(failure_threshold=3, cooldown_seconds=1)
    assert cb.state == "CLOSED"
    
    cb.record_failure()
    cb.record_failure()
    assert cb.state == "CLOSED"
    
    cb.record_failure()
    assert cb.state == "OPEN"
    
    with pytest.raises(CircuitBreakerOpenException):
        cb.check_state()
