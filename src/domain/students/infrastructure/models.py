from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Boolean, Numeric, Enum, Text
from sqlalchemy.orm import relationship as sa_relationship
from src.shared.events.outbox import Base, BaseEntity
from src.shared.domain.enums import (
    StudentStatus, Gender, DocumentType, VerificationStatus, 
    GuardianRelationship, BloodGroup
)
from datetime import datetime

# 1. StudentDB
class StudentDB(BaseEntity):
    __tablename__ = "students_enrollment"
    user_id = Column(String(36), index=True, nullable=True)
    admission_number = Column(String(50), unique=True, nullable=True)
    roll_number = Column(String(50), nullable=True)
    registration_number = Column(String(50), unique=True, nullable=True)
    rfid_card_id = Column(String(50), unique=True, nullable=True)
    barcode_id = Column(String(50), unique=True, nullable=True)
    qr_code_id = Column(String(50), unique=True, nullable=True)
    biometric_id = Column(String(50), unique=True, nullable=True)
    face_recognition_id = Column(String(100), nullable=True)
    government_id = Column(String(50), nullable=True)
    passport_number = Column(String(50), nullable=True)
    visa_number = Column(String(50), nullable=True)
    aadhaar_number = Column(String(50), nullable=True)
    photo_key = Column(String(255), nullable=True)
    signature_key = Column(String(255), nullable=True)
    applicant_id = Column(String(36), nullable=True)
    application_id = Column(String(36), nullable=True)
    program_name = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    gender = Column(Enum(Gender), nullable=True)
    category = Column(String(50), nullable=True)
    religion = Column(String(50), nullable=True)
    nationality = Column(String(50), nullable=True)
    phone = Column(String(50), nullable=True)
    house = Column(String(50), nullable=True)
    section_id = Column(String(36), ForeignKey("academics_sections.id"), nullable=True, index=True)
    status = Column(Enum(StudentStatus), nullable=True, default=StudentStatus.ACTIVE)
    
    documents = sa_relationship("StudentDocumentDB", back_populates="student", cascade="all, delete-orphan")
    guardians = sa_relationship("GuardianStudentDB", back_populates="student", cascade="all, delete-orphan")
    siblings = sa_relationship("StudentSiblingDB", foreign_keys="StudentSiblingDB.student_id", cascade="all, delete-orphan")
    medical_record = sa_relationship("StudentMedicalRecordDB", back_populates="student", uselist=False, cascade="all, delete-orphan")
    emergency_contacts = sa_relationship("StudentEmergencyContactDB", back_populates="student", cascade="all, delete-orphan")
    addresses = sa_relationship("StudentAddressDB", back_populates="student", cascade="all, delete-orphan")
    academic_years = sa_relationship("StudentAcademicYearDB", back_populates="student", cascade="all, delete-orphan")
    section_history = sa_relationship("StudentSectionHistoryDB", back_populates="student", cascade="all, delete-orphan")
    program_enrollments = sa_relationship("ProgramEnrollmentDB", back_populates="student", cascade="all, delete-orphan")
    advisor_assignments = sa_relationship("AdvisorAssignmentDB", back_populates="student", cascade="all, delete-orphan")
    promotions = sa_relationship("StudentPromotionHistoryDB", back_populates="student", cascade="all, delete-orphan")
    transfers = sa_relationship("StudentTransferDB", back_populates="student", cascade="all, delete-orphan")
    extracurriculars = sa_relationship("StudentExtracurricularDB", back_populates="student", cascade="all, delete-orphan")
    timeline = sa_relationship("StudentTimelineDB", back_populates="student", cascade="all, delete-orphan")
    discipline_logs = sa_relationship("StudentDisciplineDB", back_populates="student", cascade="all, delete-orphan")

# 2. StudentDocumentDB
class StudentDocumentDB(BaseEntity):
    __tablename__ = "student_documents"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    document_type = Column(Enum(DocumentType))
    storage_key = Column(String(255))
    mime_type = Column(String(100), nullable=True)
    size = Column(Integer, nullable=True)
    checksum = Column(String(100), nullable=True)
    status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING)
    
    student = sa_relationship("StudentDB", back_populates="documents")

