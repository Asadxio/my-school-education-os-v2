import logging
import random
import uuid
import hashlib
import os
from datetime import datetime, timedelta, UTC
from src.shared.utils.datetime import utc_now_naive
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext
from src.shared.events.outbox import SessionLocal
from src.domain.onboarding.infrastructure.models import (
    OnboardingRequestDB, PlatformBrandingDB, PlatformSettingDB,
    OnboardingSessionDB, OnboardingStepDB, WizardAttachmentDB
)
from src.domain.onboarding.presentation.otp_provider import ConsoleOTPProvider, get_otp_provider
from src.domain.onboarding.presentation.keycloak_client import KeycloakAdminClient
from src.domain.onboarding.application.wizard_service import (
    OnboardingWizardService, LockConflictError, StepValidationError
)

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
    now = utc_now_naive()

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

    # Send OTP via configured provider (Twilio in prod, Console in dev/test)
    logger.info(f"[EMAIL VERIFICATION] Link: http://localhost:3000/register-school?token={email_token}&email={payload.school_email}")
    otp_provider = get_otp_provider()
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

    if req.email_token_expires_at and req.email_token_expires_at < utc_now_naive():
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

    if req.phone_otp_expires_at and req.phone_otp_expires_at < utc_now_naive():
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
async def save_wizard(payload: SaveWizardRequest, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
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
async def resume_wizard(id: str, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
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
async def get_status(id: str, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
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
async def provision_tenant(payload: ProvisionTenantRequest, claims: dict = Depends(require_role(["Super Admin"])), db: Session = Depends(get_db)):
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
                "occurred_at": utc_now_naive().replace(tzinfo=None).isoformat()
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


# ── Wizard Pydantic Schemas ──────────────────────────────────────────────────

class StartWizardSessionRequest(BaseModel):
    school_name: str
    school_email: str
    owner_user_id: str


class LockWizardSessionRequest(BaseModel):
    user_id: str
    user_name: str


class SaveStepRequest(BaseModel):
    user_id: str
    data: Dict[str, Any]


class FinishWizardRequest(BaseModel):
    user_id: str


# ── Wizard API Endpoints ─────────────────────────────────────────────────────

@router.post("/wizard/session", status_code=status.HTTP_201_CREATED)
def start_wizard_session(payload: StartWizardSessionRequest, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
    """Start or resume an onboarding wizard session."""
    try:
        session = OnboardingWizardService.create_session(
            db=db,
            school_name=payload.school_name,
            school_email=payload.school_email,
            owner_user_id=payload.owner_user_id
        )
        return {
            "session_id": session.id,
            "school_name": session.school_name,
            "school_email": session.school_email,
            "current_step": session.current_step,
            "status": session.status,
            "owner_user_id": session.owner_user_id,
        }
    except Exception as e:
        logger.error(f"Error starting wizard session: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/wizard/session/{session_id}")
def get_wizard_session(session_id: str, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
    """Retrieve the full onboarding wizard session state."""
    session = db.query(OnboardingSessionDB).filter_by(id=session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Wizard session not found.")
    
    steps = db.query(OnboardingStepDB).filter_by(session_id=session_id).all()
    steps_data = []
    for step in steps:
        steps_data.append({
            "step_number": step.step_number,
            "status": step.status,
            "validated": step.validated,
            "data": step.data,
            "updated_at": step.updated_at.isoformat() if step.updated_at else None
        })

    attachments = db.query(WizardAttachmentDB).filter_by(session_id=session_id).all()
    attachments_data = []
    for att in attachments:
        attachments_data.append({
            "id": att.id,
            "step_number": att.step_number,
            "filename": att.filename,
            "content_type": att.content_type,
            "file_size": att.file_size,
            "uploaded_by": att.uploaded_by,
            "uploaded_at": att.uploaded_at.isoformat() if att.uploaded_at else None
        })

    return {
        "session_id": session.id,
        "school_name": session.school_name,
        "school_email": session.school_email,
        "current_step": session.current_step,
        "status": session.status,
        "owner_user_id": session.owner_user_id,
        "active_lock_owner_id": session.active_lock_owner_id,
        "active_lock_owner_name": session.active_lock_owner_name,
        "lock_expires_at": session.lock_expires_at.isoformat() if session.lock_expires_at else None,
        "steps": steps_data,
        "attachments": attachments_data
    }


@router.post("/wizard/session/{session_id}/lock")
def acquire_lock(session_id: str, payload: LockWizardSessionRequest, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
    """Acquire or renew a cooperative editing lock."""
    try:
        lock_expires_at = OnboardingWizardService.acquire_lock(
            db=db,
            session_id=session_id,
            user_id=payload.user_id,
            user_name=payload.user_name
        )
        return {
            "status": "SUCCESS",
            "message": "Lock acquired or renewed successfully.",
            "lock_expires_at": lock_expires_at.isoformat()
        }
    except LockConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "LOCK_CONFLICT",
                "message": str(e),
                "active_editor": e.active_editor
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error locking session: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/wizard/session/{session_id}/lock")
def release_lock(session_id: str, user_id: str, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
    """Release a cooperative editing lock."""
    try:
        OnboardingWizardService.release_lock(
            db=db,
            session_id=session_id,
            user_id=user_id
        )
        return {
            "status": "SUCCESS",
            "message": "Lock released successfully."
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error releasing lock: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/wizard/session/{session_id}/checklist")
def get_checklist(session_id: str, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
    """Retrieve the real-time completeness and validation status checklist."""
    try:
        checklist = OnboardingWizardService.get_validation_checklist(
            db=db,
            session_id=session_id
        )
        return checklist
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting checklist: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put("/wizard/session/{session_id}/step/{step_number}")
def save_step(session_id: str, step_number: int, payload: SaveStepRequest, claims: dict = Depends(require_auth), db: Session = Depends(get_db)):
    """Save step payload data with validation."""
    try:
        step = OnboardingWizardService.save_step_data(
            db=db,
            session_id=session_id,
            step_number=step_number,
            user_id=payload.user_id,
            data=payload.data
        )
        return {
            "status": "SUCCESS",
            "step_number": step.step_number,
            "step_status": step.status,
            "validated": step.validated
        }
    except LockConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "LOCK_CONFLICT",
                "message": str(e),
                "active_editor": e.active_editor
            }
        )
    except StepValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "VALIDATION_FAILED",
                "message": str(e),
                "errors": e.errors
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error saving step data: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/wizard/session/{session_id}/step/{step_number}/attachments")
async def upload_attachment(
    session_id: str,
    step_number: int,
    user_id: str,
    file: UploadFile = File(...),
    claims: dict = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """Upload document/branding attachments with size and MIME type verification."""
    # Sizing constraint: 10MB limit
    MAX_FILE_SIZE = 10 * 1024 * 1024
    content = await file.read()
    file_size = len(content)
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum limit of 10MB."
        )

    # MIME constraints: png, jpeg, gif, pdf
    ALLOWED_MIME_TYPES = ["image/png", "image/jpeg", "image/gif", "application/pdf"]
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file.content_type}. Allowed: png, jpeg, gif, pdf"
        )

    try:
        # Create persistent upload directory
        UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        
        unique_filename = f"{uuid.uuid4()}_{file.filename}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        with open(file_path, "wb") as f:
            f.write(content)

        attachment = OnboardingWizardService.upload_attachment(
            db=db,
            session_id=session_id,
            step_number=step_number,
            user_id=user_id,
            filename=file.filename,
            content_type=file.content_type,
            file_size=file_size,
            file_path=file_path
        )

        return {
            "status": "SUCCESS",
            "attachment_id": attachment.id,
            "filename": attachment.filename,
            "content_type": attachment.content_type,
            "file_size": attachment.file_size
        }
    except LockConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "LOCK_CONFLICT",
                "message": str(e),
                "active_editor": e.active_editor
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error uploading attachment: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.delete("/wizard/session/{session_id}/attachments/{attachment_id}")
def delete_attachment(
    session_id: str,
    attachment_id: str,
    user_id: str,
    claims: dict = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """Delete a step attachment."""
    try:
        OnboardingWizardService.delete_attachment(
            db=db,
            session_id=session_id,
            attachment_id=attachment_id,
            user_id=user_id
        )
        return {
            "status": "SUCCESS",
            "message": "Attachment deleted successfully."
        }
    except LockConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "LOCK_CONFLICT",
                "message": str(e),
                "active_editor": e.active_editor
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting attachment: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/wizard/session/{session_id}/finish")
def finish_onboarding(
    session_id: str,
    payload: FinishWizardRequest,
    claims: dict = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """Finalize the onboarding wizard, triggering tenant registry, DB seeding, IAM accounts creation, and Outbox event."""
    try:
        tenant_id = OnboardingWizardService.finish_onboarding(
            db=db,
            session_id=session_id,
            user_id=payload.user_id
        )
        return {
            "status": "SUCCESS",
            "message": "Onboarding completed and tenant provisioned successfully.",
            "tenant_id": tenant_id
        }
    except LockConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "LOCK_CONFLICT",
                "message": str(e),
                "active_editor": e.active_editor
            }
        )
    except StepValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "VALIDATION_FAILED",
                "message": str(e),
                "errors": e.errors
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error finishing onboarding: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error during finalization: {str(e)}")


from fastapi import Form
from fastapi.responses import StreamingResponse
import io

@router.post("/import", status_code=status.HTTP_202_ACCEPTED)
def upload_bulk_file(
    entity_type: str = Form(...),
    dry_run: bool = Form(True),
    profile_name: Optional[str] = Form(None),
    import_mode: str = Form("APPEND"),
    file: UploadFile = File(...),
    claims: dict = Depends(require_role(["admin", "Super Admin"])),
    db: Session = Depends(get_db)
):
    # Verify entity type
    if entity_type not in ["student", "staff", "academics", "fee"]:
        raise HTTPException(status_code=400, detail="Invalid entity_type. Must be student, staff, academics, or fee.")

    # Validate file size & MIME type
    # Max size = 50 MB
    content = file.file.read()
    file_size = len(content)
    if file_size > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size exceeds maximum limit of 50 MB.")

    mime = file.content_type or ""
    if not (mime.startswith("text/") or "csv" in mime or "spreadsheet" in mime or "excel" in mime or file.filename.endswith((".csv", ".xlsx"))):
        raise HTTPException(status_code=400, detail="Unsupported file format. Must be CSV or XLSX.")

    # Calculate SHA-256 file hash
    h = hashlib.sha256()
    h.update(content)
    file_hash = h.hexdigest()

    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant context not initialized")
    
    # Check for duplicate file upload
    from src.domain.onboarding.infrastructure.models import BulkImportJobDB
    duplicate_job = db.query(BulkImportJobDB).filter_by(
        tenant_id=tenant_id, file_hash=file_hash, status="COMPLETED"
    ).first()
    if duplicate_job:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate file. This file has already been successfully imported.")

    # Save content to temporary file
    temp_dir = "temp_uploads"
    os.makedirs(temp_dir, exist_ok=True)
    temp_path = os.path.join(temp_dir, f"{str(uuid.uuid4())}_{file.filename}")
    with open(temp_path, "wb") as tf:
        tf.write(content)

    # Insert BulkImportJobDB
    import_job = BulkImportJobDB(
        tenant_id=tenant_id,
        file_hash=file_hash,
        file_name=file.filename,
        entity_type=entity_type,
        status="PENDING",
        import_mode=import_mode
    )
    db.add(import_job)
    db.flush()

    # Insert BackgroundJobDB to execute worker
    from src.domain.super_admin.infrastructure.models import BackgroundJobDB
    bg_job = BackgroundJobDB(
        tenant_id=tenant_id,
        job_type="Bulk Import",
        payload={
            "import_job_id": import_job.id,
            "file_path": temp_path,
            "mime_type": mime,
            "entity_type": entity_type,
            "profile_name": profile_name,
            "dry_run": dry_run
        }
    )
    db.add(bg_job)
    db.commit()

    return {
        "job_id": import_job.id,
        "status": import_job.status,
        "entity_type": entity_type,
        "file_hash": file_hash,
        "total_rows": 0,
        "created_at": import_job.created_at.isoformat()
    }

@router.get("/import/jobs/{job_id}")
def get_import_job_status(job_id: str, claims: dict = Depends(require_role(["admin", "Super Admin"])), db: Session = Depends(get_db)):
    from src.domain.onboarding.infrastructure.models import BulkImportJobDB, BulkImportErrorDB
    job = db.query(BulkImportJobDB).filter_by(id=job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Import job not found.")

    errors = db.query(BulkImportErrorDB).filter_by(job_id=job_id).all()
    error_list = [
        {
            "row_index": e.row_index,
            "row_identifier": e.row_identifier,
            "column_name": e.column_name,
            "invalid_value": e.invalid_value,
            "error_message": e.error_message,
            "suggested_fix": e.suggested_fix
        } for e in errors
    ]

    progress_percentage = 0.0
    if job.total_rows > 0:
        progress_percentage = (job.processed_rows / job.total_rows) * 100.0

    return {
        "job_id": job.id,
        "status": job.status,
        "entity_type": job.entity_type,
        "total_rows": job.total_rows,
        "processed_rows": job.processed_rows,
        "progress_percentage": round(progress_percentage, 2),
        "error_count": job.error_count,
        "warning_count": job.warning_count,
        "errors": error_list,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat()
    }

@router.get("/import/jobs/{job_id}/download-errors")
def download_import_errors(job_id: str, claims: dict = Depends(require_role(["admin", "Super Admin"])), db: Session = Depends(get_db)):
    from src.domain.onboarding.infrastructure.models import BulkImportJobDB, BulkImportErrorDB
    job = db.query(BulkImportJobDB).filter_by(id=job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Import job not found.")

    errors = db.query(BulkImportErrorDB).filter_by(job_id=job_id).all()
    
    # Generate CSV stream
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Row Index", "Row Identifier", "Column Name", "Invalid Value", "Error Message", "Suggested Fix"])
    for e in errors:
        writer.writerow([e.row_index, e.row_identifier, e.column_name, e.invalid_value, e.error_message, e.suggested_fix])
    
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=import_errors_{job_id}.csv"}
    )

