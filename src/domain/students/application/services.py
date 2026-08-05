import uuid
from datetime import datetime, UTC
from typing import List, Optional, Tuple
from sqlalchemy import or_, desc
from fastapi import HTTPException
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext
from src.shared.repository import BaseRepository
from src.shared.domain.enums import StudentStatus, GuardianRelationship
from src.shared.events.outbox import OutboxMessage
from src.shared.auth.context import get_tenant_id_or_raise, get_current_user_id

from src.domain.students.infrastructure.models import (
    StudentDB, GuardianDB, StudentDocumentDB, GuardianStudentDB, GuardianStudentRelationDB,
    StudentEmergencyContactDB, StudentAddressDB, StudentAcademicYearDB,
    StudentSectionHistoryDB, ProgramEnrollmentDB, AdvisorAssignmentDB,
    StudentPromotionHistoryDB, StudentTransferDB, StudentExtracurricularDB,
    StudentTimelineDB, StudentDisciplineDB
)
from src.domain.students.application.schemas import (
    StudentCreate, StudentUpdate, StudentResponse,
    GuardianCreate, GuardianUpdate, GuardianResponse,
    StudentDocumentCreate, StudentDocumentUpdate, StudentDocumentResponse,
    GuardianStudentCreate, GuardianStudentResponse,
    EmergencyContactCreate, EmergencyContactResponse,
    StudentAddressCreate, StudentAddressResponse,
    StudentTimelineResponse, StudentDisciplineCreate, StudentDisciplineResponse,
    StudentExtracurricularCreate, StudentExtracurricularResponse,
    StudentTransferCreate, StudentTransferResponse
)

