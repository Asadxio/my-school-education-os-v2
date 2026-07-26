import uuid
from typing import Optional, List, Dict, Any
from datetime import date, time, datetime, timedelta

from src.domain.attendance.domain.models import (
    AttendanceRecord,
    AttendanceCorrection,
    AcademicCalendarDay,
    LeaveRequest,
)
from src.domain.attendance.domain.events import (
    create_attendance_marked_event,
    create_attendance_updated_event,
)
from src.domain.attendance.infrastructure.repositories import (
    AttendanceRepository,
    AttendanceCorrectionRepository,
    AcademicCalendarRepository,
    LeaveRequestRepository,
)
from src.shared.domain.enums import (
    AttendanceStatus,
    AttendanceType,
    ApprovalStatus,
    PersonType,
    CalendarDayType,
    LeaveStatus,
)

class ValidationError(Exception):
    pass

class AttendanceService:
    def __init__(
        self,
        repository: AttendanceRepository,
        correction_repository: AttendanceCorrectionRepository,
        calendar_repository: AcademicCalendarRepository,
        leave_repository: LeaveRequestRepository,
    ):
        self.repository = repository
        self.correction_repository = correction_repository
        self.calendar_repository = calendar_repository
        self.leave_repository = leave_repository

    def mark_attendance(
        self,
        person_id: str,
        person_type: PersonType,
        date_val: date,
        status: AttendanceStatus,
        attendance_type: AttendanceType = AttendanceType.DAILY,
        remarks: Optional[str] = None,
        arrival_time: Optional[time] = None,
        departure_time: Optional[time] = None,
        academic_year_id: Optional[str] = None,
        session_id: Optional[str] = None,
        campus_id: Optional[str] = None,
        class_id: Optional[str] = None,
        section_id: Optional[str] = None,
        period_id: Optional[str] = None,
        correlation_id: str = "system",
    ) -> AttendanceRecord:
        # Validate against Academic Calendar
        cal_day = self.calendar_repository.get_by_date(date_val)
        if cal_day and cal_day.day_type in [CalendarDayType.HOLIDAY, CalendarDayType.WEEKEND, CalendarDayType.EMERGENCY_CLOSURE]:
            raise ValidationError(f"Cannot mark attendance on a non-working day: {date_val} ({cal_day.day_type.value})")

        # Check existing records to prevent duplicates on the same date/period
        existing = self.repository.query_records(
            date_from=date_val,
            date_to=date_val,
            person_id=person_id,
            person_type=person_type,
        )
        if existing:
            # If DAILY type, only one daily record is allowed
            if attendance_type == AttendanceType.DAILY:
                raise ValidationError(f"Daily attendance already marked for {person_id} on {date_val}")

        record_id = str(uuid.uuid4())
        record = AttendanceRecord(
            id=record_id,
            person_id=person_id,
            person_type=person_type,
            date=date_val,
            status=status,
            attendance_type=attendance_type,
            remarks=remarks,
            arrival_time=arrival_time,
            departure_time=departure_time,
            approval_status=ApprovalStatus.APPROVED,  # direct marks are auto-approved
            academic_year_id=academic_year_id,
            session_id=session_id,
            campus_id=campus_id,
            class_id=class_id,
            section_id=section_id,
            period_id=period_id,
        )

        event = create_attendance_marked_event(
            attendance_id=record_id,
            person_id=person_id,
            person_type=person_type,
            date=date_val.isoformat(),
            status=status,
            correlation_id=correlation_id,
        )

        self.repository.save(record, event)
        return record

    def mark_attendance_bulk(
        self,
        records_data: List[Dict[str, Any]],
        correlation_id: str = "system",
    ) -> List[AttendanceRecord]:
        """
        Saves multiple attendance records in a single transaction with rollback safety.
        """
        records: List[AttendanceRecord] = []
        events = []

        for data in records_data:
            date_val = data["date"]
            # Validate calendar day type
            cal_day = self.calendar_repository.get_by_date(date_val)
            if cal_day and cal_day.day_type in [CalendarDayType.HOLIDAY, CalendarDayType.WEEKEND, CalendarDayType.EMERGENCY_CLOSURE]:
                raise ValidationError(f"Cannot mark attendance on a non-working day: {date_val} ({cal_day.day_type.value})")

            record_id = str(uuid.uuid4())
            record = AttendanceRecord(
                id=record_id,
                person_id=data["person_id"],
                person_type=data["person_type"],
                date=date_val,
                status=data["status"],
                attendance_type=data.get("attendance_type", AttendanceType.DAILY),
                remarks=data.get("remarks"),
                arrival_time=data.get("arrival_time"),
                departure_time=data.get("departure_time"),
                approval_status=ApprovalStatus.APPROVED,
                academic_year_id=data.get("academic_year_id"),
                session_id=data.get("session_id"),
                campus_id=data.get("campus_id"),
                class_id=data.get("class_id"),
                section_id=data.get("section_id"),
                period_id=data.get("period_id"),
            )
            records.append(record)

            event = create_attendance_marked_event(
                attendance_id=record_id,
                person_id=data["person_id"],
                person_type=data["person_type"],
                date=date_val.isoformat(),
                status=data["status"],
                correlation_id=correlation_id,
            )
            events.append(event)

        self.repository.save_bulk(records, events)
        return records

    def get_attendance(self, record_id: str) -> Optional[AttendanceRecord]:
        return self.repository.get_by_id(record_id)

    def list_attendance(self) -> List[AttendanceRecord]:
        return self.repository.list_all()

    def update_attendance(
        self,
        record_id: str,
        status: AttendanceStatus,
        remarks: Optional[str] = None,
        arrival_time: Optional[time] = None,
        departure_time: Optional[time] = None,
        correlation_id: str = "system",
    ) -> Optional[AttendanceRecord]:
        record = self.repository.get_by_id(record_id)
        if not record:
            return None

        # Enforce 48-hour lock on modifications
        elapsed_limit = datetime.utcnow().date() - timedelta(days=2)
        if record.date < elapsed_limit:
            raise ValidationError(
                f"Attendance locks after 48 hours (Marked date: {record.date}). Please submit a correction request instead."
            )

        record.status = status
        if remarks is not None:
            record.remarks = remarks
        if arrival_time is not None:
            record.arrival_time = arrival_time
        if departure_time is not None:
            record.departure_time = departure_time

        event = create_attendance_updated_event(
            attendance_id=record_id,
            person_id=record.person_id,
            person_type=record.person_type,
            date=record.date.isoformat(),
            status=status,
            correlation_id=correlation_id,
        )

        self.repository.save(record, event)
        return record

    def delete_attendance(self, record_id: str) -> bool:
        return self.repository.delete(record_id)

    def search_records(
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
        return self.repository.query_records(
            date_from=date_from,
            date_to=date_to,
            person_id=person_id,
            person_type=person_type,
            status=status,
            class_id=class_id,
            section_id=section_id,
            campus_id=campus_id,
            limit=limit,
            skip=skip,
        )

    # Attendance Corrections
    def submit_correction(
        self,
        attendance_record_id: str,
        new_status: AttendanceStatus,
        reason: str,
        correlation_id: str = "system",
    ) -> AttendanceCorrection:
        record = self.repository.get_by_id(attendance_record_id)
        if not record:
            raise ValidationError("Referenced attendance record does not exist")

        corr_id = str(uuid.uuid4())
        correction = AttendanceCorrection(
            id=corr_id,
            attendance_record_id=attendance_record_id,
            old_status=record.status,
            new_status=new_status,
            reason=reason,
            status=ApprovalStatus.PENDING,
        )
        self.correction_repository.save(correction)
        return correction

    def approve_correction(
        self,
        correction_id: str,
        approved_by: str,
        correlation_id: str = "system",
    ) -> AttendanceCorrection:
        corr = self.correction_repository.get_by_id(correction_id)
        if not corr:
            raise ValidationError("Correction request not found")

        if corr.status != ApprovalStatus.PENDING:
            raise ValidationError("Correction is already processed")

        # Update correction status
        corr.status = ApprovalStatus.APPROVED
        corr.approved_by = approved_by
        corr.approved_at = datetime.utcnow()
        self.correction_repository.save(corr)

        # Update referenced attendance record
        record = self.repository.get_by_id(corr.attendance_record_id)
        if record:
            record.status = corr.new_status
            record.remarks = f"Corrected to {corr.new_status.value} (Correction Request: {corr.id}). Reason: {corr.reason}"
            # Force update bypasses the 48h limit as it was approved via workflow
            event = create_attendance_updated_event(
                attendance_id=record.id,
                person_id=record.person_id,
                person_type=record.person_type,
                date=record.date.isoformat(),
                status=record.status,
                correlation_id=correlation_id,
            )
            self.repository.save(record, event)

        return corr

    def reject_correction(
        self,
        correction_id: str,
        approved_by: str,
    ) -> AttendanceCorrection:
        corr = self.correction_repository.get_by_id(correction_id)
        if not corr:
            raise ValidationError("Correction request not found")

        if corr.status != ApprovalStatus.PENDING:
            raise ValidationError("Correction is already processed")

        corr.status = ApprovalStatus.REJECTED
        corr.approved_by = approved_by
        corr.approved_at = datetime.utcnow()
        self.correction_repository.save(corr)
        return corr

    def list_pending_corrections(self) -> List[AttendanceCorrection]:
        return self.correction_repository.list_pending()

    # Academic Calendar Day Settings
    def configure_calendar_day(
        self,
        date_val: date,
        day_type: CalendarDayType,
        name: Optional[str] = None,
    ) -> AcademicCalendarDay:
        cal_id = str(uuid.uuid4())
        cal_day = AcademicCalendarDay(
            id=cal_id,
            date=date_val,
            day_type=day_type,
            name=name,
        )
        self.calendar_repository.save(cal_day)
        
        # Invalidate cache
        from src.shared.caching.redis import redis_client
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id() or "unknown"
        cache_key = f"calendar:day:{tenant_id}:{date_val.isoformat()}"
        if redis_client:
            try:
                redis_client.delete(cache_key)
            except Exception as e:
                logger.error(f"Redis delete calendar error: {e}")
                
        return cal_day

    def get_calendar_day(self, target_date: date) -> Optional[AcademicCalendarDay]:
        from src.shared.caching.redis import redis_client, single_flight
        import json
        from src.shared.auth.tenant import TenantContext
        
        tenant_id = TenantContext.get_tenant_id() or "unknown"
        cache_key = f"calendar:day:{tenant_id}:{target_date.isoformat()}"
        
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return AcademicCalendarDay(
                        id=data["id"],
                        date=date.fromisoformat(data["date"]),
                        day_type=CalendarDayType(data["day_type"]),
                        name=data["name"],
                        version=data["version"]
                    )
            except Exception as e:
                logger.error(f"Redis get calendar error: {e}")
                
        # Protect database from cache stampede using single-flight request coalescing
        def _fetch_from_db():
            return self.calendar_repository.get_by_date(target_date)
            
        res = single_flight.execute(cache_key, _fetch_from_db)
        
        if redis_client and res:
            try:
                data = {
                    "id": res.id,
                    "date": res.date.isoformat(),
                    "day_type": res.day_type.value,
                    "name": res.name,
                    "version": res.version
                }
                redis_client.setex(cache_key, 3600, json.dumps(data))
            except Exception as e:
                logger.error(f"Redis set calendar error: {e}")
        return res

    # Leave Management
    def submit_leave_request(
        self,
        person_id: str,
        person_type: PersonType,
        start_date: date,
        end_date: date,
        reason: Optional[str] = None,
    ) -> LeaveRequest:
        if start_date > end_date:
            raise ValidationError("Start date cannot be after end date")

        leave_id = str(uuid.uuid4())
        req = LeaveRequest(
            id=leave_id,
            person_id=person_id,
            person_type=person_type,
            start_date=start_date,
            end_date=end_date,
            status=LeaveStatus.SUBMITTED,
            reason=reason,
        )
        self.leave_repository.save(req)
        return req

    def approve_leave_request(
        self,
        leave_id: str,
        approved_by: str,
        correlation_id: str = "system",
    ) -> LeaveRequest:
        req = self.leave_repository.get_by_id(leave_id)
        if not req:
            raise ValidationError("Leave request not found")

        if req.status != LeaveStatus.SUBMITTED:
            raise ValidationError("Leave request is already processed")

        req.status = LeaveStatus.APPROVED
        req.approved_by = approved_by
        req.approved_at = datetime.utcnow()
        self.leave_repository.save(req)

        # Propagate "LEAVE" status to attendance records for all dates in the range
        current_date = req.start_date
        records: List[AttendanceRecord] = []
        events = []

        while current_date <= req.end_date:
            # Skip calendar holiday verification as leaves can span holidays
            # Search if attendance record already exists for this date
            existing = self.repository.query_records(
                date_from=current_date,
                date_to=current_date,
                person_id=req.person_id,
                person_type=req.person_type,
            )

            record_id = existing[0].id if existing else str(uuid.uuid4())
            record = AttendanceRecord(
                id=record_id,
                person_id=req.person_id,
                person_type=req.person_type,
                date=current_date,
                status=AttendanceStatus.LEAVE,
                attendance_type=AttendanceType.DAILY,
                remarks=f"Auto-sync from Approved Leave Request {req.id}",
                approval_status=ApprovalStatus.APPROVED,
            )
            records.append(record)

            event = create_attendance_marked_event(
                attendance_id=record_id,
                person_id=req.person_id,
                person_type=req.person_type,
                date=current_date.isoformat(),
                status=AttendanceStatus.LEAVE,
                correlation_id=correlation_id,
            )
            events.append(event)

            current_date += timedelta(days=1)

        self.repository.save_bulk(records, events)
        return req

    def reject_leave_request(
        self,
        leave_id: str,
        approved_by: str,
    ) -> LeaveRequest:
        req = self.leave_repository.get_by_id(leave_id)
        if not req:
            raise ValidationError("Leave request not found")

        if req.status != LeaveStatus.SUBMITTED:
            raise ValidationError("Leave request is already processed")

        req.status = LeaveStatus.REJECTED
        req.approved_by = approved_by
        req.approved_at = datetime.utcnow()
        self.leave_repository.save(req)
        return req

    def list_pending_leaves(self) -> List[LeaveRequest]:
        return self.leave_repository.list_pending()

