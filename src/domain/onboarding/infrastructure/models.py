from sqlalchemy import Column, String, Integer, Float, JSON, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, GlobalScopeMixin
import uuid
from datetime import datetime, UTC

class OnboardingRequestDB(GlobalScopeMixin, Base):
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
    primary_color = Column(String, default="#4F46E5", nullable=False)
    secondary_color = Column(String, default="#06B6D4", nullable=False)
    theme_mode = Column(String, default="dark", nullable=False)

    # StorageObject References (CTO Rule: no raw URLs)
    logo_storage_id = Column(String, nullable=True)
    dark_logo_storage_id = Column(String, nullable=True)
    favicon_storage_id = Column(String, nullable=True)
    splash_screen_storage_id = Column(String, nullable=True)
    login_background_storage_id = Column(String, nullable=True)
    email_header_storage_id = Column(String, nullable=True)
    logo_hash = Column(String, nullable=True)

    @property
    def logo_url(self):
        return self.logo_storage_id

    @logo_url.setter
    def logo_url(self, value):
        self.logo_storage_id = value

    @property
    def dark_logo_url(self):
        return self.dark_logo_storage_id

    @dark_logo_url.setter
    def dark_logo_url(self, value):
        self.dark_logo_storage_id = value

    @property
    def favicon_url(self):
        return self.favicon_storage_id

    @favicon_url.setter
    def favicon_url(self, value):
        self.favicon_storage_id = value

    @property
    def splash_screen_url(self):
        return self.splash_screen_storage_id

    @splash_screen_url.setter
    def splash_screen_url(self, value):
        self.splash_screen_storage_id = value

    @property
    def login_background_url(self):
        return self.login_background_storage_id

    @login_background_url.setter
    def login_background_url(self, value):
        self.login_background_storage_id = value

    @property
    def email_header_url(self):
        return self.email_header_storage_id

    @email_header_url.setter
    def email_header_url(self, value):
        self.email_header_storage_id = value

    app_name = Column(String, nullable=True)
    short_name = Column(String, nullable=True)
    footer_text = Column(String, nullable=True)
    support_url = Column(String, nullable=True)
    privacy_policy_url = Column(String, nullable=True)
    terms_url = Column(String, nullable=True)
    contact_info = Column(JSON, nullable=True)

    # Document Themes (CTO Rule: PDF, Report Card themes)
    email_theme_config = Column(JSON, nullable=True)
    pdf_theme_config = Column(JSON, nullable=True)
    certificate_theme_config = Column(JSON, nullable=True)
    report_card_theme_config = Column(JSON, nullable=True)
    invoice_theme_config = Column(JSON, nullable=True)

class PlatformSettingDB(Base):
    __tablename__ = "platform_settings"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, index=True, nullable=False)
    key = Column(String, index=True, nullable=False)
    value = Column(String, nullable=False)
    description = Column(String, nullable=True)

class ImportTemplateDB(Base):
    __tablename__ = "import_templates"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_type = Column(String, unique=True, nullable=False) # e.g. STUDENT, TEACHER
    columns_schema = Column(JSON, nullable=False)

class ImportJobDB(Base):
    __tablename__ = "import_jobs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    template_id = Column(String, nullable=False, index=True)
    status = Column(String, default="PENDING", nullable=False) # PENDING, RUNNING, SUCCESS, FAILED
    created_by = Column(String, nullable=True)

class ImportRowDB(Base):
    __tablename__ = "import_rows"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = Column(String, nullable=False, index=True)
    row_index = Column(Integer, nullable=False)
    raw_data = Column(JSON, nullable=False)
    status = Column(String, default="PENDING", nullable=False) # PENDING, VALIDATED, ERROR, IMPORTED

class ImportRowErrorDB(Base):
    __tablename__ = "import_row_errors"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    row_id = Column(String, nullable=False, index=True)
    column_name = Column(String, nullable=False)
    error_message = Column(String, nullable=False)

class ImportResultDB(Base):
    __tablename__ = "import_results"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = Column(String, unique=True, nullable=False, index=True)
    total_rows = Column(Integer, default=0, nullable=False)
    success_count = Column(Integer, default=0, nullable=False)
    error_count = Column(Integer, default=0, nullable=False)


# ── Wizard Onboarding Relational Models (Sprint 2.2) ─────────────────────────