class StudentService:
    def __init__(self, uow: UnitOfWork, tenant_context=None):
        self.uow = uow
        
    def _get_tenant_id(self) -> str:
        return get_tenant_id_or_raise()

    # 1. Core Student CRUD
    def create(self, dto: StudentCreate) -> StudentResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            data = dto.model_dump(exclude_unset=True)
            if 'tenant_id' not in data or not data['tenant_id']:
                data['tenant_id'] = self._get_tenant_id()
            # Pre-generate UUID so entity.id is guaranteed non-None before session flush
            if 'id' not in data or not data['id']:
                data['id'] = str(uuid.uuid4())
            student_id = data['id']
            tenant_id  = data['tenant_id']
            entity = StudentDB(**data)
            repo.add(entity)
            
            # Initial Timeline Entry
            timeline = StudentTimelineDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                student_id=student_id,
                event_type="ADMISSION",
                title="Student Profile Created",
                description="Initial profile created in SIS",
                recorded_by=get_current_user_id("system")
            )
            self.uow.session.add(timeline)
            
            # Outbox Message — use the standard nested envelope so all consumers
            # (including FinanceEventConsumer) can extract payload["student_id"] correctly.
            event_id = str(uuid.uuid4())
            outbox = OutboxMessage(
                id=event_id,
                topic="students.events",
                event_type="StudentCreated",
                payload={
                    "event_id": event_id,
                    "event_version": "v1",
                    "payload": {
                        "tenant_id": tenant_id,
                        "student_id": student_id,
                        "first_name": entity.first_name,
                        "last_name": entity.last_name
                    }
                }
            )
            self.uow.session.add(outbox)
            self.uow.commit()
            return StudentResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[StudentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return StudentResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[StudentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [StudentResponse.model_validate(e) for e in entities]

    def update(self, id: str, dto: StudentUpdate) -> Optional[StudentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            
            # Timeline Entry
            timeline = StudentTimelineDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=entity.id,
                event_type="StudentUpdated",
                title="Student Profile Updated",
                description="Profile attributes updated",
                recorded_by=get_current_user_id("system")
            )
            self.uow.session.add(timeline)
            
            repo.update(entity)
            self.uow.commit()
            return StudentResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

    # 2. Lifecycle transitions
    def archive(self, id: str) -> Optional[StudentResponse]:
        # NOTE: update() already opens its own `with self.uow` context, so we
        # must NOT wrap it in another one here — do it in two separate phases.
        res = self.update(id, StudentUpdate(status=StudentStatus.INACTIVE))
        if res:
            with self.uow:
                event_id = str(uuid.uuid4())
                outbox = OutboxMessage(
                    id=event_id,
                    topic="students.events",
                    event_type="StudentArchived",
                    payload={
                        "event_id": event_id,
                        "event_version": "v1",
                        "payload": {"tenant_id": self._get_tenant_id(), "student_id": id}
                    }
                )
                self.uow.session.add(outbox)
                self.uow.commit()
        return res

    def restore(self, id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(status=StudentStatus.ACTIVE))

    def graduate(self, id: str) -> Optional[StudentResponse]:
        # update() opens its own UoW — do NOT nest it here.
        res = self.update(id, StudentUpdate(status=StudentStatus.GRADUATED))
        if res:
            with self.uow:
                event_id = str(uuid.uuid4())
                timeline = StudentTimelineDB(
                    id=str(uuid.uuid4()),
                    tenant_id=self._get_tenant_id(),
                    student_id=id,
                    event_type="GRADUATED",
                    title="Student Graduated",
                    description="Student successfully graduated from target program",
                    recorded_by=get_current_user_id("system")
                )
                self.uow.session.add(timeline)

                outbox = OutboxMessage(
                    id=event_id,
                    topic="students.events",
                    event_type="StudentGraduated",
                    payload={
                        "event_id": event_id,
                        "event_version": "v1",
                        "payload": {"tenant_id": self._get_tenant_id(), "student_id": id}
                    }
                )
                self.uow.session.add(outbox)
                self.uow.commit()
        return res

    def suspend(self, id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(status=StudentStatus.SUSPENDED))

    def reactivate(self, id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(status=StudentStatus.ACTIVE))

    # 3. Address Module
    def add_address(self, student_id: str, dto: StudentAddressCreate) -> StudentAddressResponse:
        with self.uow:
            address = StudentAddressDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=student_id,
                address_type=dto.address_type,
                address_line1=dto.address_line1,
                village=dto.village,
                district=dto.district,
                state=dto.state,
                country=dto.country or "India",
                postal_code=dto.postal_code,
                gps_lat=dto.gps_lat,
                gps_lng=dto.gps_lng
            )
            self.uow.session.add(address)
            self.uow.commit()
            return StudentAddressResponse.model_validate(address)

    def get_addresses(self, student_id: str) -> List[StudentAddressResponse]:
        with self.uow:
            entities = self.uow.session.query(StudentAddressDB).filter_by(student_id=student_id).all()
            return [StudentAddressResponse.model_validate(e) for e in entities]

    # 4. Promotions Module
    def promote(self, id: str, target_section_id: str, academic_year: Optional[str] = None) -> Optional[StudentResponse]:
        with self.uow:
            student = self.uow.session.query(StudentDB).filter_by(id=id).first()
            if not student:
                return None

            from_sec = student.section_id
            student.section_id = target_section_id

            if not academic_year:
                from src.domain.academics.infrastructure.models import AcademicYearDB
                active_year = self.uow.session.query(AcademicYearDB).filter(
                    AcademicYearDB.tenant_id == self._get_tenant_id(),
                    AcademicYearDB.status == "ACTIVE"
                ).first()
                if active_year:
                    academic_year = active_year.name
                else:
                    academic_year = "2026"

            hist = StudentPromotionHistoryDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                from_section_id=from_sec,
                to_section_id=target_section_id,
                academic_year=academic_year,
                promoted_by=get_current_user_id()
            )
            self.uow.session.add(hist)

            sec_hist = StudentSectionHistoryDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                section_id=target_section_id,
                assigned_at=datetime.utcnow()
            )
            self.uow.session.add(sec_hist)

            timeline = StudentTimelineDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                event_type="PROMOTION",
                title="Student Promoted",
                description=f"Promoted to section {target_section_id}",
                recorded_by=get_current_user_id()
            )
            self.uow.session.add(timeline)

            event_id = str(uuid.uuid4())
            outbox = OutboxMessage(
                id=event_id,
                topic="students.events",
                event_type="StudentPromoted",
                payload={
                    "event_id": event_id,
                    "event_version": "v1",
                    "payload": {
                        "tenant_id": self._get_tenant_id(),
                        "student_id": id,
                        "from_section_id": from_sec,
                        "to_section_id": target_section_id
                    }
                }
            )
            self.uow.session.add(outbox)
            self.uow.commit()
            return StudentResponse.model_validate(student)

    def rollback_promotion(self, id: str) -> Optional[StudentResponse]:
        with self.uow:
            student = self.uow.session.query(StudentDB).filter_by(id=id).first()
            if not student:
                return None

            latest = self.uow.session.query(StudentPromotionHistoryDB).filter_by(
                student_id=id, is_rolled_back=False
            ).order_by(desc(StudentPromotionHistoryDB.promoted_at)).first()

            if not latest:
                return None

            prev_sec = student.section_id
            student.section_id = latest.from_section_id
            latest.is_rolled_back = True

            timeline = StudentTimelineDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                event_type="PROMOTION_ROLLBACK",
                title="Promotion Rolled Back",
                description=f"Rolled back from section {prev_sec} to {latest.from_section_id}",
                recorded_by=get_current_user_id()
            )
            self.uow.session.add(timeline)

            event_id = str(uuid.uuid4())
            outbox = OutboxMessage(
                id=event_id,
                topic="students.events",
                event_type="StudentPromotionRolledBack",
                payload={
                    "event_id": event_id,
                    "event_version": "v1",
                    "payload": {
                        "tenant_id": self._get_tenant_id(),
                        "student_id": id,
                        "from_section_id": prev_sec,
                        "to_section_id": latest.from_section_id
                    }
                }
            )
            self.uow.session.add(outbox)
            self.uow.commit()
            return StudentResponse.model_validate(student)

    # 5. Transfers Module
    def transfer_student(self, id: str, dto: StudentTransferCreate) -> StudentTransferResponse:
        with self.uow:
            student = self.uow.session.query(StudentDB).filter_by(id=id).first()
            if not student:
                # Raise ValueError — HTTP layer (api.py) handles 404 mapping
                raise ValueError(f"Student {id} not found")

            student.status = StudentStatus.TRANSFERRED

            transfer = StudentTransferDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                transfer_type=dto.transfer_type,
                from_campus_id=dto.from_campus_id,
                to_campus_id=dto.to_campus_id,
                transfer_date=datetime.now(UTC),
                reason=dto.reason,
                approved_by=get_current_user_id(),
                tc_issued=dto.tc_issued or False,
                tc_number=dto.tc_number
            )
            self.uow.session.add(transfer)

            timeline = StudentTimelineDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                event_type="TRANSFER",
                title="Student Transferred",
                description=f"Transferred to campus {dto.to_campus_id or 'external'}",
                recorded_by=get_current_user_id()
            )
            self.uow.session.add(timeline)

            event_id = str(uuid.uuid4())
            outbox = OutboxMessage(
                id=event_id,
                topic="students.events",
                event_type="StudentTransferred",
                payload={
                    "event_id": event_id,
                    "event_version": "v1",
                    "payload": {
                        "tenant_id": self._get_tenant_id(),
                        "student_id": id,
                        "transfer_type": dto.transfer_type,
                        "to_campus_id": dto.to_campus_id
                    }
                }
            )
            self.uow.session.add(outbox)
            self.uow.commit()
            return StudentTransferResponse.model_validate(transfer)

    # 6. Discipline Module
    def record_discipline(self, id: str, dto: StudentDisciplineCreate) -> StudentDisciplineResponse:
        with self.uow:
            log = StudentDisciplineDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                action_type=dto.action_type,
                behavior_points=dto.behavior_points or 0,
                remarks=dto.remarks,
                recorded_by=get_current_user_id()
            )
            self.uow.session.add(log)
            
            timeline = StudentTimelineDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                event_type="DISCIPLINE",
                title=f"Discipline action: {dto.action_type}",
                description=dto.remarks,
                recorded_by=get_current_user_id()
            )
            self.uow.session.add(timeline)
            self.uow.commit()
            return StudentDisciplineResponse.model_validate(log)

    # 7. Extracurriculars
    def add_extracurricular(self, id: str, dto: StudentExtracurricularCreate) -> StudentExtracurricularResponse:
        with self.uow:
            entity = StudentExtracurricularDB(
                id=str(uuid.uuid4()),
                tenant_id=self._get_tenant_id(),
                student_id=id,
                category=dto.category,
                name=dto.name,
                role=dto.role or "MEMBER"
            )
            self.uow.session.add(entity)
            self.uow.commit()
            return StudentExtracurricularResponse.model_validate(entity)

    # 8. Timeline Ledger retrieval
    def get_timeline(self, student_id: str) -> List[StudentTimelineResponse]:
        with self.uow:
            entities = self.uow.session.query(StudentTimelineDB).filter_by(student_id=student_id).order_by(StudentTimelineDB.recorded_at.desc()).all()
            return [StudentTimelineResponse.model_validate(e) for e in entities]

    # 9. Search Engine (Multi-column full-text/fuzzy filters)
    def search(
        self,
        q: Optional[str] = None,
        status: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[StudentResponse], int]:
        with self.uow:
            query = self.uow.session.query(StudentDB).filter(StudentDB.is_deleted == False)
            if status:
                query = query.filter_by(status=status)
            if q:
                query = query.filter(
                    or_(
                        StudentDB.first_name.ilike(f"%{q}%"),
                        StudentDB.last_name.ilike(f"%{q}%"),
                        StudentDB.admission_number.ilike(f"%{q}%"),
                        StudentDB.roll_number.ilike(f"%{q}%"),
                        StudentDB.rfid_card_id.ilike(f"%{q}%")
                    )
                )
            
            total = query.count()
            sort_col = getattr(StudentDB, sort_by, StudentDB.created_at)
            if sort_order == "desc":
                query = query.order_by(desc(sort_col))
            else:
                query = query.order_by(sort_col)
                
            items = query.offset(skip).limit(limit).all()
            return [StudentResponse.model_validate(e) for e in items], total

    # 10. Analytics Engine
    def get_analytics(self) -> dict:
        with self.uow:
            from sqlalchemy import func
            results = self.uow.session.query(
                StudentDB.status, func.count(StudentDB.id)
            ).filter(StudentDB.is_deleted == False).group_by(StudentDB.status).all()
            
            counts = {status: count for status, count in results}
            total = sum(counts.values())
            
            active = counts.get(StudentStatus.ACTIVE, 0)
            alumni = counts.get(StudentStatus.GRADUATED, 0)
            transferred = counts.get(StudentStatus.TRANSFERRED, 0)
            withdrawn = counts.get(StudentStatus.WITHDRAWN, 0)
            
            dropout_rate = (withdrawn / total) if total > 0 else 0.0
            
            return {
                "total_students": total,
                "active_students": active,
                "alumni_count": alumni,
                "transferred_count": transferred,
                "dropout_rate": dropout_rate
            }

    # 11. Bulk Operations (atomic — all-or-nothing per batch)
    def bulk_archive(self, student_ids: List[str]) -> List[StudentResponse]:
        """Archive all students in a single atomic transaction. Rolls back all on any failure."""
        if not student_ids:
            return []
        results = []
        with self.uow:
            for sid in student_ids:
                student = self.uow.session.get(StudentDB, sid)
                if not student or student.is_deleted:
                    continue
                student.status = StudentStatus.INACTIVE.value
                student.updated_at = datetime.now(UTC)
                student.updated_by = get_current_user_id("system")
                results.append(sid)
            self.uow.commit()
        return [self.get(sid) for sid in results if self.get(sid)]

    def bulk_restore(self, student_ids: List[str]) -> List[StudentResponse]:
        """Restore all students in a single atomic transaction."""
        if not student_ids:
            return []
        results = []
        with self.uow:
            for sid in student_ids:
                student = self.uow.session.get(StudentDB, sid)
                if not student or student.is_deleted:
                    continue
                student.status = StudentStatus.ACTIVE.value
                student.updated_at = datetime.now(UTC)
                student.updated_by = get_current_user_id("system")
                results.append(sid)
            self.uow.commit()
        return [self.get(sid) for sid in results if self.get(sid)]

    def bulk_transfer_class(self, student_ids: List[str], target_section_id: str) -> List[StudentResponse]:
        """Transfer all students to a section in a single atomic transaction."""
        if not student_ids:
            return []
        results = []
        with self.uow:
            for sid in student_ids:
                student = self.uow.session.get(StudentDB, sid)
                if not student or student.is_deleted:
                    continue
                student.section_id = target_section_id
                student.updated_at = datetime.now(UTC)
                student.updated_by = get_current_user_id("system")

                # Add section history record
                hist = StudentSectionHistoryDB(
                    id=str(uuid.uuid4()),
                    tenant_id=self._get_tenant_id(),
                    student_id=sid,
                    section_id=target_section_id,
                    assigned_at=datetime.utcnow()
                )
                self.uow.session.add(hist)
                results.append(sid)
            self.uow.commit()
        return [self.get(sid) for sid in results if self.get(sid)]

    def bulk_promote(self, student_ids: List[str], target_section_id: str, academic_year: Optional[str] = None) -> List[StudentResponse]:
        """Promote all students in a single atomic transaction. Rolls back all on any failure."""
        if not student_ids:
            return []
        results = []
        with self.uow:
            if not academic_year:
                from src.domain.academics.infrastructure.models import AcademicYearDB
                active_year = self.uow.session.query(AcademicYearDB).filter(
                    AcademicYearDB.tenant_id == self._get_tenant_id(),
                    AcademicYearDB.status == "ACTIVE"
                ).first()
                if active_year:
                    academic_year = active_year.name
                else:
                    academic_year = "2026"

            for sid in student_ids:
                student = self.uow.session.get(StudentDB, sid)
                if not student or student.is_deleted:
                    continue
                from_sec = student.section_id
                student.section_id = target_section_id
                student.status = StudentStatus.PROMOTED.value
                student.updated_at = datetime.now(UTC)
                student.updated_by = get_current_user_id("system")

                # Add promotion history record
                hist = StudentPromotionHistoryDB(
                    id=str(uuid.uuid4()),
                    tenant_id=self._get_tenant_id(),
                    student_id=sid,
                    from_section_id=from_sec,
                    to_section_id=target_section_id,
                    academic_year=academic_year,
                    promoted_by=get_current_user_id("system")
                )
                self.uow.session.add(hist)

                # Add section history record
                sec_hist = StudentSectionHistoryDB(
                    id=str(uuid.uuid4()),
                    tenant_id=self._get_tenant_id(),
                    student_id=sid,
                    section_id=target_section_id,
                    assigned_at=datetime.utcnow()
                )
                self.uow.session.add(sec_hist)
                results.append(sid)
            self.uow.commit()
        return [self.get(sid) for sid in results if self.get(sid)]

    def transfer_class(self, id: str, target_section_id: str) -> Optional[StudentResponse]:
        student_res = self.update(id, StudentUpdate(section_id=target_section_id))
        if student_res:
            with self.uow:
                hist = StudentSectionHistoryDB(
                    id=str(uuid.uuid4()),
                    tenant_id=self._get_tenant_id(),
                    student_id=id,
                    section_id=target_section_id,
                    assigned_at=datetime.utcnow()
                )
                self.uow.session.add(hist)
                self.uow.commit()
        return student_res


    def add_guardian(self, student_id: str, dto: GuardianStudentCreate) -> Optional[GuardianStudentResponse]:
        with self.uow:
            student_repo = BaseRepository(self.uow.session, StudentDB)
            student = student_repo.get_by_id(student_id)
            if not student:
                return None
                
            guardian_repo = BaseRepository(self.uow.session, GuardianDB)
            guardian = guardian_repo.get_by_id(dto.guardian_id)
            if not guardian:
                return None

            repo = BaseRepository(self.uow.session, GuardianStudentRelationDB)
            entity = GuardianStudentRelationDB(
                student_id=student_id,
                guardian_id=dto.guardian_id,
                relationship_type=dto.relationship_type,
                is_primary=dto.is_primary or False,
                tenant_id=self._get_tenant_id()
            )
            repo.add(entity)
            self.uow.commit()
            return GuardianStudentResponse.model_validate(entity)

    def remove_guardian(self, student_id: str, guardian_id: str) -> bool:
        with self.uow:
            entity = self.uow.session.query(GuardianStudentRelationDB).filter_by(student_id=student_id, guardian_id=guardian_id).first()
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

    def set_primary_guardian(self, student_id: str, guardian_id: str) -> bool:
        with self.uow:
            relationships = self.uow.session.query(GuardianStudentRelationDB).filter_by(student_id=student_id).all()
            if not any(r.guardian_id == guardian_id for r in relationships):
                return False
                
            for r in relationships:
                if r.guardian_id == guardian_id:
                    r.is_primary = True
                else:
                    r.is_primary = False
            self.uow.commit()
            return True

    def get_guardians(self, student_id: str) -> List[GuardianStudentResponse]:
        with self.uow:
            relationships = self.uow.session.query(GuardianStudentRelationDB).filter_by(student_id=student_id).all()
            return [GuardianStudentResponse.model_validate(r) for r in relationships]

    # Emergency Contact
    def add_emergency_contact(self, student_id: str, dto: EmergencyContactCreate) -> Optional[EmergencyContactResponse]:
        with self.uow:
            student_repo = BaseRepository(self.uow.session, StudentDB)
            student = student_repo.get_by_id(student_id)
            if not student:
                return None
                
            repo = BaseRepository(self.uow.session, StudentEmergencyContactDB)
            entity = StudentEmergencyContactDB(
                student_id=student_id,
                name=dto.name,
                relationship_type=dto.relationship_type,
                phone=dto.phone,
                tenant_id=self._get_tenant_id()
            )
            repo.add(entity)
            self.uow.commit()
            return EmergencyContactResponse.model_validate(entity)

