import os
import re

enums_py_content = """from enum import Enum

class AdmissionStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"

class StudentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    GRADUATED = "GRADUATED"
    SUSPENDED = "SUSPENDED"

class Gender(str, Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"
    OTHER = "OTHER"

class GuardianRelationship(str, Enum):
    FATHER = "FATHER"
    MOTHER = "MOTHER"
    GUARDIAN = "GUARDIAN"
    OTHER = "OTHER"

class DocumentType(str, Enum):
    BIRTH_CERTIFICATE = "BIRTH_CERTIFICATE"
    PREVIOUS_REPORT_CARD = "PREVIOUS_REPORT_CARD"
    MEDICAL_RECORD = "MEDICAL_RECORD"
    PROOF_OF_ADDRESS = "PROOF_OF_ADDRESS"
    OTHER = "OTHER"

class VerificationStatus(str, Enum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"

class FeeCategoryType(str, Enum):
    TUITION = "TUITION"
    TRANSPORT = "TRANSPORT"
    LIBRARY = "LIBRARY"
    LAB = "LAB"
    OTHER = "OTHER"

class BloodGroup(str, Enum):
    A_POS = "A+"
    A_NEG = "A-"
    B_POS = "B+"
    B_NEG = "B-"
    O_POS = "O+"
    O_NEG = "O-"
    AB_POS = "AB+"
    AB_NEG = "AB-"

class MedicalStatus(str, Enum):
    FIT = "FIT"
    ATTENTION_REQUIRED = "ATTENTION_REQUIRED"
    CRITICAL = "CRITICAL"
"""

os.makedirs("src/shared/domain", exist_ok=True)
with open("src/shared/domain/enums.py", "w") as f:
    f.write(enums_py_content)

