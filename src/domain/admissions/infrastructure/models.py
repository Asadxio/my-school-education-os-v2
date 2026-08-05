from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Enum, Boolean, Float, Numeric, Text
from sqlalchemy.orm import relationship as sa_relationship
from src.shared.events.outbox import Base, BaseEntity
from src.shared.domain.enums import AdmissionStatus, DocumentType, VerificationStatus

# 1. AdmissionCycleDB
class AdmissionCycleDB(BaseEntity):
    __tablename__ = "admission_cycles"
    name = Column(String(100), nullable=False)
    academic_year = Column(String(20), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)

# 2. AdmissionRoundDB
class AdmissionRoundDB(BaseEntity):
    __tablename__ = "admission_rounds"
    cycle_id = Column(String(36), ForeignKey("admission_cycles.id"))
    round_number = Column(Integer, nullable=False)
    name = Column(String(50), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)

# 3. AdmissionFormDB
class AdmissionFormDB(BaseEntity):
    __tablename__ = "admission_forms"
    cycle_id = Column(String(36), ForeignKey("admission_cycles.id"))
    version = Column(Integer, default=1)
    name = Column(String(100), nullable=False)
    is_published = Column(Boolean, default=False)
    
    fields = sa_relationship("AdmissionFormFieldDB", back_populates="form", cascade="all, delete-orphan")

# 4. AdmissionFormFieldDB
class AdmissionFormFieldDB(BaseEntity):
    __tablename__ = "admission_form_fields"
    form_id = Column(String(36), ForeignKey("admission_forms.id"))
    field_key = Column(String(100), nullable=False)
    field_label = Column(String(150), nullable=False)
    field_type = Column(String(50), nullable=False) # TEXT, SELECT, CHECKBOX
    is_mandatory = Column(Boolean, default=True)
    
    form = sa_relationship("AdmissionFormDB", back_populates="fields")
    rules = sa_relationship("AdmissionFormRuleDB", back_populates="field", cascade="all, delete-orphan")

# 5. AdmissionFormRuleDB
class AdmissionFormRuleDB(BaseEntity):
    __tablename__ = "admission_form_rules"
    field_id = Column(String(36), ForeignKey("admission_form_fields.id"))
    rule_type = Column(String(50), nullable=False) # e.g. VISIBILITY, VALIDATION
    condition_expression = Column(String(255), nullable=False)
    
    field = sa_relationship("AdmissionFormFieldDB", back_populates="rules")

# 6. ApplicantDB
class ApplicantDB(BaseEntity):
    __tablename__ = "admissions_applicants"
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    date_of_birth = Column(DateTime, nullable=True)
    gender = Column(String(20), nullable=True)
    government_id = Column(String(50), nullable=True)
    nationality = Column(String(50), nullable=True)
    
    # Restored columns for backward compatibility
    target_grade = Column(String(50), nullable=True)
    status = Column(Enum(AdmissionStatus), nullable=False, default=AdmissionStatus.DRAFT)
    
    previous_schools = sa_relationship("PreviousSchoolDB", back_populates="applicant", cascade="all, delete-orphan")
    applications = sa_relationship("AdmissionApplicationDB", back_populates="applicant", cascade="all, delete-orphan")
    guardians = sa_relationship("ApplicantGuardianMappingDB", back_populates="applicant", cascade="all, delete-orphan")
    emergency_contacts = sa_relationship("ApplicantEmergencyContactDB", back_populates="applicant", cascade="all, delete-orphan")
    medical_profile = sa_relationship("ApplicantMedicalProfileDB", back_populates="applicant", uselist=False, cascade="all, delete-orphan")
    custom_fields = sa_relationship("ApplicantCustomFieldDB", back_populates="applicant", cascade="all, delete-orphan")
    tags = sa_relationship("ApplicantTagDB", back_populates="applicant", cascade="all, delete-orphan")
    timeline = sa_relationship("ApplicantTimelineDB", back_populates="applicant", cascade="all, delete-orphan")
    audits = sa_relationship("ApplicantAuditDB", back_populates="applicant", cascade="all, delete-orphan")
    transfers = sa_relationship("TransferHistoryDB", back_populates="applicant", cascade="all, delete-orphan")

# 7. PreviousSchoolDB
class PreviousSchoolDB(BaseEntity):
    __tablename__ = "applicant_previous_schools"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    school_name = Column(String(150), nullable=False)
    last_grade = Column(String(20), nullable=True)
    gpa_or_marks = Column(String(20), nullable=True)
    tc_number = Column(String(50), nullable=True)
    
    applicant = sa_relationship("ApplicantDB", back_populates="previous_schools")

