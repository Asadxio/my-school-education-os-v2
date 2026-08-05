from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import date, time, datetime
from typing import List, Optional
import json

from src.domain.attendance.domain.models import (
    AttendanceRecord,
    AttendanceCorrection,
    AcademicCalendarDay,
    LeaveRequest,
)
from src.domain.attendance.infrastructure.models import (
    AttendanceModel,
    AttendanceCorrectionModel,
    AcademicCalendarModel,
    LeaveRequestModel,
    AttendanceDeviceQueueModel,
)
from src.shared.events.outbox import OutboxMessage
from src.shared.events.envelope import EventEnvelope
from src.shared.auth.tenant import TenantContext
from src.shared.domain.enums import (
    AttendanceStatus,
    AttendanceType,
    ApprovalStatus,
    PersonType,
    CalendarDayType,
    LeaveStatus,
)

class AttendanceRepository:
    def __init__(self, session: Session):
        self.session = session

    def _to_domain(self, m: AttendanceModel) -> AttendanceRecord:
        return AttendanceRecord(
            id=m.id,
            person_id=m.person_id,
            person_type=m.person_type,
            date=m.date,
            status=m.status,
            attendance_type=m.attendance_type,
            remarks=m.remarks,
            arrival_time=m.arrival_time,
            departure_time=m.departure_time,
            approval_status=m.approval_status,
            approved_by=m.approved_by,
            approved_at=m.approved_at,
            academic_year_id=m.academic_year_id,
            session_id=m.session_id,
            campus_id=m.campus_id,
            class_id=m.class_id,
            section_id=m.section_id,
            period_id=m.period_id,
            version=m.version,
        )

    def save(self, record: AttendanceRecord, event: Optional[EventEnvelope] = None):
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(AttendanceModel).filter(
            AttendanceModel.id == record.id,
            AttendanceModel.tenant_id == tenant_id
        ).first()

        if not model:
            model = AttendanceModel(id=record.id, tenant_id=tenant_id)
            self.session.add(model)

        model.person_id = record.person_id
        model.person_type = record.person_type
        model.date = record.date
        model.attendance_type = record.attendance_type
        model.status = record.status
        model.remarks = record.remarks
        model.arrival_time = record.arrival_time
        model.departure_time = record.departure_time
        model.approval_status = record.approval_status
        model.approved_by = record.approved_by
        model.approved_at = record.approved_at
        model.academic_year_id = record.academic_year_id
        model.session_id = record.session_id
        model.campus_id = record.campus_id
        model.class_id = record.class_id
        model.section_id = record.section_id
        model.period_id = record.period_id

        if event:
            outbox_msg = OutboxMessage(
                id=event.metadata.event_id,
                topic=event.topic,
                event_type=event.event_type,
                payload=json.loads(event.json())
            )
            self.session.add(outbox_msg)

        self.session.commit()

    def save_bulk(self, records: List[AttendanceRecord], events: Optional[List[EventEnvelope]] = None):
        """
        Saves up to 1000+ attendance records in a single transaction with rollback safety.
        """
        tenant_id = TenantContext.get_tenant_id()
        try:
            for r in records:
                model = self.session.query(AttendanceModel).filter(
                    AttendanceModel.id == r.id,
                    AttendanceModel.tenant_id == tenant_id
                ).first()

                if not model:
                    model = AttendanceModel(id=r.id, tenant_id=tenant_id)
                    self.session.add(model)

                model.person_id = r.person_id
                model.person_type = r.person_type
                model.date = r.date
                model.attendance_type = r.attendance_type
                model.status = r.status
                model.remarks = r.remarks
                model.arrival_time = r.arrival_time
                model.departure_time = r.departure_time
                model.approval_status = r.approval_status
                model.approved_by = r.approved_by
                model.approved_at = r.approved_at
                model.academic_year_id = r.academic_year_id
                model.session_id = r.session_id
                model.campus_id = r.campus_id
                model.class_id = r.class_id
                model.section_id = r.section_id
                model.period_id = r.period_id

            if events:
                for event in events:
                    outbox_msg = OutboxMessage(
                        id=event.metadata.event_id,
                        topic=event.topic,
                        event_type=event.event_type,
                        payload=json.loads(event.json())
                    )
                    self.session.add(outbox_msg)

            self.session.commit()
        except Exception as e:
            self.session.rollback()
            raise e

    def get_by_id(self, attendance_id: str) -> Optional[AttendanceRecord]:
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(AttendanceModel).filter(
            AttendanceModel.id == attendance_id,
            AttendanceModel.tenant_id == tenant_id
        ).first()

        if not model:
            return None
        return self._to_domain(model)

    def list_all(self) -> list[AttendanceRecord]:
        tenant_id = TenantContext.get_tenant_id()
        models = self.session.query(AttendanceModel).filter(
            AttendanceModel.tenant_id == tenant_id
        ).all()
        return [self._to_domain(m) for m in models]

    def delete(self, attendance_id: str) -> bool:
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(AttendanceModel).filter(
            AttendanceModel.id == attendance_id,
            AttendanceModel.tenant_id == tenant_id
        ).first()

        if not model:
            return False

        self.session.delete(model)
        self.session.commit()
        return True

    def query_records(
        self,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        person_id: Optional[str] = None,
        person_type: Optional[PersonType] = None,
        status: Optional[AttendanceStatus] = None,
        class_id: Optional[str] = None,
        section_id: Optional[str] = None,
        campus_id: Optional[str] = None,
        limit: int = 100,
        skip: int = 0,
    ) -> List[AttendanceRecord]:
        tenant_id = TenantContext.get_tenant_id()
        q = self.session.query(AttendanceModel).filter(
            AttendanceModel.tenant_id == tenant_id
        )

        if date_from:
            q = q.filter(AttendanceModel.date >= date_from)
        if date_to:
            q = q.filter(AttendanceModel.date <= date_to)
        if person_id:
            q = q.filter(AttendanceModel.person_id == person_id)
        if person_type:
            q = q.filter(AttendanceModel.person_type == person_type)
        if status:
            q = q.filter(AttendanceModel.status == status)
        if class_id:
            q = q.filter(AttendanceModel.class_id == class_id)
        if section_id:
            q = q.filter(AttendanceModel.section_id == section_id)
        if campus_id:
            q = q.filter(AttendanceModel.campus_id == campus_id)

        models = q.order_by(AttendanceModel.date.desc()).offset(skip).limit(limit).all()
        return [self._to_domain(m) for m in models]


