from typing import List, Optional
from fastapi import HTTPException
from src.shared.unit_of_work import UnitOfWork
from src.domain.admissions.application.schemas import (
    ApplicantCreate, ApplicantUpdate, ApplicantResponse, 
    ApplicantDocumentCreate, ApplicantDocumentUpdate, ApplicantDocumentResponse,
    ApproveApplicationDTO, RejectApplicationDTO, WaitlistApplicationDTO, VerifyDocumentsDTO
)
from src.domain.admissions.infrastructure.models import ApplicantDB, AdmissionDocumentDB
from src.shared.repository import BaseRepository
from src.shared.domain.enums import AdmissionStatus
from src.domain.students.infrastructure.models import StudentDB


import uuid

class ApplicantService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: ApplicantCreate) -> ApplicantResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = ApplicantDB(id=str(uuid.uuid4()), **dto.model_dump(exclude_unset=True))
            repo.add(entity)
            self.uow.commit()
            return ApplicantResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[ApplicantResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return ApplicantResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[ApplicantResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [ApplicantResponse.model_validate(e) for e in entities]

    def search(
        self,
        q: Optional[str] = None,
        status: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        skip: int = 0,
        limit: int = 100,
    ):
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            filters = {}
            if status:
                filters["status"] = status
            items, total = repo.search(
                filters=filters or None,
                search_text=q,
                search_fields=["first_name", "last_name", "email"],
                sort_by=sort_by,
                sort_order=sort_order,
                skip=skip,
                limit=limit,
            )
            return [ApplicantResponse.model_validate(e) for e in items], total
            
    def update(self, id: str, dto: ApplicantUpdate) -> Optional[ApplicantResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            repo.update(entity)
            self.uow.commit()
            return ApplicantResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

    def submit_application(self, id: str) -> ApplicantResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = repo.get_by_id(id)
            if not entity:
                raise HTTPException(status_code=404, detail="Not found")
            if entity.status != AdmissionStatus.DRAFT:
                raise HTTPException(status_code=400, detail="Invalid transition")
            entity.status = AdmissionStatus.SUBMITTED
            repo.update(entity)
            self.uow.commit()
            return ApplicantResponse.model_validate(entity)

    def verify_documents(self, id: str, dto: VerifyDocumentsDTO) -> ApplicantResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = repo.get_by_id(id)
            if not entity:
                raise HTTPException(status_code=404, detail="Not found")
            if entity.status != AdmissionStatus.SUBMITTED:
                raise HTTPException(status_code=400, detail="Invalid transition")
            entity.status = AdmissionStatus.UNDER_REVIEW
            repo.update(entity)
            self.uow.commit()
            return ApplicantResponse.model_validate(entity)

    def approve_application(self, id: str, dto: ApproveApplicationDTO) -> ApplicantResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = repo.get_by_id(id)
            if not entity:
                raise HTTPException(status_code=404, detail="Not found")
            if entity.status not in [AdmissionStatus.UNDER_REVIEW, AdmissionStatus.WAITLISTED]:
                raise HTTPException(status_code=400, detail="Invalid transition")
            
            entity.status = AdmissionStatus.APPROVED
            repo.update(entity)
            
            student_repo = BaseRepository(self.uow.session, StudentDB)
            student = StudentDB(
                id=str(uuid.uuid4()),
                tenant_id=entity.tenant_id,
                applicant_id=entity.id,
                first_name=entity.first_name,
                last_name=entity.last_name,
                phone=entity.phone,
                admission_number=dto.admission_number,
                section_id=dto.section_id,
                program_name=dto.program_name
            )
            student_repo.add(student)
            
            self.uow.commit()
            return ApplicantResponse.model_validate(entity)

    def reject_application(self, id: str, dto: RejectApplicationDTO) -> ApplicantResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = repo.get_by_id(id)
            if not entity:
                raise HTTPException(status_code=404, detail="Not found")
            if entity.status not in [AdmissionStatus.SUBMITTED, AdmissionStatus.UNDER_REVIEW, AdmissionStatus.WAITLISTED]:
                raise HTTPException(status_code=400, detail="Invalid transition")
            entity.status = AdmissionStatus.REJECTED
            repo.update(entity)
            self.uow.commit()
            return ApplicantResponse.model_validate(entity)

    def waitlist_application(self, id: str, dto: WaitlistApplicationDTO) -> ApplicantResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = repo.get_by_id(id)
            if not entity:
                raise HTTPException(status_code=404, detail="Not found")
            if entity.status not in [AdmissionStatus.UNDER_REVIEW]:
                raise HTTPException(status_code=400, detail="Invalid transition")
            entity.status = AdmissionStatus.WAITLISTED
            repo.update(entity)
            self.uow.commit()
            return ApplicantResponse.model_validate(entity)

class ApplicantDocumentService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: ApplicantDocumentCreate) -> ApplicantDocumentResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, AdmissionDocumentDB)
            entity = AdmissionDocumentDB(id=str(uuid.uuid4()), **dto.model_dump(exclude_unset=True))
            repo.add(entity)
            self.uow.commit()
            return ApplicantDocumentResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[ApplicantDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AdmissionDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return ApplicantDocumentResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[ApplicantDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AdmissionDocumentDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [ApplicantDocumentResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: ApplicantDocumentUpdate) -> Optional[ApplicantDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AdmissionDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            repo.update(entity)
            self.uow.commit()
            return ApplicantDocumentResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, AdmissionDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

    def handle_lead_created(self, event):
        with self.uow:
            repo = BaseRepository(self.uow.session, ApplicantDB)
            entity = ApplicantDB(
                id=str(uuid.uuid4()),
                tenant_id=event.payload.get("tenant_id", "default"),
                first_name=event.payload.get("first_name", "Unknown"),
                last_name=event.payload.get("last_name", "Unknown"),
                email=event.payload.get("email", ""),
                phone=event.payload.get("phone", ""),
                status=AdmissionStatus.DRAFT
            )
            repo.add(entity)
            self.uow.commit()
            return entity


AdmissionsService = ApplicantService