# 8. AdmissionApplicationDB
class AdmissionApplicationDB(BaseEntity):
    __tablename__ = "admissions_applications"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    round_id = Column(String(36), ForeignKey("admission_rounds.id"), nullable=True)
    target_grade = Column(String(20), nullable=False)
    status = Column(Enum(AdmissionStatus), nullable=False, default=AdmissionStatus.DRAFT)
    offline_application = Column(Boolean, default=False)
    is_transfer_admission = Column(Boolean, default=False)
    category_id = Column(String(36), ForeignKey("admission_categories.id"), nullable=True)
    
    applicant = sa_relationship("ApplicantDB", back_populates="applications")
    status_history = sa_relationship("ApplicationStatusHistoryDB", back_populates="application", cascade="all, delete-orphan")
    approval_requests = sa_relationship("ApprovalRequestDB", back_populates="application", cascade="all, delete-orphan")
    interviews = sa_relationship("InterviewDB", back_populates="application", cascade="all, delete-orphan")
    documents = sa_relationship("SubmittedDocumentDB", back_populates="application", cascade="all, delete-orphan")
    seat_allocation = sa_relationship("SeatAllocationDB", back_populates="application", uselist=False, cascade="all, delete-orphan")
    offer = sa_relationship("AdmissionOfferDB", back_populates="application", uselist=False, cascade="all, delete-orphan")
    fee_deposits = sa_relationship("FeeDepositDB", back_populates="application", cascade="all, delete-orphan")
    scholarships = sa_relationship("ScholarshipEligibilityDB", back_populates="application", cascade="all, delete-orphan")
    decision = sa_relationship("AdmissionDecisionDB", back_populates="application", uselist=False, cascade="all, delete-orphan")
    waiting_list = sa_relationship("WaitingListDB", back_populates="application", uselist=False, cascade="all, delete-orphan")

# 9. AdmissionCategoryDB
class AdmissionCategoryDB(BaseEntity):
    __tablename__ = "admission_categories"
    name = Column(String(50), nullable=False)

# 10. ReservationCategoryDB
class ReservationCategoryDB(BaseEntity):
    __tablename__ = "reservation_categories"
    name = Column(String(50), nullable=False)
    percentage = Column(Numeric(5, 2), nullable=True)

# 11. ApplicationStatusHistoryDB
class ApplicationStatusHistoryDB(BaseEntity):
    __tablename__ = "application_status_history"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"))
    state_from = Column(String(50), nullable=False)
    state_to = Column(String(50), nullable=False)
    changed_by = Column(String(36), nullable=False)
    remarks = Column(String(255), nullable=True)
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="status_history")

# 12. ApprovalWorkflowDB
class ApprovalWorkflowDB(BaseEntity):
    __tablename__ = "approval_workflows"
    name = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    
    steps = sa_relationship("WorkflowStepDB", back_populates="workflow", cascade="all, delete-orphan")

# 13. WorkflowStepDB
class WorkflowStepDB(BaseEntity):
    __tablename__ = "workflow_steps"
    workflow_id = Column(String(36), ForeignKey("approval_workflows.id"))
    step_number = Column(Integer, nullable=False)
    approver_role = Column(String(50), nullable=False)
    sla_hours = Column(Integer, default=24)
    
    workflow = sa_relationship("ApprovalWorkflowDB", back_populates="steps")

# 14. ApprovalRequestDB
class ApprovalRequestDB(BaseEntity):
    __tablename__ = "approval_requests"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"))
    step_id = Column(String(36), ForeignKey("workflow_steps.id"))
    status = Column(String(50), default="PENDING") # PENDING, APPROVED, REJECTED
    assigned_approver = Column(String(36), nullable=True)
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="approval_requests")
    escalations = sa_relationship("ApprovalEscalationDB", back_populates="request", cascade="all, delete-orphan")

# 15. ApprovalEscalationDB
class ApprovalEscalationDB(BaseEntity):
    __tablename__ = "approval_escalations"
    request_id = Column(String(36), ForeignKey("approval_requests.id"))
    escalated_to = Column(String(36), nullable=False)
    escalated_at = Column(DateTime, nullable=False)
    status = Column(String(50), default="ACTIVE")
    
    request = sa_relationship("ApprovalRequestDB", back_populates="escalations")

# 16. InterviewPanelDB
class InterviewPanelDB(BaseEntity):
    __tablename__ = "interview_panels"
    name = Column(String(100), nullable=False)
    
    members = sa_relationship("InterviewPanelMemberDB", back_populates="panel", cascade="all, delete-orphan")
    interviews = sa_relationship("InterviewDB", back_populates="panel")

# 17. InterviewPanelMemberDB
class InterviewPanelMemberDB(BaseEntity):
    __tablename__ = "interview_panel_members"
    panel_id = Column(String(36), ForeignKey("interview_panels.id"))
    member_user_id = Column(String(36), nullable=False)
    
    panel = sa_relationship("InterviewPanelDB", back_populates="members")

