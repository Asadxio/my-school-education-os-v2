from sqlalchemy import Column, String, Integer, JSON, DateTime, Boolean
from src.shared.events.outbox import Base
import uuid
from datetime import datetime, UTC

class OnboardingRequestDB(Base):
    __tablename__ = "onboarding_requests"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # School Profile details
    school_name = Column(String, index=True, nullable=False)
    school_email = Column(String, index=True, unique=True, nullable=False)
    school_phone = Column(String, nullable=False)
    location = Column(String, nullable=False)
    language = Column(String, default="en", nullable=False)
    timezone = Column(String, default="UTC", nullable=False)
    currency = Column(String, default="USD", nullable=False)
    school_type = Column(String, nullable=False)
    
    # Principal account info
    principal_name = Column(String, nullable=False)
    principal_email = Column(String, nullable=False)
    principal_phone = Column(String, nullable=False)
    principal_password_hash = Column(String, nullable=False)
    
    # Verification tokens
    email_verification_token = Column(String, nullable=True)
    email_token_expires_at = Column(DateTime, nullable=True)
    phone_otp_code = Column(String, nullable=True)
    phone_otp_expires_at = Column(DateTime, nullable=True)
    phone_otp_retries = Column(Integer, default=0, nullable=False)
    
    # Onboarding workflow status engine
    status = Column(String, default="PENDING", index=True, nullable=False)
    error_message = Column(String, nullable=True)
    
    # Wizard step & save-and-resume progress
    wizard_step = Column(Integer, default=1, nullable=False)
    draft_data = Column(JSON, nullable=True)

class PlatformBrandingDB(Base):
    __tablename__ = "platform_branding"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, index=True, nullable=False)
    logo_url = Column(String, nullable=True)
    primary_color = Column(String, default="#4F46E5", nullable=False)
    secondary_color = Column(String, default="#06B6D4", nullable=False)
    theme_mode = Column(String, default="dark", nullable=False)

    # Sprint S-5 White Label columns
    app_name = Column(String, nullable=True)
    short_name = Column(String, nullable=True)
    logo_hash = Column(String, nullable=True)
    dark_logo_url = Column(String, nullable=True)
    favicon_url = Column(String, nullable=True)
    splash_screen_url = Column(String, nullable=True)
    login_background_url = Column(String, nullable=True)
    email_header_url = Column(String, nullable=True)
    footer_text = Column(String, nullable=True)
    support_url = Column(String, nullable=True)
    privacy_policy_url = Column(String, nullable=True)
    terms_url = Column(String, nullable=True)
    contact_info = Column(JSON, nullable=True)

class PlatformSettingDB(Base):
    __tablename__ = "platform_settings"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, index=True, nullable=False)
    key = Column(String, index=True, nullable=False)
    value = Column(String, nullable=False)
    description = Column(String, nullable=True)
