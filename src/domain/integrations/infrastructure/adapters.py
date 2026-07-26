from typing import Dict, Any, Optional
from src.domain.integrations.domain.interfaces import (
    IPaymentProvider, IIdentityProvider, INotificationGateway, IEmailService, IMeetService
)
from src.domain.integrations.application.services import CircuitBreaker

class RazorpayAdapter(IPaymentProvider):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.key_id = config.get("key_id")
        self.key_secret = config.get("key_secret")
        self.breaker = breaker

    def process_payment(self, amount: float, currency: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Simulate Razorpay payload creation
            res = {
                "id": "pay_razorpay_998a1",
                "amount": amount,
                "currency": currency,
                "status": "authorized",
                "provider": "razorpay"
            }
            self.breaker.record_success()
            return res
        except Exception as e:
            self.breaker.record_failure()
            raise e

    def process_refund(self, payment_id: str, amount: float) -> Dict[str, Any]:
        try:
            res = {
                "id": "rfnd_razorpay_12a",
                "payment_id": payment_id,
                "amount": amount,
                "status": "processed"
            }
            self.breaker.record_success()
            return res
        except Exception as e:
            self.breaker.record_failure()
            raise e


class GoogleLoginAdapter(IIdentityProvider):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.client_id = config.get("client_id")
        self.breaker = breaker

    def authenticate_token(self, token: str) -> Dict[str, Any]:
        try:
            # Simulate Google SSO token decoding
            res = {
                "email": "user@gmail.com",
                "name": "Google User",
                "issuer": "accounts.google.com",
                "sub": "google-oauth2|12345"
            }
            self.breaker.record_success()
            return res
        except Exception as e:
            self.breaker.record_failure()
            raise e

    def sync_user_groups(self, user_id: str, groups: list) -> bool:
        self.breaker.record_success()
        return True


class FirebasePushAdapter(INotificationGateway):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.project_id = config.get("project_id")
        self.breaker = breaker

    def send_push_notification(self, recipient_id: str, title: str, body: str, payload: Optional[Dict[str, Any]] = None) -> bool:
        try:
            # Simulate Firebase Cloud Messaging dispatch
            self.breaker.record_success()
            return True
        except Exception as e:
            self.breaker.record_failure()
            raise e


class SendGridEmailAdapter(IEmailService):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.api_key = config.get("api_key")
        self.breaker = breaker

    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        try:
            # Simulate SendGrid API mail request
            self.breaker.record_success()
            return True
        except Exception as e:
            self.breaker.record_failure()
            raise e


class GoogleMeetAdapter(IMeetService):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.client_secret = config.get("client_secret")
        self.breaker = breaker

    def create_meeting_room(self, topic: str, start_time: str, duration_minutes: int) -> Dict[str, Any]:
        try:
            # Simulate Google Calendar/Meet video link generation
            res = {
                "meeting_id": "meet-abc-xyz-123",
                "join_url": "https://meet.google.com/abc-xyz-123",
                "topic": topic
            }
            self.breaker.record_success()
            return res
        except Exception as e:
            self.breaker.record_failure()
            raise e