# 3. GuardianDB
class GuardianDB(BaseEntity):
    __tablename__ = "guardians"
    user_id = Column(String(36), index=True, nullable=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    occupation = Column(String(100), nullable=True)
    
    contacts = sa_relationship("GuardianContactDB", back_populates="guardian", cascade="all, delete-orphan")
    addresses = sa_relationship("GuardianAddressDB", back_populates="guardian", cascade="all, delete-orphan")
    students = sa_relationship("GuardianStudentDB", back_populates="guardian", cascade="all, delete-orphan")

# 4. GuardianContactDB
class GuardianContactDB(BaseEntity):
    __tablename__ = "guardian_contacts"
    guardian_id = Column(String(36), ForeignKey("guardians.id"), index=True)
    phone = Column(String(50))
    email = Column(String(255))
    
    guardian = sa_relationship("GuardianDB", back_populates="contacts")

# 5. GuardianAddressDB
class GuardianAddressDB(BaseEntity):
    __tablename__ = "guardian_addresses"
    guardian_id = Column(String(36), ForeignKey("guardians.id"), index=True)
    address_line1 = Column(String(255))
    city = Column(String(100))
    zip_code = Column(String(20))
    
    guardian = sa_relationship("GuardianDB", back_populates="addresses")

# 6. GuardianStudentDB
class GuardianStudentDB(BaseEntity):
    __tablename__ = "guardian_students"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    guardian_id = Column(String(36), ForeignKey("guardians.id"), index=True)
    relationship_type = Column('relationship', Enum(GuardianRelationship))
    is_primary = Column(Boolean, default=False)
    pickup_authorized = Column(Boolean, default=True)
    emergency_priority = Column(Integer, default=1)
    legal_custody = Column(Boolean, default=False)
    financial_responsibility = Column(Boolean, default=False)
    medical_authority = Column(Boolean, default=False)
    
    student = sa_relationship("StudentDB", back_populates="guardians")
    guardian = sa_relationship("GuardianDB", back_populates="students")

# 7. StudentSiblingDB
class StudentSiblingDB(BaseEntity):
    __tablename__ = "student_siblings"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    sibling_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)

# 8. StudentMedicalRecordDB
class StudentMedicalRecordDB(BaseEntity):
    __tablename__ = "student_medical_records"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    blood_group = Column(Enum(BloodGroup))
    medical_history_notes = Column(Text, nullable=True)
    
    # Extended fields
    insurance_policy_number = Column(String(100), nullable=True)
    insurance_provider = Column(String(100), nullable=True)
    primary_doctor_name = Column(String(100), nullable=True)
    primary_doctor_phone = Column(String(50), nullable=True)
    disability_details = Column(String(255), nullable=True)
    special_needs_details = Column(String(255), nullable=True)
    medication_details = Column(String(255), nullable=True)
    
    student = sa_relationship("StudentDB", back_populates="medical_record")
    vaccinations = sa_relationship("StudentVaccinationDB", back_populates="medical_record", cascade="all, delete-orphan")
    allergies = sa_relationship("StudentAllergyDB", back_populates="medical_record", cascade="all, delete-orphan")

# 9. StudentVaccinationDB
class StudentVaccinationDB(BaseEntity):
    __tablename__ = "student_vaccinations"
    medical_record_id = Column(String(36), ForeignKey("student_medical_records.id"), index=True)
    vaccine_name = Column(String(100))
    date_administered = Column(DateTime)
    
    medical_record = sa_relationship("StudentMedicalRecordDB", back_populates="vaccinations")

# 10. StudentAllergyDB
class StudentAllergyDB(BaseEntity):
    __tablename__ = "student_allergies"
    medical_record_id = Column(String(36), ForeignKey("student_medical_records.id"), index=True)
    allergen = Column(String(100))
    severity = Column(String(50))
    
    medical_record = sa_relationship("StudentMedicalRecordDB", back_populates="allergies")

# 11. StudentEmergencyContactDB
class StudentEmergencyContactDB(BaseEntity):
    __tablename__ = "student_emergency_contacts"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    name = Column(String(100))
    relationship_type = Column('relationship', String(50))
    phone = Column(String(50))
    
    student = sa_relationship("StudentDB", back_populates="emergency_contacts")

# 12. StudentAddressDB
class StudentAddressDB(BaseEntity):
    __tablename__ = "student_addresses"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    address_type = Column(String(20), nullable=False) # PERMANENT, CURRENT, MAILING, HOSTEL, EMERGENCY
    address_line1 = Column(String(255), nullable=False)
    village = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    state = Column(String(100), nullable=False)
    country = Column(String(100), nullable=False, default="India")
    postal_code = Column(String(20), nullable=False)
    gps_lat = Column(Numeric(9, 6), nullable=True)
    gps_lng = Column(Numeric(9, 6), nullable=True)
    
    student = sa_relationship("StudentDB", back_populates="addresses")