class OnboardingSessionDB(GlobalScopeMixin, Base):
    __tablename__ = "onboarding_sessions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    school_name = Column(String, nullable=False)
    school_email = Column(String, unique=True, nullable=False, index=True)
    status = Column(String, default="IN_PROGRESS", nullable=False) # IN_PROGRESS, COMPLETED, CANCELLED
    current_step = Column(Integer, default=1, nullable=False)
    completion_percentage = Column(Float, default=0.0, nullable=False)
    owner_user_id = Column(String, nullable=False)
    
    # Session locking & concurrency refinements
    locked_by_user_id = Column(String, nullable=True)
    lock_heartbeat_at = Column(DateTime, nullable=True)
    active_editor = Column(String, nullable=True)
    
    # Security: Resume token refinements
    resume_token = Column(String, nullable=True, index=True)
    resume_token_expires_at = Column(DateTime, nullable=True)
    
    # Draft versioning refinements
    draft_version = Column(Integer, default=1, nullable=False)
    
    created_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    last_updated_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), onupdate=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)

class OnboardingStepDB(GlobalScopeMixin, Base):
    __tablename__ = "onboarding_steps"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    step_number = Column(Integer, nullable=False)
    is_completed = Column(Boolean, default=False, nullable=False)
    is_skipped = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime, nullable=True)

class WizardAttachmentDB(GlobalScopeMixin, Base):
    __tablename__ = "wizard_attachments"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    attachment_type = Column(String, nullable=False) # LOGO, SEAL, LETTERHEAD, SIGNATURE
    storage_object_id = Column(String, ForeignKey("storage_objects.id"), nullable=False)
    original_storage_id = Column(String, nullable=True)
    thumbnail_storage_id = Column(String, nullable=True)
    optimized_storage_id = Column(String, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    previous_versions = Column(JSON, nullable=True) # list of past storage_object_id mapping details
    created_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)

class WizardAuditDB(GlobalScopeMixin, Base):
    __tablename__ = "wizard_audits"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    actor = Column(String, nullable=False)
    action = Column(String, nullable=False) # SAVE_STEP, UNDO, RESTORE, Heartbeat
    before_state = Column(JSON, nullable=True)
    after_state = Column(JSON, nullable=True)
    change_reason = Column(String, nullable=True)
    draft_version = Column(Integer, nullable=False)
    parent_version = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    correlation_id = Column(String, nullable=False)

class OnboardingAnalyticsDB(GlobalScopeMixin, Base):
    __tablename__ = "onboarding_analytics"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    event_name = Column(String, nullable=False) # WIZARD_STARTED, STEP_COMPLETED, STEP_DROPOFF, VALIDATION_FAILURE
    step_number = Column(Integer, nullable=True)
    completion_time_ms = Column(Integer, nullable=True)
    event_metadata = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)

class SchoolProfileConfigDB(Base):
    __tablename__ = "wizard_school_profiles"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    school_name = Column(String, nullable=False)
    display_name = Column(String, nullable=False)
    school_type = Column(String, nullable=False)
    board = Column(String, nullable=False)
    medium = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    address = Column(String, nullable=False)
    timezone = Column(String, nullable=False)
    country = Column(String, nullable=False)
    state = Column(String, nullable=False)
    city = Column(String, nullable=False)

class AcademicYearConfigDB(Base):
    __tablename__ = "wizard_academic_years"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False) # e.g. "Academic Year 2026"
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