class AttendanceCorrectionRepository:
    def __init__(self, session: Session):
        self.session = session

    def _to_domain(self, m: AttendanceCorrectionModel) -> AttendanceCorrection:
        return AttendanceCorrection(
            id=m.id,
            attendance_record_id=m.attendance_record_id,
            old_status=m.old_status,
            new_status=m.new_status,
            reason=m.reason,
            requested_by=m.requested_by,
            status=m.status,
            approved_by=m.approved_by,
            approved_at=m.approved_at,
            version=m.version,
        )

    def save(self, record: AttendanceCorrection):
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(AttendanceCorrectionModel).filter(
            AttendanceCorrectionModel.id == record.id,
            AttendanceCorrectionModel.tenant_id == tenant_id
        ).first()

        if not model:
            model = AttendanceCorrectionModel(id=record.id, tenant_id=tenant_id)
            self.session.add(model)

        model.attendance_record_id = record.attendance_record_id
        model.old_status = record.old_status
        model.new_status = record.new_status
        model.reason = record.reason
        model.requested_by = record.requested_by
        model.status = record.status
        model.approved_by = record.approved_by
        model.approved_at = record.approved_at

        self.session.commit()

    def get_by_id(self, correction_id: str) -> Optional[AttendanceCorrection]:
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(AttendanceCorrectionModel).filter(
            AttendanceCorrectionModel.id == correction_id,
            AttendanceCorrectionModel.tenant_id == tenant_id
        ).first()

        if not model:
            return None
        return self._to_domain(model)

    def list_pending(self) -> List[AttendanceCorrection]:
        tenant_id = TenantContext.get_tenant_id()
        models = self.session.query(AttendanceCorrectionModel).filter(
            AttendanceCorrectionModel.tenant_id == tenant_id,
            AttendanceCorrectionModel.status == ApprovalStatus.PENDING
        ).all()
        return [self._to_domain(m) for m in models]