# 13. StudentAcademicYearDB
class StudentAcademicYearDB(BaseEntity):
    __tablename__ = "student_academic_years"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    academic_year = Column(String(20), nullable=False)
    is_current = Column(Boolean, default=True)
    
    student = sa_relationship("StudentDB", back_populates="academic_years")

# 14. StudentSectionHistoryDB
class StudentSectionHistoryDB(BaseEntity):
    __tablename__ = "student_section_history"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    section_id = Column(String(36), ForeignKey("academics_sections.id"), nullable=False)
    assigned_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    student = sa_relationship("StudentDB", back_populates="section_history")

# 15. ProgramEnrollmentDB
class ProgramEnrollmentDB(BaseEntity):
    __tablename__ = "student_program_enrollments"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    program_name = Column(String(100), nullable=False)
    enrolled_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    student = sa_relationship("StudentDB", back_populates="program_enrollments")

# 16. AdvisorAssignmentDB
class AdvisorAssignmentDB(BaseEntity):
    __tablename__ = "student_advisor_assignments"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    advisor_id = Column(String(36), nullable=False)
    assigned_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    student = sa_relationship("StudentDB", back_populates="advisor_assignments")

# 17. StudentPromotionHistoryDB
class StudentPromotionHistoryDB(BaseEntity):
    __tablename__ = "student_promotion_history"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    from_section_id = Column(String(36), ForeignKey("academics_sections.id"), nullable=True)
    to_section_id = Column(String(36), ForeignKey("academics_sections.id"), nullable=False)
    academic_year = Column(String(20), nullable=False)
    promoted_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    promoted_by = Column(String(36), nullable=False)
    rule_applied = Column(String(100), nullable=True)
    is_rolled_back = Column(Boolean, default=False)
    
    student = sa_relationship("StudentDB", back_populates="promotions")

# 18. StudentTransferDB
class StudentTransferDB(BaseEntity):
    __tablename__ = "student_transfers"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    transfer_type = Column(String(20), nullable=False) # INTERNAL, CAMPUS, SCHOOL
    from_campus_id = Column(String(36), nullable=True)
    to_campus_id = Column(String(36), nullable=True)
    transfer_date = Column(DateTime, nullable=False)
    reason = Column(String(255), nullable=True)
    approved_by = Column(String(36), nullable=False)
    tc_issued = Column(Boolean, default=False)
    tc_number = Column(String(50), nullable=True)
    
    student = sa_relationship("StudentDB", back_populates="transfers")

# 19. StudentExtracurricularDB
class StudentExtracurricularDB(BaseEntity):
    __tablename__ = "student_extracurriculars"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    category = Column(String(20), nullable=False) # HOUSE, CLUB, SPORTS, MUSIC, DANCE, NCC, SCOUTS
    name = Column(String(100), nullable=False)
    role = Column(String(50), nullable=False, default="MEMBER") # CAPTAIN, VICE_CAPTAIN, MEMBER
    
    student = sa_relationship("StudentDB", back_populates="extracurriculars")

# 20. StudentTimelineDB
class StudentTimelineDB(BaseEntity):
    __tablename__ = "student_timeline"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    event_type = Column(String(50), nullable=False) # ADMISSION, PROMOTION, TRANSFER, ATTENDANCE, FEE, EXAM, MEDICAL, DISCIPLINE, parent_meeting
    title = Column(String(150), nullable=False)
    description = Column(String(255), nullable=False)
    recorded_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    recorded_by = Column(String(36), nullable=False)
    
    student = sa_relationship("StudentDB", back_populates="timeline")

# 21. StudentDisciplineDB
class StudentDisciplineDB(BaseEntity):
    __tablename__ = "student_discipline_logs"
    student_id = Column(String(36), ForeignKey("students_enrollment.id"), index=True)
    action_type = Column(String(20), nullable=False) # WARNING, SUSPENSION, EXPULSION, NOTE
    behavior_points = Column(Integer, default=0)
    remarks = Column(String(255), nullable=False)
    recorded_by = Column(String(36), nullable=False)
    recorded_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    student = sa_relationship("StudentDB", back_populates="discipline_logs")

GuardianStudentRelationDB = GuardianStudentDB