student_models_content = """from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, ForeignKey, Boolean, Numeric, Date, Enum
from sqlalchemy.orm import relationship
from src.shared.events.outbox import BaseEntity
from src.shared.domain.enums import (
    StudentStatus, Gender, DocumentType, VerificationStatus, 
    GuardianRelationship, BloodGroup, MedicalStatus
)
import datetime

class StudentDB(BaseEntity):
    __tablename__ = "students_enrollment"
    user_id = Column(String, index=True, nullable=True)
    admission_number = Column(String, unique=True, nullable=True)
    roll_number = Column(String, nullable=True)
    applicant_id = Column(String, nullable=True)
    application_id = Column(String, nullable=True)
    program_name = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    gender = Column(Enum(Gender), nullable=True)
    category = Column(String, nullable=True)
    religion = Column(String, nullable=True)
    nationality = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    house = Column(String, nullable=True)
    section_id = Column(String, ForeignKey("academic_sections.id"), nullable=True)
    status = Column(Enum(StudentStatus), nullable=True, default=StudentStatus.ACTIVE)
    
    section = relationship("AcademicSectionDB")
    documents = relationship("StudentDocumentDB", back_populates="student", cascade="all, delete-orphan")
    guardians = relationship("GuardianStudentDB", back_populates="student", cascade="all, delete-orphan")
    siblings = relationship("StudentSiblingDB", foreign_keys="StudentSiblingDB.student_id", cascade="all, delete-orphan")
    medical_record = relationship("StudentMedicalRecordDB", back_populates="student", uselist=False, cascade="all, delete-orphan")
    emergency_contacts = relationship("StudentEmergencyContactDB", back_populates="student", cascade="all, delete-orphan")


class AcademicYearDB(BaseEntity):
    __tablename__ = "academic_years"
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    is_active = Column(Boolean, default=True)
    
    sessions = relationship("AcademicSessionDB", back_populates="academic_year", cascade="all, delete-orphan")


class AcademicSessionDB(BaseEntity):
    __tablename__ = "academic_sessions"
    academic_year_id = Column(String, ForeignKey("academic_years.id"))
    name = Column(String)
    
    academic_year = relationship("AcademicYearDB", back_populates="sessions")
    classes = relationship("AcademicClassDB", back_populates="session", cascade="all, delete-orphan")


class CampusDB(BaseEntity):
    __tablename__ = "campuses"
    name = Column(String)
    code = Column(String)
    
    classes = relationship("AcademicClassDB", back_populates="campus", cascade="all, delete-orphan")


class AcademicClassDB(BaseEntity):
    __tablename__ = "academic_classes"
    campus_id = Column(String, ForeignKey("campuses.id"))
    session_id = Column(String, ForeignKey("academic_sessions.id"))
    name = Column(String)
    capacity = Column(Integer, default=40)
    
    campus = relationship("CampusDB", back_populates="classes")
    session = relationship("AcademicSessionDB", back_populates="classes")
    sections = relationship("AcademicSectionDB", back_populates="academic_class", cascade="all, delete-orphan")
    subjects = relationship("ClassSubjectDB", back_populates="academic_class", cascade="all, delete-orphan")


class AcademicSectionDB(BaseEntity):
    __tablename__ = "academic_sections"
    class_id = Column(String, ForeignKey("academic_classes.id"))
    name = Column(String)
    class_teacher_id = Column(String, nullable=True)
    
    academic_class = relationship("AcademicClassDB", back_populates="sections")
    teacher_assignments = relationship("TeacherSubjectAssignmentDB", back_populates="section", cascade="all, delete-orphan")


class SubjectDB(BaseEntity):
    __tablename__ = "subjects"
    name = Column(String)
    code = Column(String)


class ClassSubjectDB(BaseEntity):
    __tablename__ = "class_subjects"
    class_id = Column(String, ForeignKey("academic_classes.id"))
    subject_id = Column(String, ForeignKey("subjects.id"))
    
    academic_class = relationship("AcademicClassDB", back_populates="subjects")
    subject = relationship("SubjectDB")


class TeacherSubjectAssignmentDB(BaseEntity):
    __tablename__ = "teacher_subject_assignments"
    section_id = Column(String, ForeignKey("academic_sections.id"))
    subject_id = Column(String, ForeignKey("subjects.id"))
    teacher_id = Column(String)
    
    section = relationship("AcademicSectionDB", back_populates="teacher_assignments")
    subject = relationship("SubjectDB")


class FeeCategoryDB(BaseEntity):
    __tablename__ = "fee_categories"
    name = Column(String)
    category_type = Column(String, nullable=True) # Could use FeeCategoryType enum if needed


class FeePlanDB(BaseEntity):
    __tablename__ = "fee_plans"
    name = Column(String)
    total_amount = Column(Numeric(10, 2))
    
    items = relationship("FeePlanItemDB", back_populates="fee_plan", cascade="all, delete-orphan")


class FeePlanItemDB(BaseEntity):
    __tablename__ = "fee_plan_items"
    fee_plan_id = Column(String, ForeignKey("fee_plans.id"))
    fee_category_id = Column(String, ForeignKey("fee_categories.id"))
    amount = Column(Numeric(10, 2))
    due_date = Column(DateTime)
    
    fee_plan = relationship("FeePlanDB", back_populates="items")
    fee_category = relationship("FeeCategoryDB")


class StudentDocumentDB(BaseEntity):
    __tablename__ = "student_documents"
    student_id = Column(String, ForeignKey("students_enrollment.id"))
    document_type = Column(Enum(DocumentType))
    storage_key = Column(String)
    mime_type = Column(String)
    size = Column(Integer)
    checksum = Column(String)
    status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING)
    
    student = relationship("StudentDB", back_populates="documents")


class GuardianDB(BaseEntity):
    __tablename__ = "guardians"
    user_id = Column(String, index=True, nullable=True)
    first_name = Column(String)
    last_name = Column(String)
    occupation = Column(String, nullable=True)
    
    contacts = relationship("GuardianContactDB", back_populates="guardian", cascade="all, delete-orphan")
    addresses = relationship("GuardianAddressDB", back_populates="guardian", cascade="all, delete-orphan")
    students = relationship("GuardianStudentDB", back_populates="guardian", cascade="all, delete-orphan")


class GuardianContactDB(BaseEntity):
    __tablename__ = "guardian_contacts"
    guardian_id = Column(String, ForeignKey("guardians.id"))
    phone = Column(String)
    email = Column(String)
    
    guardian = relationship("GuardianDB", back_populates="contacts")


class GuardianAddressDB(BaseEntity):
    __tablename__ = "guardian_addresses"
    guardian_id = Column(String, ForeignKey("guardians.id"))
    address_line1 = Column(String)
    city = Column(String)
    zip_code = Column(String)
    
    guardian = relationship("GuardianDB", back_populates="addresses")


class GuardianStudentDB(BaseEntity):
    __tablename__ = "guardian_students"
    student_id = Column(String, ForeignKey("students_enrollment.id"))
    guardian_id = Column(String, ForeignKey("guardians.id"))
    relationship = Column(Enum(GuardianRelationship))
    is_primary = Column(Boolean, default=False)
    
    student = relationship("StudentDB", back_populates="guardians")
    guardian = relationship("GuardianDB", back_populates="students")


class StudentSiblingDB(BaseEntity):
    __tablename__ = "student_siblings"
    student_id = Column(String, ForeignKey("students_enrollment.id"))
    sibling_id = Column(String, ForeignKey("students_enrollment.id"))


class StudentMedicalRecordDB(BaseEntity):
    __tablename__ = "student_medical_records"
    student_id = Column(String, ForeignKey("students_enrollment.id"))
    blood_group = Column(Enum(BloodGroup))
    medical_history_notes = Column(String, nullable=True)
    
    student = relationship("StudentDB", back_populates="medical_record")
    vaccinations = relationship("StudentVaccinationDB", back_populates="medical_record", cascade="all, delete-orphan")
    allergies = relationship("StudentAllergyDB", back_populates="medical_record", cascade="all, delete-orphan")


class StudentVaccinationDB(BaseEntity):
    __tablename__ = "student_vaccinations"
    medical_record_id = Column(String, ForeignKey("student_medical_records.id"))
    vaccine_name = Column(String)
    date_administered = Column(DateTime)
    
    medical_record = relationship("StudentMedicalRecordDB", back_populates="vaccinations")


class StudentAllergyDB(BaseEntity):
    __tablename__ = "student_allergies"
    medical_record_id = Column(String, ForeignKey("student_medical_records.id"))
    allergen = Column(String)
    severity = Column(String)
    
    medical_record = relationship("StudentMedicalRecordDB", back_populates="allergies")


class StudentEmergencyContactDB(BaseEntity):
    __tablename__ = "student_emergency_contacts"
    student_id = Column(String, ForeignKey("students_enrollment.id"))
    name = Column(String)
    relationship = Column(String)
    phone = Column(String)
    
    student = relationship("StudentDB", back_populates="emergency_contacts")
"""

