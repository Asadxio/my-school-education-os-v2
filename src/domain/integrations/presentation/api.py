import os
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

from dotenv import load_dotenv
load_dotenv()

from src.domain.integrations.application.services import IntegrationHub, CircuitBreakerOpenException

from src.domain.integrations.infrastructure.adapters import (
    RazorpayAdapter, GoogleLoginAdapter, FirebasePushAdapter, SendGridEmailAdapter, GoogleMeetAdapter,
    TwilioSmsAdapter, TwilioWhatsAppAdapter
)
from src.shared.auth.dependencies import require_auth

router = APIRouter(prefix="/api/v1/integrations", tags=["Enterprise Integration Platform"], dependencies=[Depends(require_auth)])

# Singleton Integration Hub registry setup (using env vars)
hub = IntegrationHub()
hub.register_provider("razorpay", "payment", RazorpayAdapter, {
    "key_id": os.getenv("RAZORPAY_KEY_ID", ""),
    "key_secret": os.getenv("RAZORPAY_KEY_SECRET", "")
})
hub.register_provider("google_login", "identity", GoogleLoginAdapter, {
    "client_id": os.getenv("GOOGLE_OAUTH_CLIENT_ID", "")
})
hub.register_provider("firebase_push", "notification", FirebasePushAdapter, {
    "project_id": os.getenv("FIREBASE_PROJECT_ID", "schoolos_fcm")
})
hub.register_provider("sendgrid_email", "email", SendGridEmailAdapter, {
    "api_key": os.getenv("SENDGRID_API_KEY", "")
})
hub.register_provider("google_meet", "meet", GoogleMeetAdapter, {
    "client_secret": os.getenv("GOOGLE_MEET_CLIENT_SECRET", "")
})
hub.register_provider("twilio_sms", "sms", TwilioSmsAdapter, {})
hub.register_provider("twilio_whatsapp", "whatsapp", TwilioWhatsAppAdapter, {})


# Schemas
class PaymentRequest(BaseModel):
    provider_name: str = "razorpay"
    amount: float
    currency: str = "INR"
    metadata: Dict[str, Any] = {}

class AuthRequest(BaseModel):
    provider_name: str = "google_login"
    token: str

class PushRequest(BaseModel):
    provider_name: str = "firebase_push"
    recipient_id: str
    title: str
    body: str

class EmailRequest(BaseModel):
    provider_name: str = "sendgrid_email"
    recipient: str
    subject: str
    body: str

class MeetRequest(BaseModel):
    provider_name: str = "google_meet"
    topic: str
    start_time: str
    duration_minutes: int

class SmsRequest(BaseModel):
    provider_name: str = "twilio_sms"
    recipient: str
    body: str

class WhatsAppRequest(BaseModel):
    provider_name: str = "twilio_whatsapp"
    recipient: str
    body: str
    template_name: Optional[str] = None
    variables: Optional[Dict[str, Any]] = None


@router.get("/providers")
def list_providers():
    return [
        {
            "name": p["name"],
            "category": p["category"],
            "is_active": p["is_active"]
        }
        for p in hub._providers.values()
    ]


@router.get("/providers/{name}/health")
def check_provider_health(name: str):
    try:
        provider_info = hub._providers.get(name)
        if not provider_info:
            raise HTTPException(status_code=404, detail="Provider not found")
        
        breaker = hub._circuit_breakers[name]
        return {
            "name": name,
            "category": provider_info["category"],
            "status": "healthy" if breaker.state == "CLOSED" else "degraded",
            "circuit_breaker_state": breaker.state,
            "failure_count": breaker.failure_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/pay")
def process_payment(req: PaymentRequest):
    try:
        adapter = hub.get_provider(req.provider_name)
        return adapter.process_payment(req.amount, req.currency, req.metadata)
    except CircuitBreakerOpenException as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/auth")
def authenticate_user(req: AuthRequest):
    try:
        adapter = hub.get_provider(req.provider_name)
        return adapter.authenticate_token(req.token)
    except CircuitBreakerOpenException as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/broadcast")
def send_notification(req: PushRequest):
    try:
        adapter = hub.get_provider(req.provider_name)
        success = adapter.send_push_notification(req.recipient_id, req.title, req.body)
        return {"success": success}
    except CircuitBreakerOpenException as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/email")
def send_email(req: EmailRequest):
    try:
        adapter = hub.get_provider(req.provider_name)
        success = adapter.send_email(req.recipient, req.subject, req.body)
        return {"success": success}
    except CircuitBreakerOpenException as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/meeting")
def schedule_meeting(req: MeetRequest):
    try:
        adapter = hub.get_provider(req.provider_name)
        return adapter.create_meeting_room(req.topic, req.start_time, req.duration_minutes)
    except CircuitBreakerOpenException as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/sms")
def send_sms(req: SmsRequest):
    try:
        adapter = hub.get_provider(req.provider_name)
        success = adapter.send_sms(req.recipient, req.body)
        return {"success": success}
    except CircuitBreakerOpenException as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/whatsapp")
def send_whatsapp(req: WhatsAppRequest):
    try:
        adapter = hub.get_provider(req.provider_name)
        success = adapter.send_whatsapp(req.recipient, req.body, req.template_name, req.variables)
        return {"success": success}
    except CircuitBreakerOpenException as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Webhook Gateway (Unauthenticated Public Webhook Endpoint) ───────────────
import hmac
import hashlib
import logging
from fastapi import Request

logger = logging.getLogger(__name__)
webhook_router = APIRouter(prefix="/api/v1/integrations/webhook", tags=["Webhook Gateway"])

_processed_events = set()

@webhook_router.post("/razorpay")
async def handle_razorpay_webhook(request: Request):
    signature = request.headers.get("X-Razorpay-Signature") or request.headers.get("x-razorpay-signature")
    secret = (os.getenv("RAZORPAY_WEBHOOK_SECRET") or os.getenv("RAZORPAY_KEY_SECRET", "")).strip('"').strip("'")


    body = await request.body()
    
    if secret and signature:
        expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            logger.warning("Invalid Razorpay webhook signature received.")
            raise HTTPException(status_code=400, detail="Invalid signature")



    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event_id = payload.get("event_id") or payload.get("id")
    event_type = payload.get("event", "unknown")

    if event_id and event_id in _processed_events:
        logger.info(f"Duplicate Razorpay webhook event ignored: {event_id}")
        return {"status": "ignored", "reason": "duplicate", "event_id": event_id}

    if event_id:
        _processed_events.add(event_id)

    logger.info(f"Processing Razorpay webhook event: {event_type} (ID: {event_id})")

    # Handled event types: payment.authorized, payment.captured, payment.failed, order.paid, refund.created, refund.processed
    handled_events = [
        "payment.authorized", "payment.captured", "payment.failed",
        "order.paid", "refund.created", "refund.processed"
    ]

    return {
        "status": "processed",
        "event": event_type,
        "event_id": event_id,
        "handled": event_type in handled_events
    }