# 18. InterviewDB
class InterviewDB(BaseEntity):
    __tablename__ = "interviews"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"))
    panel_id = Column(String(36), ForeignKey("interview_panels.id"), nullable=True)
    scheduled_at = Column(DateTime, nullable=False)
    status = Column(String(50), default="SCHEDULED")
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="interviews")
    panel = sa_relationship("InterviewPanelDB", back_populates="interviews")
    scores = sa_relationship("InterviewScoreDB", back_populates="interview", cascade="all, delete-orphan")

# 19. InterviewScoreDB
class InterviewScoreDB(BaseEntity):
    __tablename__ = "interview_scores"
    interview_id = Column(String(36), ForeignKey("interviews.id"))
    interviewer_id = Column(String(36), nullable=False)
    academic_score = Column(Float, nullable=False)
    behavioral_score = Column(Float, nullable=False)
    remarks = Column(String(255), nullable=True)
    
    interview = sa_relationship("InterviewDB", back_populates="scores")

# 20. MeritListDB
class MeritListDB(BaseEntity):
    __tablename__ = "merit_lists"
    cycle_id = Column(String(36), ForeignKey("admission_cycles.id"))
    name = Column(String(100), nullable=False)
    published_at = Column(DateTime, nullable=True)

# 21. WaitingListDB
class WaitingListDB(BaseEntity):
    __tablename__ = "waiting_lists"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"), unique=True)
    rank = Column(Integer, nullable=False)
    status = Column(String(50), default="ACTIVE")
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="waiting_list")

# 22. RequiredDocumentDB
class RequiredDocumentDB(BaseEntity):
    __tablename__ = "required_documents"
    cycle_id = Column(String(36), ForeignKey("admission_cycles.id"))
    document_name = Column(String(100), nullable=False)
    is_mandatory = Column(Boolean, default=True)

# 23. SubmittedDocumentDB
class SubmittedDocumentDB(BaseEntity):
    __tablename__ = "submitted_documents"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"))
    document_name = Column(String(100), nullable=False)
    storage_key = Column(String(255), nullable=False)
    verification_status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING)
    rejection_reason = Column(String(255), nullable=True)
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="documents")

# 24. VerificationChecklistDB
class VerificationChecklistDB(BaseEntity):
    __tablename__ = "verification_checklists"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"))
    checker_id = Column(String(36), nullable=False)
    notes = Column(String(255), nullable=True)

# 25. SeatMatrixDB
class SeatMatrixDB(BaseEntity):
    __tablename__ = "seat_matrices"
    cycle_id = Column(String(36), ForeignKey("admission_cycles.id"))
    campus_id = Column(String(36), nullable=False)
    grade = Column(String(20), nullable=False)
    total_capacity = Column(Integer, nullable=False)
    reserved_count = Column(Integer, default=0)
    filled_count = Column(Integer, default=0)
    blocked_count = Column(Integer, default=0)
    released_count = Column(Integer, default=0)
    
    allocations = sa_relationship("SeatAllocationDB", back_populates="matrix", cascade="all, delete-orphan")

# 26. SeatAllocationDB
class SeatAllocationDB(BaseEntity):
    __tablename__ = "seat_allocations"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"), unique=True)
    matrix_id = Column(String(36), ForeignKey("seat_matrices.id"))
    allocated_seat_number = Column(String(50), nullable=False)
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="seat_allocation")
    matrix = sa_relationship("SeatMatrixDB", back_populates="allocations")

# 27. AdmissionOfferDB
class AdmissionOfferDB(BaseEntity):
    __tablename__ = "admission_offers"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"), unique=True)
    offer_letter_key = Column(String(255), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    status = Column(String(50), default="OFFERED") # OFFERED, ACCEPTED, REJECTED, EXPIRED
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="offer")
    acceptance = sa_relationship("OfferAcceptanceDB", back_populates="offer", uselist=False, cascade="all, delete-orphan")

# 28. OfferAcceptanceDB
class OfferAcceptanceDB(BaseEntity):
    __tablename__ = "offer_acceptances"
    offer_id = Column(String(36), ForeignKey("admission_offers.id"), unique=True)
    accepted_at = Column(DateTime, nullable=False)
    signature_key = Column(String(255), nullable=True)
    
    offer = sa_relationship("AdmissionOfferDB", back_populates="acceptance")

# 29. FeeDepositDB
class FeeDepositDB(BaseEntity):
    __tablename__ = "fee_deposits"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"))
    invoice_id = Column(String(36), nullable=True)
    amount_paid = Column(Numeric(10, 2), nullable=False)
    payment_reference = Column(String(100), nullable=False)
    is_confirmed = Column(Boolean, default=False)
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="fee_deposits")

