from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from src.shared.events.outbox import BaseEntity
from src.shared.domain.enums import AdmissionStatus, DocumentType, VerificationStatus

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
