import logging
import random
import uuid
import hashlib
from datetime import datetime, timedelta, UTC
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from src.shared.events.outbox import SessionLocal
from src.domain.onboarding.infrastructure.models import OnboardingRequestDB, PlatformBrandingDB, PlatformSettingDB
from src.domain.onboarding.presentation.otp_provider import ConsoleOTPProvider
from src.domain.onboarding.presentation.keycloak_client import KeycloakAdminClient

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/onboarding", tags=["onboarding"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ── Pydantic Schemas ────────────────────────────────────────────────────────
class RegisterSchoolRequest(BaseModel):
    school_name: str
    school_email: str
    school_phone: str
    location: str
    language: str = "en"
    timezone: str = "UTC"
    currency: str = "USD"
    school_type: str
    principal_name: str
    principal_email: str
    principal_phone: str
    principal_password: str

class VerifyEmailRequest(BaseModel):
    school_email: str
    token: str

class VerifyPhoneRequest(BaseModel):
    school_email: str
    otp: str

class SaveWizardRequest(BaseModel):
    onboarding_request_id: str
    wizard_step: int
    draft_data: Dict[str, Any]

class ProvisionTenantRequest(BaseModel):
    onboarding_request_id: str

# Helper to hash passwords locally (sha256)
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

# ── Endpoints ───────────────────────────────────────────────────────────────

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_school(payload: RegisterSchoolRequest, db: Session = Depends(get_db)):
    """
    Module 1: Public School Registration
    Idempotent: If email is already registered and status is COMPLETED, reject.
    If status is PENDING or FAILED, return the existing record to resume.
    """
    existing = db.query(OnboardingRequestDB).filter(
        OnboardingRequestDB.school_email == payload.school_email
    ).first()

    if existing:
        if existing.status == "COMPLETED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="School email is already onboarded."
            )
        # Return existing to support save-and-resume / idempotency
        logger.info(f"Onboarding request for {payload.school_email} already exists. Returning existing ID: {existing.id}")
        return {
            "onboarding_request_id": existing.id,
            "status": existing.status,
            "wizard_step": existing.wizard_step,
            "message": "Resuming existing onboarding request."
        }

    # Generate verification tokens
    email_token = str(uuid.uuid4())
    otp_code = str(random.randint(100000, 999999))
    now = datetime.now(UTC)

    new_request = OnboardingRequestDB(
        school_name=payload.school_name,
        school_email=payload.school_email,
        school_phone=payload.school_phone,
        location=payload.location,
        language=payload.language,
        timezone=payload.timezone,
        currency=payload.currency,
        school_type=payload.school_type,
        principal_name=payload.principal_name,
        principal_email=payload.principal_email,
        principal_phone=payload.principal_phone,
        principal_password_hash=hash_password(payload.principal_password),
        email_verification_token=email_token,
        email_token_expires_at=now + timedelta(hours=24),
        phone_otp_code=otp_code,
        phone_otp_expires_at=now + timedelta(minutes=10),
        status="PENDING",
        wizard_step=1,
        draft_data={
            "school_name": payload.school_name,
            "school_email": payload.school_email,
            "school_phone": payload.school_phone,
            "location": payload.location,
            "language": payload.language,
            "timezone": payload.timezone,
            "currency": payload.currency,
            "school_type": payload.school_type,
            "principal_name": payload.principal_name,
            "principal_email": payload.principal_email,
            "principal_phone": payload.principal_phone,
            "principal_password": payload.principal_password  # Keep in draft temporarily to pass to Keycloak
        }
    )

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    # Print / log OTP & Email link (Console mocking)
    logger.info(f"[EMAIL VERIFICATION] Link: http://localhost:3000/register-school?token={email_token}&email={payload.school_email}")
    otp_provider = ConsoleOTPProvider()
    await otp_provider.send_otp(payload.school_phone, otp_code)

    return {
        "onboarding_request_id": new_request.id,
        "status": new_request.status,
        "wizard_step": new_request.wizard_step,
        "message": "School registration request created. Please verify email and phone."
    }