# 30. ScholarshipEligibilityDB
class ScholarshipEligibilityDB(BaseEntity):
    __tablename__ = "scholarship_eligibilities"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"))
    scholarship_name = Column(String(100), nullable=False)
    percentage_waiver = Column(Numeric(5, 2), nullable=False)
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="scholarships")

# 31. ApplicantGuardianMappingDB
class ApplicantGuardianMappingDB(BaseEntity):
    __tablename__ = "applicant_guardian_mappings"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    relationship = Column(String(50), nullable=False)
    phone = Column(String(50), nullable=False)
    email = Column(String(255), nullable=True)
    
    applicant = sa_relationship("ApplicantDB", back_populates="guardians")

# 32. ApplicantEmergencyContactDB
class ApplicantEmergencyContactDB(BaseEntity):
    __tablename__ = "applicant_emergency_contacts"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    name = Column(String(100), nullable=False)
    relationship = Column(String(50), nullable=False)
    phone = Column(String(50), nullable=False)
    
    applicant = sa_relationship("ApplicantDB", back_populates="emergency_contacts")

# 33. ApplicantMedicalProfileDB
class ApplicantMedicalProfileDB(BaseEntity):
    __tablename__ = "applicant_medical_profiles"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"), unique=True)
    blood_group = Column(String(10), nullable=True)
    allergies = Column(String(255), nullable=True)
    medical_conditions = Column(String(255), nullable=True)
    
    applicant = sa_relationship("ApplicantDB", back_populates="medical_profile")

# 34. ApplicantCustomFieldDB
class ApplicantCustomFieldDB(BaseEntity):
    __tablename__ = "applicant_custom_fields"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    field_key = Column(String(100), nullable=False)
    field_value = Column(String(255), nullable=True)
    
    applicant = sa_relationship("ApplicantDB", back_populates="custom_fields")

# 35. ApplicantTagDB
class ApplicantTagDB(BaseEntity):
    __tablename__ = "applicant_tags"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    tag_name = Column(String(50), nullable=False)
    
    applicant = sa_relationship("ApplicantDB", back_populates="tags")

# 36. ApplicantTimelineDB
class ApplicantTimelineDB(BaseEntity):
    __tablename__ = "applicant_timeline"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    activity_type = Column(String(100), nullable=False)
    description = Column(String(255), nullable=False)
    
    applicant = sa_relationship("ApplicantDB", back_populates="timeline")

# 37. ApplicantAuditDB
class ApplicantAuditDB(BaseEntity):
    __tablename__ = "applicant_audits"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    action = Column(String(100), nullable=False)
    performed_by = Column(String(36), nullable=False)
    changes = Column(String, nullable=True)
    
    applicant = sa_relationship("ApplicantDB", back_populates="audits")

# 38. AdmissionDecisionDB
class AdmissionDecisionDB(BaseEntity):
    __tablename__ = "admission_decisions"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"), unique=True)
    decision = Column(String(50), nullable=False)
    decided_by = Column(String(36), nullable=False)
    notes = Column(String(255), nullable=True)
    
    application = sa_relationship("AdmissionApplicationDB", back_populates="decision")

# 39. TransferHistoryDB
class TransferHistoryDB(BaseEntity):
    __tablename__ = "transfer_histories"
    applicant_id = Column(String(36), ForeignKey("admissions_applicants.id"))
    origin_school = Column(String(150), nullable=False)
    transfer_reason = Column(String(255), nullable=True)
    
    applicant = sa_relationship("ApplicantDB", back_populates="transfers")

# 40. ReservationQuotaDB
class ReservationQuotaDB(BaseEntity):
    __tablename__ = "reservation_quotas"
    cycle_id = Column(String(36), ForeignKey("admission_cycles.id"))
    category_id = Column(String(36), ForeignKey("reservation_categories.id"))
    allocated_seats = Column(Integer, nullable=False)

# 41. MeritFormulaDB
class MeritFormulaDB(BaseEntity):
    __tablename__ = "merit_formulas"
    cycle_id = Column(String(36), ForeignKey("admission_cycles.id"))
    version = Column(Integer, default=1)
    academic_weight = Column(Float, nullable=False)
    interview_weight = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True)

# 42. CommunicationLogDB
class CommunicationLogDB(BaseEntity):
    __tablename__ = "admissions_communication_logs"
    application_id = Column(String(36), ForeignKey("admissions_applications.id"))
    channel = Column(String(20), nullable=False)
    recipient = Column(String(150), nullable=False)
    subject = Column(String(150), nullable=True)
    content = Column(Text, nullable=False)
    sent_at = Column(DateTime, nullable=False)

# Backward Compatibility Alias
AdmissionDocumentDB = SubmittedDocumentDB