class AcademicCalendarRepository:
    def __init__(self, session: Session):
        self.session = session

    def _to_domain(self, m: AcademicCalendarModel) -> AcademicCalendarDay:
        return AcademicCalendarDay(
            id=m.id,
            date=m.date,
            day_type=m.day_type,
            name=m.name,
            version=m.version,
        )

    def save(self, record: AcademicCalendarDay):
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(AcademicCalendarModel).filter(
            AcademicCalendarModel.date == record.date,
            AcademicCalendarModel.tenant_id == tenant_id
        ).first()

        if not model:
            model = AcademicCalendarModel(id=record.id, date=record.date, tenant_id=tenant_id)
            self.session.add(model)

        model.day_type = record.day_type
        model.name = record.name

        self.session.commit()

    def get_by_date(self, target_date: date) -> Optional[AcademicCalendarDay]:
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(AcademicCalendarModel).filter(
            AcademicCalendarModel.date == target_date,
            AcademicCalendarModel.tenant_id == tenant_id
        ).first()

        if not model:
            return None
        return self._to_domain(model)

    def list_range(self, start: date, end: date) -> List[AcademicCalendarDay]:
        tenant_id = TenantContext.get_tenant_id()
        models = self.session.query(AcademicCalendarModel).filter(
            AcademicCalendarModel.tenant_id == tenant_id,
            AcademicCalendarModel.date >= start,
            AcademicCalendarModel.date <= end
        ).all()
        return [self._to_domain(m) for m in models]


class LeaveRequestRepository:
    def __init__(self, session: Session):
        self.session = session

    def _to_domain(self, m: LeaveRequestModel) -> LeaveRequest:
        return LeaveRequest(
            id=m.id,
            person_id=m.person_id,
            person_type=m.person_type,
            start_date=m.start_date,
            end_date=m.end_date,
            status=m.status,
            reason=m.reason,
            approved_by=m.approved_by,
            approved_at=m.approved_at,
            version=m.version,
        )

    def save(self, record: LeaveRequest):
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(LeaveRequestModel).filter(
            LeaveRequestModel.id == record.id,
            LeaveRequestModel.tenant_id == tenant_id
        ).first()

        if not model:
            model = LeaveRequestModel(id=record.id, tenant_id=tenant_id)
            self.session.add(model)

        model.person_id = record.person_id
        model.person_type = record.person_type
        model.start_date = record.start_date
        model.end_date = record.end_date
        model.status = record.status
        model.reason = record.reason
        model.approved_by = record.approved_by
        model.approved_at = record.approved_at

        self.session.commit()

    def get_by_id(self, leave_id: str) -> Optional[LeaveRequest]:
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(LeaveRequestModel).filter(
            LeaveRequestModel.id == leave_id,
            LeaveRequestModel.tenant_id == tenant_id
        ).first()

        if not model:
            return None
        return self._to_domain(model)

    def list_pending(self) -> List[LeaveRequest]:
        tenant_id = TenantContext.get_tenant_id()
        models = self.session.query(LeaveRequestModel).filter(
            LeaveRequestModel.tenant_id == tenant_id,
            LeaveRequestModel.status == LeaveStatus.SUBMITTED
        ).all()
        return [self._to_domain(m) for m in models]


class AttendanceDeviceQueueRepository:
    def __init__(self, session: Session):
        self.session = session

    def save(self, model: AttendanceDeviceQueueModel) -> AttendanceDeviceQueueModel:
        self.session.add(model)
        self.session.commit()
        return model

    def get_pending(self, limit: int = 100) -> List[AttendanceDeviceQueueModel]:
        tenant_id = TenantContext.get_tenant_id()
        return (
            self.session.query(AttendanceDeviceQueueModel)
            .filter(
                AttendanceDeviceQueueModel.tenant_id == tenant_id,
                AttendanceDeviceQueueModel.sync_status == "PENDING"
            )
            .limit(limit)
            .all()
        )