@router.post("/verify-email")
async def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    """Module 2: Email Verification"""
    req = db.query(OnboardingRequestDB).filter(
        OnboardingRequestDB.school_email == payload.school_email
    ).first()

    if not req:
        raise HTTPException(status_code=404, detail="Onboarding request not found.")

    if req.email_token_expires_at and req.email_token_expires_at.replace(tzinfo=UTC) < datetime.now(UTC):
        raise HTTPException(status_code=400, detail="Email verification token expired.")

    if req.email_verification_token != payload.token:
        raise HTTPException(status_code=400, detail="Invalid email verification token.")

    # Transition state
    if req.status == "PENDING":
        req.status = "EMAIL_VERIFIED"
    elif req.status == "PHONE_VERIFIED":
        # Both verified!
        req.status = "VERIFIED"

    req.email_verification_token = None
    req.email_token_expires_at = None
    db.commit()

    return {"status": req.status, "message": "Email verified successfully."}

@router.post("/verify-phone")
async def verify_phone(payload: VerifyPhoneRequest, db: Session = Depends(get_db)):
    """Module 3: Phone Verification"""
    req = db.query(OnboardingRequestDB).filter(
        OnboardingRequestDB.school_email == payload.school_email
    ).first()

    if not req:
        raise HTTPException(status_code=404, detail="Onboarding request not found.")

    if req.phone_otp_retries >= 3:
        raise HTTPException(status_code=400, detail="Too many failed attempts. Code locked.")

    if req.phone_otp_expires_at and req.phone_otp_expires_at.replace(tzinfo=UTC) < datetime.now(UTC):
        raise HTTPException(status_code=400, detail="Phone OTP code has expired.")

    if req.phone_otp_code != payload.otp:
        req.phone_otp_retries += 1
        db.commit()
        raise HTTPException(status_code=400, detail=f"Invalid OTP code. {3 - req.phone_otp_retries} attempts left.")

    # Transition state
    if req.status == "PENDING":
        req.status = "PHONE_VERIFIED"
    elif req.status == "EMAIL_VERIFIED":
        # Both verified!
        req.status = "VERIFIED"

    req.phone_otp_code = None
    req.phone_otp_expires_at = None
    req.phone_otp_retries = 0
    db.commit()

    return {"status": req.status, "message": "Phone verified successfully."}

@router.post("/wizard/save")
async def save_wizard(payload: SaveWizardRequest, db: Session = Depends(get_db)):
    """Module 6: Onboarding Wizard save progress state"""
    req = db.query(OnboardingRequestDB).filter(
        OnboardingRequestDB.id == payload.onboarding_request_id
    ).first()

    if not req:
        raise HTTPException(status_code=404, detail="Onboarding request not found.")

    req.wizard_step = payload.wizard_step
    # Merge existing draft_data with new changes
    current_draft = dict(req.draft_data or {})
    current_draft.update(payload.draft_data)
    req.draft_data = current_draft
    flag_modified(req, "draft_data")
    db.commit()

    return {"status": "SUCCESS", "wizard_step": req.wizard_step}