class AcademicTermConfigDB(Base):
    __tablename__ = "wizard_academic_terms"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    academic_year_config_id = Column(String, ForeignKey("wizard_academic_years.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)

class AcademicSemesterConfigDB(Base):
    __tablename__ = "wizard_academic_semesters"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    academic_year_config_id = Column(String, ForeignKey("wizard_academic_years.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)

class AcademicSessionConfigDB(Base):
    __tablename__ = "wizard_academic_sessions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    academic_year_config_id = Column(String, ForeignKey("wizard_academic_years.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)

class AcademicHolidayConfigDB(Base):
    __tablename__ = "wizard_academic_holidays"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    academic_year_config_id = Column(String, ForeignKey("wizard_academic_years.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    holiday_date = Column(DateTime, nullable=False)
    description = Column(String, nullable=True)

class CampusConfigDB(Base):
    __tablename__ = "wizard_campuses"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    address = Column(String, nullable=False)
    contact_info = Column(String, nullable=True)

class BuildingConfigDB(Base):
    __tablename__ = "wizard_buildings"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    campus_config_id = Column(String, ForeignKey("wizard_campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)

class BlockConfigDB(Base):
    __tablename__ = "wizard_blocks"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    building_config_id = Column(String, ForeignKey("wizard_buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)

class FloorConfigDB(Base):
    __tablename__ = "wizard_floors"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    block_config_id = Column(String, ForeignKey("wizard_blocks.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    level = Column(Integer, nullable=False)

class RoomLocationConfigDB(Base):
    __tablename__ = "wizard_rooms"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    floor_config_id = Column(String, ForeignKey("wizard_floors.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    capacity = Column(Integer, nullable=True)

class ClassConfigDB(Base):
    __tablename__ = "wizard_classes"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    campus_config_id = Column(String, ForeignKey("wizard_campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False) # e.g. Grade 1

class SectionConfigDB(Base):
    __tablename__ = "wizard_sections"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    class_config_id = Column(String, ForeignKey("wizard_classes.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False) # e.g. Section A (Unique within ClassConfigDB)
    capacity = Column(Integer, default=30, nullable=False)

class SubjectConfigDB(Base):
    __tablename__ = "wizard_subjects"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    code = Column(String, nullable=False)
    description = Column(String, nullable=True)
    is_elective = Column(Boolean, default=False, nullable=False)

class SubjectGroupConfigDB(Base):
    __tablename__ = "wizard_subject_groups"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False) # e.g. "Science Group"

class SubjectGroupMappingConfigDB(Base):
    __tablename__ = "wizard_subject_group_mappings"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    group_config_id = Column(String, ForeignKey("wizard_subject_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_config_id = Column(String, ForeignKey("wizard_subjects.id", ondelete="CASCADE"), nullable=False, index=True)

class PrincipalConfigDB(Base):
    __tablename__ = "wizard_principals"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    password = Column(String, nullable=False)
    invitation_sent = Column(Boolean, default=False, nullable=False)

class TeacherConfigDB(Base):
    __tablename__ = "wizard_teachers"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    department = Column(String, nullable=False)
    designation = Column(String, nullable=False)
    is_invited = Column(Boolean, default=False, nullable=False)

class StudentConfigDB(Base):
    __tablename__ = "wizard_students"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    gender = Column(String, nullable=False)
    class_name = Column(String, nullable=False)
    section_name = Column(String, nullable=False)
    admission_number = Column(String, nullable=True)
    roll_number = Column(String, nullable=True)
    student_code = Column(String, nullable=True)

class ParentConfigDB(Base):
    __tablename__ = "wizard_parents"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    student_config_id = Column(String, ForeignKey("wizard_students.id", ondelete="CASCADE"), nullable=False, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    relationship_type = Column(String, nullable=False) # FATHER, MOTHER, GUARDIAN
    phone = Column(String, nullable=False)
    email = Column(String, nullable=False)
    is_primary = Column(Boolean, default=False, nullable=False)

class FeeCategoryConfigDB(Base):
    __tablename__ = "wizard_fee_categories"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)

class FeePlanConfigDB(Base):
    __tablename__ = "wizard_fee_plans"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("onboarding_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)

class FeePlanItemConfigDB(Base):
    __tablename__ = "wizard_fee_plan_items"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    fee_plan_config_id = Column(String, ForeignKey("wizard_fee_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    fee_category_config_id = Column(String, ForeignKey("wizard_fee_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    due_date = Column(DateTime, nullable=False)


class BulkImportJobDB(Base):
    __tablename__ = "bulk_import_jobs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    file_hash = Column(String(64), nullable=False)
    file_name = Column(String, nullable=False)
    entity_type = Column(String, nullable=False) # e.g. student, staff, academics
    status = Column(String, nullable=False, default="PENDING") # PENDING, RUNNING, COMPLETED, FAILED, CANCELLED
    total_rows = Column(Integer, default=0, nullable=False)
    processed_rows = Column(Integer, default=0, nullable=False)
    error_count = Column(Integer, default=0, nullable=False)
    warning_count = Column(Integer, default=0, nullable=False)
    duration_ms = Column(Integer, nullable=True)
    template_version = Column(String, default="v1", nullable=False)
    import_mode = Column(String, default="APPEND", nullable=False) # APPEND, MERGE, UPSERT, SKIP
    created_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), onupdate=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class BulkImportErrorDB(Base):
    __tablename__ = "bulk_import_errors"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    job_id = Column(String, ForeignKey("bulk_import_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    row_index = Column(Integer, nullable=False)
    row_identifier = Column(String, nullable=True)
    column_name = Column(String, nullable=True)
    invalid_value = Column(String, nullable=True)
    error_message = Column(String, nullable=False)
    suggested_fix = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class BulkImportProfileDB(Base):
    __tablename__ = "bulk_import_profiles"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False) # e.g. CBSE, ICSE, custom
    entity_type = Column(String, nullable=False) # e.g. student, staff
    column_mappings = Column(JSON, nullable=False) # dict of file_column -> db_field
    default_values = Column(JSON, nullable=True) # dict of db_field -> value
    validation_rules = Column(JSON, nullable=True) # dict of validation rules
    created_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), onupdate=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
