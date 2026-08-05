import os
import time
import hmac
import hashlib
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from src.domain.integrations.domain.interfaces import (
    IPaymentProvider, IIdentityProvider, INotificationGateway, IEmailService, IMeetService,
    ISmsService, IWhatsAppService
)
from src.domain.integrations.application.services import CircuitBreaker

logger = logging.getLogger(__name__)

class RazorpayAdapter(IPaymentProvider):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        # Read from config first, then environment variables for production readiness
        self.key_id = config.get("key_id") or os.environ.get("RAZORPAY_KEY_ID")
        self.key_secret = config.get("key_secret") or os.environ.get("RAZORPAY_KEY_SECRET")
        self.breaker = breaker

    def _get_client(self):
        if not self.key_id or not self.key_secret:
            raise ValueError("RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET are required for production payments.")
        import razorpay
        return razorpay.Client(auth=(self.key_id, self.key_secret))

    def create_order(self, amount: float, currency: str = "INR", receipt: Optional[str] = None, notes: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Create a payment order in Razorpay."""
        try:
            self.breaker.check_state()
            client = self._get_client()
            data = {
                "amount": int(amount * 100), # Razorpay expects amount in paise
                "currency": currency,
                "receipt": receipt or f"rcpt_{int(datetime.utcnow().timestamp())}",
                "notes": notes or {}
            }
            order = client.order.create(data=data)
            self.breaker.record_success()
            return order
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Razorpay create_order failed: {e}")
            raise e

    def process_payment(self, amount: float, currency: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Capture an authorized payment."""
        try:
            self.breaker.check_state()
            client = self._get_client()
            payment_id = metadata.get("payment_id")
            if not payment_id:
                # If no payment_id to capture, create an order first
                order = self.create_order(amount, currency, metadata.get("receipt"), metadata.get("notes"))
                return {
                    "id": order["id"],
                    "amount": amount,
                    "currency": currency,
                    "status": "created",
                    "provider": "razorpay"
                }
            
            # Capture the payment
            res = client.payment.capture(payment_id, int(amount * 100), {"currency": currency})
            self.breaker.record_success()
            return {
                "id": res["id"],
                "amount": float(res["amount"]) / 100,
                "currency": res["currency"],
                "status": res["status"],
                "provider": "razorpay"
            }
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Razorpay capture payment failed: {e}")
            raise e

    def process_refund(self, payment_id: str, amount: float) -> Dict[str, Any]:
        """Refund a payment."""
        try:
            self.breaker.check_state()
            client = self._get_client()
            res = client.refund.create({
                "payment_id": payment_id,
                "amount": int(amount * 100)
            })
            self.breaker.record_success()
            return {
                "id": res["id"],
                "payment_id": res["payment_id"],
                "amount": float(res["amount"]) / 100,
                "status": res["status"]
            }
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Razorpay refund failed: {e}")
            raise e

    def verify_webhook_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Verify signature for webhook verification."""
        if not signature or not secret:
            return False
        try:
            expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, signature)
        except Exception as e:
            logger.error(f"Razorpay webhook signature verification error: {e}")
            return False


class GoogleLoginAdapter(IIdentityProvider):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.client_id = config.get("client_id") or os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
        self.breaker = breaker

    def authenticate_token(self, token: str) -> Dict[str, Any]:
        """Authenticate and verify a Google ID Token."""
        try:
            self.breaker.check_state()
            if not self.client_id:
                raise ValueError("GOOGLE_OAUTH_CLIENT_ID is required for Google SSO verification.")
            
            from google.oauth2 import id_token
            from google.auth.transport import requests
            
            request = requests.Request()
            id_info = id_token.verify_oauth2_token(token, request, self.client_id)
            
            self.breaker.record_success()
            return {
                "email": id_info.get("email"),
                "name": id_info.get("name"),
                "issuer": id_info.get("iss"),
                "sub": id_info.get("sub"),
                "picture": id_info.get("picture"),
                "email_verified": id_info.get("email_verified", False)
            }
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Google SSO validation failed: {e}")
            raise e

    def sync_user_groups(self, user_id: str, groups: list) -> bool:
        self.breaker.record_success()
        return True


class FirebasePushAdapter(INotificationGateway):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.project_id = config.get("project_id") or os.environ.get("FIREBASE_PROJECT_ID")
        self.breaker = breaker
        self._initialized = False

    def _initialize_app(self):
        if self._initialized:
            return
        import firebase_admin
        from firebase_admin import credentials
        
        # Check if already initialized by another handler
        try:
            firebase_admin.get_app()
            self._initialized = True
            return
        except ValueError:
            pass

        cred_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
        if cred_json:
            try:
                cred_dict = json.loads(cred_json)
                cred = credentials.Certificate(cred_dict)
                firebase_admin.initialize_app(cred)
            except Exception as e:
                logger.error(f"Failed to initialize Firebase with service account JSON: {e}")
                firebase_admin.initialize_app()
        else:
            firebase_admin.initialize_app()
        self._initialized = True

    def send_push_notification(self, recipient_id: str, title: str, body: str, payload: Optional[Dict[str, Any]] = None) -> bool:
        """Send push notification to a specific recipient token or topic."""
        try:
            self.breaker.check_state()
            self._initialize_app()
            from firebase_admin import messaging
            
            # If recipient_id is a FCM token, send directly. Otherwise fallback to topic
            # We construct standard payload dictionary mapping keys
            payload_data = {k: str(v) for k, v in (payload or {}).items()}
            
            if recipient_id.startswith("token:"):
                token = recipient_id.replace("token:", "")
                message = messaging.Message(
                    notification=messaging.Notification(title=title, body=body),
                    data=payload_data,
                    token=token
                )
            else:
                # Treat recipient_id as topic name
                topic = recipient_id.replace("topic:", "")
                message = messaging.Message(
                    notification=messaging.Notification(title=title, body=body),
                    data=payload_data,
                    topic=topic
                )

            messaging.send(message)
            self.breaker.record_success()
            return True
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Firebase FCM send push failed: {e}")
            raise e

    def subscribe_to_topic(self, tokens: List[str], topic: str) -> bool:
        """Subscribe list of tokens to a topic."""
        try:
            self.breaker.check_state()
            self._initialize_app()
            from firebase_admin import messaging
            messaging.subscribe_to_topic(tokens, topic)
            self.breaker.record_success()
            return True
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"FCM topic subscription failed: {e}")
            return False


class SendGridEmailAdapter(IEmailService):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.api_key = config.get("api_key") or os.environ.get("SENDGRID_API_KEY")
        self.smtp_host = os.environ.get("SMTP_HOST", "smtp.sendgrid.net")
        self.smtp_port = int(os.environ.get("SMTP_PORT", "587"))
        self.smtp_user = os.environ.get("SMTP_USERNAME")
        self.smtp_pass = os.environ.get("SMTP_PASSWORD")
        self.sender_email = os.environ.get("SMTP_SENDER_EMAIL", "no-reply@myschoolos.com")
        self.breaker = breaker

    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        """Send email via SendGrid API if configured, otherwise standard SMTP."""
        try:
            self.breaker.check_state()
            if self.api_key and self.api_key != "sg_api_key_placeholder":
                # Send via SendGrid REST API
                import requests
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                data = {
                    "personalizations": [{"to": [{"email": recipient}]}],
                    "from": {"email": self.sender_email},
                    "subject": subject,
                    "content": [{"type": "text/html", "value": body}]
                }
                res = requests.post("https://api.sendgrid.com/v3/mail/send", headers=headers, json=data)
                if res.status_code not in (200, 201, 202):
                    raise ValueError(f"SendGrid API responded with status {res.status_code}: {res.text}")
            else:
                # Send via standard SMTPS / SMTP STARTTLS
                import smtplib
                from email.mime.multipart import MIMEMultipart
                from email.mime.text import MIMEText
                
                msg = MIMEMultipart("alternative")
                msg["Subject"] = subject
                msg["From"] = self.sender_email
                msg["To"] = recipient
                msg.attach(MIMEText(body, "html"))
                
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    if self.smtp_port == 587:
                        server.starttls()
                    if self.smtp_user and self.smtp_pass:
                        server.login(self.smtp_user, self.smtp_pass)
                    server.sendmail(self.sender_email, recipient, msg.as_string())
            
            self.breaker.record_success()
            return True
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Email dispatch failed to {recipient}: {e}")
            raise e


class GoogleMeetAdapter(IMeetService):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.client_secret = config.get("client_secret") or os.environ.get("GOOGLE_MEET_CLIENT_SECRET")
        self.breaker = breaker

    def create_meeting_room(self, topic: str, start_time: str, duration_minutes: int) -> Dict[str, Any]:
        """Create meeting room via Google Calendar API with Google Meet details."""
        try:
            self.breaker.check_state()
            
            # Google Calendar API integration
            from googleapiclient.discovery import build
            from google.oauth2.credentials import Credentials
            
            refresh_token = os.environ.get("GOOGLE_OAUTH_REFRESH_TOKEN")
            client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
            client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET")
            
            if not refresh_token or not client_id or not client_secret:
                raise ValueError("GOOGLE_OAUTH_REFRESH_TOKEN, GOOGLE_OAUTH_CLIENT_ID, and GOOGLE_OAUTH_CLIENT_SECRET are required for Calendar integrations.")
                
            creds = Credentials(
                token=None,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=client_id,
                client_secret=client_secret
            )
            
            service = build("calendar", "v3", credentials=creds)
            
            # Calculate end time
            start_dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
            from datetime import timedelta
            end_dt = start_dt + timedelta(minutes=duration_minutes)
            
            event_body = {
                "summary": topic,
                "description": f"Generated Video Call for {topic}",
                "start": {
                    "dateTime": start_dt.isoformat(),
                    "timeZone": "UTC"
                },
                "end": {
                    "dateTime": end_dt.isoformat(),
                    "timeZone": "UTC"
                },
                "conferenceData": {
                    "createRequest": {
                        "requestId": f"meet_{int(time.time())}",
                        "conferenceSolutionKey": {"type": "hangoutsMeet"}
                    }
                }
            }
            
            event = service.events().insert(
                calendarId="primary",
                body=event_body,
                conferenceDataVersion=1
            ).execute()
            
            # Parse meeting links
            join_url = ""
            conf_data = event.get("conferenceData", {})
            for entry in conf_data.get("entryPoints", []):
                if entry.get("entryPointType") == "video":
                    join_url = entry.get("uri", "")
                    break
            
            self.breaker.record_success()
            return {
                "meeting_id": event.get("id"),
                "join_url": join_url or f"https://meet.google.com/mock-{event.get('id')}",
                "topic": topic,
                "html_link": event.get("htmlLink")
            }
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Google Calendar Meet creation failed: {e}")
            raise e


class TwilioSmsAdapter(ISmsService):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.account_sid = config.get("account_sid") or os.environ.get("TWILIO_ACCOUNT_SID")
        self.auth_token = config.get("auth_token") or os.environ.get("TWILIO_AUTH_TOKEN")
        self.from_number = config.get("from_number") or os.environ.get("TWILIO_FROM_NUMBER")
        self.breaker = breaker

    def _get_client(self):
        if not self.account_sid or not self.auth_token:
            raise ValueError("TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN are required for SMS.")
        from twilio.rest import Client
        return Client(self.account_sid, self.auth_token)

    def send_sms(self, recipient: str, body: str) -> bool:
        try:
            self.breaker.check_state()
            client = self._get_client()
            if not self.from_number:
                raise ValueError("TWILIO_FROM_NUMBER is required for sending SMS.")
            client.messages.create(
                body=body,
                from_=self.from_number,
                to=recipient
            )
            self.breaker.record_success()
            return True
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Twilio SMS send failed to {recipient}: {e}")
            raise e


class TwilioWhatsAppAdapter(IWhatsAppService):
    def __init__(self, config: Dict[str, Any], breaker: CircuitBreaker):
        self.account_sid = config.get("account_sid") or os.environ.get("TWILIO_ACCOUNT_SID")
        self.auth_token = config.get("auth_token") or os.environ.get("TWILIO_AUTH_TOKEN")
        self.from_number = config.get("from_number") or os.environ.get("TWILIO_WHATSAPP_FROM_NUMBER") or os.environ.get("TWILIO_FROM_NUMBER")
        self.breaker = breaker

    def _get_client(self):
        if not self.account_sid or not self.auth_token:
            raise ValueError("TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN are required for WhatsApp.")
        from twilio.rest import Client
        return Client(self.account_sid, self.auth_token)

    def send_whatsapp(self, recipient: str, body: str, template_name: Optional[str] = None, variables: Optional[Dict[str, Any]] = None) -> bool:
        try:
            self.breaker.check_state()
            client = self._get_client()
            if not self.from_number:
                raise ValueError("TWILIO_WHATSAPP_FROM_NUMBER is required for sending WhatsApp messages.")
            
            from_wa = self.from_number
            if not from_wa.startswith("whatsapp:"):
                from_wa = f"whatsapp:{from_wa}"
                
            to_wa = recipient
            if not to_wa.startswith("whatsapp:"):
                to_wa = f"whatsapp:{to_wa}"

            client.messages.create(
                body=body,
                from_=from_wa,
                to=to_wa
            )
            self.breaker.record_success()
            return True
        except Exception as e:
            self.breaker.record_failure()
            logger.error(f"Twilio WhatsApp send failed to {recipient}: {e}")
            raise e
