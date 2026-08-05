import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy import desc, or_
from sqlalchemy.orm import joinedload
from src.shared.unit_of_work import UnitOfWork
from src.shared.repository import BaseRepository
from src.shared.domain.enums import AdmissionStatus, VerificationStatus
from src.shared.events.outbox import OutboxMessage

from src.domain.admissions.infrastructure.models import (
    AdmissionCycleDB, AdmissionRoundDB, AdmissionFormDB, AdmissionFormFieldDB,
    AdmissionFormRuleDB, ApplicantDB, PreviousSchoolDB, AdmissionApplicationDB,
    AdmissionCategoryDB, ReservationCategoryDB, ApplicationStatusHistoryDB,
    ApprovalWorkflowDB, WorkflowStepDB, ApprovalRequestDB, ApprovalEscalationDB,
    InterviewPanelDB, InterviewPanelMemberDB, InterviewDB, InterviewScoreDB,
    MeritListDB, WaitingListDB, RequiredDocumentDB, SubmittedDocumentDB,
    VerificationChecklistDB, SeatMatrixDB, SeatAllocationDB, AdmissionOfferDB,
    OfferAcceptanceDB, FeeDepositDB, ScholarshipEligibilityDB, ApplicantGuardianMappingDB,
    ApplicantEmergencyContactDB, ApplicantMedicalProfileDB, ApplicantCustomFieldDB,
    ApplicantTagDB, ApplicantTimelineDB, ApplicantAuditDB, AdmissionDecisionDB,
    TransferHistoryDB, ReservationQuotaDB, MeritFormulaDB, CommunicationLogDB
)
from src.domain.students.infrastructure.models import StudentDB
from src.domain.admissions.application.schemas import (
    AdmissionCycleCreate, AdmissionCycleResponse, AdmissionRoundCreate,
    AdmissionRoundResponse, AdmissionFormCreate, AdmissionFormResponse, AdmissionFormFieldCreate,
    AdmissionFormRuleCreate, ApplicantCreate, ApplicantUpdate, ApplicantResponse,
    AdmissionApplicationCreate, AdmissionApplicationResponse, DuplicateCheckRequest,
    DuplicateCheckResponse, InterviewPanelCreate, InterviewPanelResponse,
    InterviewScheduleDTO, InterviewScoreDTO, InterviewResponse, MeritFormulaCreate,
    MeritFormulaResponse, SeatMatrixCreate, SeatMatrixResponse, ApproveApplicationDTO,
    RejectApplicationDTO, WaitlistApplicationDTO, VerifyDocumentsDTO
)

# Phonetic & String Similarity Helpers
def Levenshtein_distance(s1: str, s2: str) -> int:
    if len(s1) < len(s2):
        return Levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
        
    return previous_row[-1]

def soundex(name: str) -> str:
    if not name:
        return ""
    name = name.upper()
    soundex_code = name[0]
    dictionary = {"BFPV": "1", "CGJKQSXZ": "2", "DT": "3", "L": "4", "MN": "5", "R": "6"}
    for char in name[1:]:
        for key in dictionary:
            if char in key:
                code = dictionary[key]
                if code != soundex_code[-1]:
                    soundex_code += code
    soundex_code = soundex_code.replace("A", "").replace("E", "").replace("I", "").replace("O", "").replace("U", "").replace("Y", "").replace("H", "").replace("W", "")
    soundex_code = soundex_code[:4].ljust(4, "0")
    return soundex_code

