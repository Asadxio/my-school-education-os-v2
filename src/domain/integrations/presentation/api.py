from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

from src.domain.integrations.application.services import IntegrationHub, CircuitBreakerOpenException
from src.domain.integrations.infrastructure.adapters import (
    RazorpayAdapter, GoogleLoginAdapter, FirebasePushAdapter, SendGridEmailAdapter, GoogleMeetAdapter
)

router = APIRouter(prefix="/api/v1/integrations", tags=["Enterprise Integration Platform"])

# Singleton Integration Hub registry setup
hub = IntegrationHub()
hub.register_provider("razorpay", "payment", RazorpayAdapter, {"key_id": "rzp_live_123", "key_secret": "secret"})
hub.register_provider("google_login", "identity", GoogleLoginAdapter, {"client_id": "google_oauth_id"})
hub.register_provider("firebase_push", "notification", FirebasePushAdapter, {"project_id": "schoolos_fcm"})
hub.register_provider("sendgrid_email", "email", SendGridEmailAdapter, {"api_key": "sg_api_key_value"})
hub.register_provider("google_meet", "meet", GoogleMeetAdapter, {"client_secret": "meet_secret"})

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
