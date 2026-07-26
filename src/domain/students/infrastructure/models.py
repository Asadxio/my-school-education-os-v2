from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Boolean, Numeric, Enum
from sqlalchemy.orm import relationship
from src.shared.events.outbox import BaseEntity
from src.shared.domain.enums import (
    StudentStatus, Gender, DocumentType, VerificationStatus, 
    GuardianRelationship, BloodGroup
)
from src.domain.academics.infrastructure.models import AcademicSectionDB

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
    section_id = Column(String, ForeignKey("academics_sections.id"), nullable=True, index=True)
    status = Column(Enum(StudentStatus), nullable=True, default=StudentStatus.ACTIVE)
    
    section = relationship("AcademicSectionDB")
    documents = relationship("StudentDocumentDB", back_populates="student", cascade="all, delete-orphan")
    guardians = relationship("GuardianStudentDB", back_populates="student", cascade="all, delete-orphan")
    siblings = relationship("StudentSiblingDB", foreign_keys="StudentSiblingDB.student_id", cascade="all, delete-orphan")
    medical_record = relationship("StudentMedicalRecordDB", back_populates="student", uselist=False, cascade="all, delete-orphan")
    emergency_contacts = relationship("StudentEmergencyContactDB", back_populates="student", cascade="all, delete-orphan")


class StudentDocumentDB(BaseEntity):
    __tablename__ = "student_documents"
    student_id = Column(String, ForeignKey("students_enrollment.id"), index=True)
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
    guardian_id = Column(String, ForeignKey("guardians.id"), index=True)
    phone = Column(String)
    email = Column(String)
    
    guardian = relationship("GuardianDB", back_populates="contacts")


class GuardianAddressDB(BaseEntity):
    __tablename__ = "guardian_addresses"
    guardian_id = Column(String, ForeignKey("guardians.id"), index=True)
    address_line1 = Column(String)
    city = Column(String)
    zip_code = Column(String)
    
    guardian = relationship("GuardianDB", back_populates="addresses")


class GuardianStudentDB(BaseEntity):
    __tablename__ = "guardian_students"
    student_id = Column(String, ForeignKey("students_enrollment.id"), index=True)
    guardian_id = Column(String, ForeignKey("guardians.id"), index=True)
    relationship_type = Column('relationship', Enum(GuardianRelationship))
    is_primary = Column(Boolean, default=False)
    
    student = relationship("StudentDB", back_populates="guardians")
    guardian = relationship("GuardianDB", back_populates="students")


class StudentSiblingDB(BaseEntity):
    __tablename__ = "student_siblings"
    student_id = Column(String, ForeignKey("students_enrollment.id"), index=True)
    sibling_id = Column(String, ForeignKey("students_enrollment.id"), index=True)


class StudentMedicalRecordDB(BaseEntity):
    __tablename__ = "student_medical_records"
    student_id = Column(String, ForeignKey("students_enrollment.id"), index=True)
    blood_group = Column(Enum(BloodGroup))
    medical_history_notes = Column(String, nullable=True)
    
    student = relationship("StudentDB", back_populates="medical_record")
    vaccinations = relationship("StudentVaccinationDB", back_populates="medical_record", cascade="all, delete-orphan")
    allergies = relationship("StudentAllergyDB", back_populates="medical_record", cascade="all, delete-orphan")


class StudentVaccinationDB(BaseEntity):
    __tablename__ = "student_vaccinations"
    medical_record_id = Column(String, ForeignKey("student_medical_records.id"), index=True)
    vaccine_name = Column(String)
    date_administered = Column(DateTime)
    
    medical_record = relationship("StudentMedicalRecordDB", back_populates="vaccinations")


class StudentAllergyDB(BaseEntity):
    __tablename__ = "student_allergies"
    medical_record_id = Column(String, ForeignKey("student_medical_records.id"), index=True)
    allergen = Column(String)
    severity = Column(String)
    
    medical_record = relationship("StudentMedicalRecordDB", back_populates="allergies")


class StudentEmergencyContactDB(BaseEntity):
    __tablename__ = "student_emergency_contacts"
    student_id = Column(String, ForeignKey("students_enrollment.id"), index=True)
    name = Column(String)
    relationship_type = Column('relationship', String)
    phone = Column(String)
    
    student = relationship("StudentDB", back_populates="emergency_contacts")