class ApplicantService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    # 1. Cycle & Round CRUD
    def create_cycle(self, dto: AdmissionCycleCreate, tenant_id: str = "default") -> AdmissionCycleResponse:
        with self.uow:
            cycle = AdmissionCycleDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name=dto.name,
                academic_year=dto.academic_year,
                start_date=dto.start_date,
                end_date=dto.end_date,
                is_active=True
            )
            self.uow.session.add(cycle)
            self.uow.commit()
            return AdmissionCycleResponse.model_validate(cycle)

    def create_round(self, dto: AdmissionRoundCreate, tenant_id: str = "default") -> AdmissionRoundResponse:
        with self.uow:
            round_db = AdmissionRoundDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                cycle_id=dto.cycle_id,
                round_number=dto.round_number,
                name=dto.name,
                start_date=dto.start_date,
                end_date=dto.end_date
            )
            self.uow.session.add(round_db)
            self.uow.commit()
            return AdmissionRoundResponse.model_validate(round_db)

    # 2. Dynamic Form Builder
    def create_form(self, dto: AdmissionFormCreate, tenant_id: str = "default") -> AdmissionFormResponse:
        with self.uow:
            form = AdmissionFormDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                cycle_id=dto.cycle_id,
                name=dto.name,
                is_published=False
            )
            self.uow.session.add(form)
            self.uow.commit()
            return AdmissionFormResponse.model_validate(form)

    # 3. Applicant CRUD
    def create(self, dto: ApplicantCreate, tenant_id: str = "default") -> ApplicantResponse:
        with self.uow:
            applicant = ApplicantDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                first_name=dto.first_name,
                last_name=dto.last_name,
                email=dto.email,
                phone=dto.phone,
                date_of_birth=dto.date_of_birth,
                gender=dto.gender,
                government_id=dto.government_id,
                nationality=dto.nationality,
                target_grade=dto.target_grade,
                status=AdmissionStatus.DRAFT
            )
            self.uow.session.add(applicant)
            self.uow.commit()
            return ApplicantResponse.model_validate(applicant)

    def get(self, id: str) -> Optional[ApplicantResponse]:
        with self.uow:
            applicant = self.uow.session.query(ApplicantDB).filter_by(id=id).first()
            if not applicant:
                return None
            return ApplicantResponse.model_validate(applicant)

    def list(self, skip: int = 0, limit: int = 100) -> List[ApplicantResponse]:
        with self.uow:
            entities = self.uow.session.query(ApplicantDB).offset(skip).limit(limit).all()
            return [ApplicantResponse.model_validate(e) for e in entities]

    def update(self, id: str, dto: ApplicantUpdate) -> Optional[ApplicantResponse]:
        with self.uow:
            applicant = self.uow.session.query(ApplicantDB).filter_by(id=id).first()
            if not applicant:
                return None
            for key, val in dto.model_dump(exclude_unset=True).items():
                setattr(applicant, key, val)
            self.uow.commit()
            return ApplicantResponse.model_validate(applicant)

    def delete(self, id: str) -> bool:
        with self.uow:
            applicant = self.uow.session.query(ApplicantDB).filter_by(id=id).first()
            if not applicant:
                return False
            applicant.is_deleted = True
            applicant.deleted_at = datetime.utcnow()
            self.uow.commit()
            return True

    # 4. Duplicate Engine
    def check_duplicate(self, dto: DuplicateCheckRequest, tenant_id: str = "default") -> DuplicateCheckResponse:
        with self.uow:
            # 1. Exact Match Check
            exact = self.uow.session.query(ApplicantDB).filter(
                (ApplicantDB.tenant_id == tenant_id) &
                (ApplicantDB.is_deleted == False) &
                (
                    (ApplicantDB.phone == dto.phone) |
                    (ApplicantDB.email == dto.email)
                )
            ).all()
            if exact:
                return DuplicateCheckResponse(
                    is_duplicate=True,
                    matched_ids=[e.id for e in exact],
                    similarity_score=1.0
                )
            
            # 2. Fuzzy Match Soundex
            all_applicants = self.uow.session.query(ApplicantDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            dto_soundex = soundex(dto.first_name)
            matched_ids = []
            for app in all_applicants:
                if soundex(app.first_name) == dto_soundex:
                    dist = Levenshtein_distance(app.last_name, dto.last_name)
                    if dist <= 2:
                        matched_ids.append(app.id)
            
            if matched_ids:
                return DuplicateCheckResponse(
                    is_duplicate=True,
                    matched_ids=matched_ids,
                    similarity_score=0.85
                )
            
            return DuplicateCheckResponse(is_duplicate=False, matched_ids=[], similarity_score=0.0)

    # 5. Workflows and Status (Mapped directly to ApplicantDB for backward compatibility)
    def submit_application(self, id: str) -> ApplicantResponse:
        with self.uow:
            applicant = self.uow.session.query(ApplicantDB).filter_by(id=id).first()
            if not applicant:
                raise HTTPException(status_code=404, detail="Not found")
            applicant.status = AdmissionStatus.SUBMITTED
            
            history = ApplicationStatusHistoryDB(
                id=str(uuid.uuid4()),
                tenant_id=applicant.tenant_id,
                application_id=applicant.id,
                state_from="DRAFT",
                state_to="SUBMITTED",
                changed_by="system",
                remarks="Submitted online"
            )
            self.uow.session.add(history)
            self.uow.commit()
            return ApplicantResponse.model_validate(applicant)

    def verify_documents(self, id: str, dto: VerifyDocumentsDTO) -> ApplicantResponse:
        with self.uow:
            applicant = self.uow.session.query(ApplicantDB).filter_by(id=id).first()
            if not applicant:
                raise HTTPException(status_code=404, detail="Not found")
            applicant.status = AdmissionStatus.UNDER_REVIEW
            
            history = ApplicationStatusHistoryDB(
                id=str(uuid.uuid4()),
                tenant_id=applicant.tenant_id,
                application_id=applicant.id,
                state_from="SUBMITTED",
                state_to="UNDER_REVIEW",
                changed_by="system",
                remarks=dto.notes or "Documents verified"
            )
            self.uow.session.add(history)
            self.uow.commit()
            return ApplicantResponse.model_validate(applicant)

    def approve_application(self, id: str, dto: ApproveApplicationDTO) -> ApplicantResponse:
        with self.uow:
            applicant = self.uow.session.query(ApplicantDB).filter_by(id=id).first()
            if not applicant:
                raise HTTPException(status_code=404, detail="Not found")
            
            # Quota Check & Seat Matrix Allocation
            matrix = self.uow.session.query(SeatMatrixDB).filter_by(
                cycle_id="default_cycle",
                grade=applicant.target_grade
            ).first()
            
            if matrix:
                if matrix.filled_count >= matrix.total_capacity:
                    # Move applicant to Waitlist instead
                    applicant.status = AdmissionStatus.WAITLISTED
                    wait = WaitingListDB(
                        id=str(uuid.uuid4()),
                        tenant_id=applicant.tenant_id,
                        application_id=applicant.id,
                        rank=1,
                        status="ACTIVE"
                    )
                    self.uow.session.add(wait)
                    self.uow.commit()
                    return ApplicantResponse.model_validate(applicant)
                else:
                    matrix.filled_count += 1
            
            applicant.status = AdmissionStatus.APPROVED
            
            history = ApplicationStatusHistoryDB(
                id=str(uuid.uuid4()),
                tenant_id=applicant.tenant_id,
                application_id=applicant.id,
                state_from="UNDER_REVIEW",
                state_to="APPROVED",
                changed_by="system",
                remarks="Application approved"
            )
            self.uow.session.add(history)
            
            # Enforce dynamic student generation and outbox message publishing
            student_id = str(uuid.uuid4())
            student = StudentDB(
                id=student_id,
                tenant_id=applicant.tenant_id,
                applicant_id=applicant.id,
                first_name=applicant.first_name,
                last_name=applicant.last_name,
                phone=applicant.phone,
                admission_number=dto.admission_number or f"ADM-{str(uuid.uuid4())[:8].upper()}",
                section_id=dto.section_id,
                program_name=dto.program_name
            )
            self.uow.session.add(student)
            
            event_id = str(uuid.uuid4())
            outbox = OutboxMessage(
                id=event_id,
                topic="admissions.provisioning",
                event_type="StudentCreated",
                payload={
                    "event_id": event_id,
                    "event_version": "v1",
                    "payload": {
                        "tenant_id": applicant.tenant_id,
                        "student_id": student_id,
                        "first_name": student.first_name,
                        "last_name": student.last_name
                    }
                }
            )
            self.uow.session.add(outbox)
            self.uow.commit()
            return ApplicantResponse.model_validate(applicant)

    def reject_application(self, id: str, dto: RejectApplicationDTO) -> ApplicantResponse:
        with self.uow:
            applicant = self.uow.session.query(ApplicantDB).filter_by(id=id).first()
            if not applicant:
                raise HTTPException(status_code=404, detail="Not found")
            applicant.status = AdmissionStatus.REJECTED
            
            history = ApplicationStatusHistoryDB(
                id=str(uuid.uuid4()),
                tenant_id=applicant.tenant_id,
                application_id=applicant.id,
                state_from="UNDER_REVIEW",
                state_to="REJECTED",
                changed_by="system",
                remarks=dto.reason or "Rejected"
            )
            self.uow.session.add(history)
            self.uow.commit()
            return ApplicantResponse.model_validate(applicant)

    def waitlist_application(self, id: str, dto: WaitlistApplicationDTO) -> ApplicantResponse:
        with self.uow:
            applicant = self.uow.session.query(ApplicantDB).filter_by(id=id).first()
            if not applicant:
                raise HTTPException(status_code=404, detail="Not found")
            applicant.status = AdmissionStatus.WAITLISTED
            
            history = ApplicationStatusHistoryDB(
                id=str(uuid.uuid4()),
                tenant_id=applicant.tenant_id,
                application_id=applicant.id,
                state_from="UNDER_REVIEW",
                state_to="WAITLISTED",
                changed_by="system",
                remarks=dto.reason or "Waitlisted"
            )
            self.uow.session.add(history)
            self.uow.commit()
            return ApplicantResponse.model_validate(applicant)

    # 6. Bulk Operations
    def bulk_import_applicants(self, rows: List[dict], tenant_id: str = "default") -> Tuple[int, List[dict]]:
        success_count = 0
        errors = []
        with self.uow:
            for idx, r in enumerate(rows):
                try:
                    applicant = ApplicantDB(
                        id=str(uuid.uuid4()),
                        tenant_id=tenant_id,
                        first_name=r["first_name"],
                        last_name=r["last_name"],
                        email=r.get("email"),
                        phone=r.get("phone"),
                        nationality=r.get("nationality"),
                        target_grade=r.get("target_grade", "Grade 1"),
                        status=AdmissionStatus.DRAFT
                    )
                    self.uow.session.add(applicant)
                    success_count += 1
                except Exception as e:
                    errors.append({"row": idx, "error": str(e)})
            self.uow.commit()
        return success_count, errors

    # 7. Admissions Statistics Reports
    def get_admission_stats(self, tenant_id: str = "default") -> dict:
        with self.uow:
            total = self.uow.session.query(ApplicantDB).filter_by(tenant_id=tenant_id).count()
            approved = self.uow.session.query(ApplicantDB).filter_by(tenant_id=tenant_id, status=AdmissionStatus.APPROVED).count()
            rejected = self.uow.session.query(ApplicantDB).filter_by(tenant_id=tenant_id, status=AdmissionStatus.REJECTED).count()
            waitlisted = self.uow.session.query(ApplicantDB).filter_by(tenant_id=tenant_id, status=AdmissionStatus.WAITLISTED).count()
            
            return {
                "total_applications": total,
                "approved_count": approved,
                "rejected_count": rejected,
                "waitlisted_count": waitlisted,
                "conversion_rate": (approved / total) if total > 0 else 0.0
            }

    def search_applicants(
        self,
        q: Optional[str] = None,
        status: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        skip: int = 0,
        limit: int = 10
    ) -> dict:
        with self.uow:
            query = self.uow.session.query(ApplicantDB).filter_by(is_deleted=False)
            if status:
                query = query.filter_by(status=status)
            if q:
                query = query.filter(
                    or_(
                        ApplicantDB.first_name.ilike(f"%{q}%"),
                        ApplicantDB.last_name.ilike(f"%{q}%"),
                        ApplicantDB.email.ilike(f"%{q}%"),
                        ApplicantDB.phone.ilike(f"%{q}%")
                    )
                )
            total = query.count()
            sort_col = getattr(ApplicantDB, sort_by, ApplicantDB.created_at)
            if sort_order == "desc":
                query = query.order_by(desc(sort_col))
            else:
                query = query.order_by(sort_col)
            items = query.offset(skip).limit(limit).all()
            has_more = (skip + limit) < total
            return {
                "total": total,
                "has_more": has_more,
                "items": [ApplicantResponse.model_validate(item) for item in items]
            }


class ApplicantDocumentService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create(self, dto: VerifyDocumentsDTO) -> dict:
        return {"status": "SUCCESS"}


AdmissionsService = ApplicantService