class GuardianService:
    def __init__(self, uow: UnitOfWork, tenant_context=None):
        self.uow = uow
        
    def _get_tenant_id(self) -> str:
        return get_tenant_id_or_raise()

    def create(self, dto: GuardianCreate) -> GuardianResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            data = dto.model_dump(exclude_unset=True)
            if 'tenant_id' not in data or not data['tenant_id']:
                data['tenant_id'] = self._get_tenant_id()
            entity = GuardianDB(**data)
            repo.add(entity)
            self.uow.commit()
            return GuardianResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[GuardianResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return GuardianResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[GuardianResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [GuardianResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: GuardianUpdate) -> Optional[GuardianResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            repo.update(entity)
            self.uow.commit()
            return GuardianResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

class StudentDocumentService:
    def __init__(self, uow: UnitOfWork, tenant_context=None):
        self.uow = uow
        
    def _get_tenant_id(self) -> str:
        return get_tenant_id_or_raise()

    def create(self, dto: StudentDocumentCreate) -> StudentDocumentResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            data = dto.model_dump(exclude_unset=True)
            if 'tenant_id' not in data or not data['tenant_id']:
                data['tenant_id'] = self._get_tenant_id()
            entity = StudentDocumentDB(**data)
            repo.add(entity)
            self.uow.commit()
            return StudentDocumentResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[StudentDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return StudentDocumentResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[StudentDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [StudentDocumentResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: StudentDocumentUpdate) -> Optional[StudentDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            repo.update(entity)
            self.uow.commit()
            return StudentDocumentResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True