with open("src/domain/students/infrastructure/models.py", "w") as f:
    f.write(student_models_content)

admissions_models_content = """from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from src.shared.events.outbox import BaseEntity
from src.shared.domain.enums import AdmissionStatus, DocumentType, VerificationStatus
import datetime

class ApplicantDB(BaseEntity):
    __tablename__ = "admissions_applicants"
    first_name = Column(String)
    last_name = Column(String)
    email = Column(String, index=True)
    phone = Column(String)
    date_of_birth = Column(DateTime, nullable=True)
    target_grade = Column(String)
    status = Column(Enum(AdmissionStatus), default=AdmissionStatus.DRAFT)
    
    documents = relationship("AdmissionDocumentDB", back_populates="applicant", cascade="all, delete-orphan")


class AdmissionDocumentDB(BaseEntity):
    __tablename__ = "admission_documents"
    applicant_id = Column(String, ForeignKey("admissions_applicants.id"))
    document_type = Column(Enum(DocumentType))
    storage_key = Column(String)
    mime_type = Column(String)
    size = Column(Integer)
    status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING)
    
    applicant = relationship("ApplicantDB", back_populates="documents")
"""

with open("src/domain/admissions/infrastructure/models.py", "w") as f:
    f.write(admissions_models_content)

print("Files generated successfully.")