@router.get("/wizard/resume/{id}")
async def resume_wizard(id: str, db: Session = Depends(get_db)):
    """Module 6: Resume onboarding wizard draft"""
    req = db.query(OnboardingRequestDB).filter(OnboardingRequestDB.id == id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Onboarding request not found.")

    return {
        "onboarding_request_id": req.id,
        "wizard_step": req.wizard_step,
        "draft_data": req.draft_data,
        "status": req.status
    }

@router.get("/status/{id}")
async def get_status(id: str, db: Session = Depends(get_db)):
    """Module 7: Onboarding request status endpoint"""
    req = db.query(OnboardingRequestDB).filter(OnboardingRequestDB.id == id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Onboarding request not found.")

    return {
        "onboarding_request_id": req.id,
        "status": req.status,
        "error_message": req.error_message
    }

@router.post("/provision")
async def provision_tenant(payload: ProvisionTenantRequest, db: Session = Depends(get_db)):
    """
    Module 4: Tenant Provisioning Transaction
    Module 5: Principal Account Creation
    """
    req = db.query(OnboardingRequestDB).filter(
        OnboardingRequestDB.id == payload.onboarding_request_id
    ).first()

    if not req:
        raise HTTPException(status_code=404, detail="Onboarding request not found.")

    if req.status == "COMPLETED":
        return {"status": "COMPLETED", "message": "Tenant is already provisioned."}

    # Generate a unique slug tenant_id
    tenant_slug = req.school_name.lower().replace(" ", "-")
    tenant_id = f"{tenant_slug}-{str(uuid.uuid4())[:8]}"

    kc_client = KeycloakAdminClient()
    kc_user_id = None

    # Retrieve password from draft data
    password = (req.draft_data or {}).get("principal_password", "TempPass123!")

    try:
        # 1. Create Keycloak user
        kc_user_id = await kc_client.create_user(
            email=req.principal_email,
            name=req.principal_name,
            phone=req.principal_phone,
            password=password,
            tenant_id=tenant_id
        )

        # 2. Assign role mapping in Keycloak
        await kc_client.assign_role(kc_user_id, "admin")
        await kc_client.assign_role(kc_user_id, "Principal")

        # 3. Seed ERP database entities under the new tenant_id inside transaction context
        # Only seed Onboarding's own local models (PlatformBrandingDB, PlatformSettingDB)
        branding = PlatformBrandingDB(
            tenant_id=tenant_id,
            logo_url=(req.draft_data or {}).get("logo_url"),
            primary_color=(req.draft_data or {}).get("primary_color", "#4F46E5"),
            secondary_color=(req.draft_data or {}).get("secondary_color", "#06B6D4"),
            theme_mode=(req.draft_data or {}).get("theme_mode", "dark")
        )
        db.add(branding)

        # Default platform settings (Module 4 settings)
        db.add(PlatformSettingDB(tenant_id=tenant_id, key="allow_self_registration", value="true", description="Allow students to register online"))
        db.add(PlatformSettingDB(tenant_id=tenant_id, key="auto_fee_invoicing", value="false", description="Generate fee invoices automatically"))
        db.add(PlatformSettingDB(tenant_id=tenant_id, key="enable_notifications", value="true", description="Enable notification templates"))

        # 4. Publish TenantProvisioned event to transaction outbox (event-driven)
        from src.shared.events.outbox import OutboxMessage
        from datetime import UTC
        
        event_id = str(uuid.uuid4())
        event_payload = {
            "tenant_id": tenant_id,
            "school_name": req.school_name,
            "logo_url": (req.draft_data or {}).get("logo_url"),
            "primary_color": (req.draft_data or {}).get("primary_color", "#4F46E5"),
            "secondary_color": (req.draft_data or {}).get("secondary_color", "#06B6D4"),
            "theme_mode": (req.draft_data or {}).get("theme_mode", "dark")
        }
        
        outbox_payload = {
            "event_type": "TenantProvisioned",
            "topic": "onboarding.provisioning",
            "metadata": {
                "tenant_id": tenant_id,
                "event_id": event_id,
                "idempotency_key": event_id,
                "correlation_id": f"provision-{tenant_id}",
                "schema_location": "schemas/onboarding/tenant_provisioned_v1.json",
                "aggregate_id": tenant_id,
                "aggregate_version": 1,
                "occurred_at": datetime.now(UTC).replace(tzinfo=None).isoformat()
            },
            "payload": event_payload,
            "headers": {}
        }
        
        outbox_msg = OutboxMessage(
            id=event_id,
            topic="onboarding.provisioning",
            event_type="TenantProvisioned",
            payload=outbox_payload
        )
        db.add(outbox_msg)

        # Final status updates
        req.status = "COMPLETED"
        req.error_message = None
        
        # Commit the transaction atomically
        db.commit()
        logger.info(f"Atomic tenant provisioning succeeded for school {req.school_name} with tenant ID {tenant_id}")

        return {
            "status": "COMPLETED",
            "tenant_id": tenant_id,
            "principal_email": req.principal_email,
            "message": "Tenant provisioned successfully with default configurations."
        }

    except Exception as e:
        logger.error(f"Tenant provisioning transaction failed. Initiating compensation/rollback: {e}")
        db.rollback()

        # Compensating action: Delete keycloak user if it was created
        if kc_user_id:
            try:
                await kc_client.delete_user(kc_user_id)
            except Exception as kc_err:
                logger.error(f"Keycloak compensation deletion failed: {kc_err}")

        # Update request status to FAILED
        req.status = "FAILED"
        req.error_message = str(e)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Provisioning failed: {e}"
        )
    finally:
        await kc_client.close()
