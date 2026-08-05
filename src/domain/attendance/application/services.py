import uuid
import logging
import time as time_lib
from typing import Optional, List, Dict, Any
from datetime import date, time, datetime, timedelta

logger = logging.getLogger(__name__)

from src.domain.attendance.domain.models import (
    AttendanceRecord,
    AttendanceCorrection,
    AcademicCalendarDay,
    LeaveRequest,
)
from src.domain.attendance.domain.events import (
    create_attendance_marked_event,
    create_attendance_updated_event,
    create_attendance_corrected_event,
    create_attendance_late_event,
    create_attendance_absent_event,
    create_attendance_device_offline_event,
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

from src.shared.auth.tenant import TenantContext, UserContext
try:
    from src.shared.observability.middleware import get_request_id, get_correlation_id
except ImportError:
    def get_request_id(): return None
    def get_correlation_id(): return None

def _log_write_operation(
    operation: str,
    status: str,
    entity_type: str,
    entity_id: str,
    start_time: float,
    tenant_id: Optional[str] = None
):
    duration_ms = (time_lib.time() - start_time) * 1000
    t_id = tenant_id or TenantContext.get_tenant_id()
    u_id = UserContext.get_user_id() or "system"
    req_id = get_request_id() or "unknown"
    corr_id = get_correlation_id() or "unknown"
    logger.info(
        f"Attendance Engine write operation '{operation}' completed with status '{status}' in {duration_ms:.2f}ms",
        extra={
            "tenant_id": t_id,
            "user_id": u_id,
            "request_id": req_id,
            "correlation_id": corr_id,
            "operation": operation,
            "duration_ms": duration_ms,
            "status": status,
            "entity_type": entity_type,
            "entity_id": entity_id,
        }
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
        raise ValidationError(
            "Direct edits of attendance records are disabled. Please submit a correction request instead."
        )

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
    def request_attendance_correction(
        self,
        attendance_record_id: str,
        new_status: AttendanceStatus,
        reason: str,
        requested_by: str,
        correlation_id: str = "system",
    ) -> AttendanceCorrection:
        start_time = time_lib.time()
        try:
            record = self.repository.get_by_id(attendance_record_id)
            if not record:
                raise ValidationError("Referenced attendance record does not exist")

            # Enforce 48-hour correction window
            limit_date = datetime.utcnow().date() - timedelta(days=2)
            if record.date < limit_date:
                raise ValidationError("Correction requests can only be submitted within 48 hours of the attendance date.")

            corr_id = str(uuid.uuid4())
            correction = AttendanceCorrection(
                id=corr_id,
                attendance_record_id=attendance_record_id,
                old_status=record.status,
                new_status=new_status,
                reason=reason,
                requested_by=requested_by,
                status=ApprovalStatus.PENDING,
            )
            self.correction_repository.save(correction)
            _log_write_operation(
                operation="REQUEST_CORRECTION",
                status="SUCCESS",
                entity_type="attendance_correction",
                entity_id=corr_id,
                start_time=start_time
            )
            return correction
        except Exception as e:
            _log_write_operation(
                operation="REQUEST_CORRECTION",
                status="FAILED",
                entity_type="attendance_correction",
                entity_id="unknown",
                start_time=start_time
            )
            raise

    def submit_correction(
        self,
        attendance_record_id: str,
        new_status: AttendanceStatus,
        reason: str,
        correlation_id: str = "system",
    ) -> AttendanceCorrection:
        # Backward compatibility routing to the new request workflow
        return self.request_attendance_correction(
            attendance_record_id=attendance_record_id,
            new_status=new_status,
            reason=reason,
            requested_by="system",
            correlation_id=correlation_id
        )

    def approve_attendance_correction(
        self,
        correction_id: str,
        approved_by: str,
        correlation_id: str = "system",
    ) -> AttendanceCorrection:
        start_time = time_lib.time()
        import json
        try:
            corr = self.correction_repository.get_by_id(correction_id)
            if not corr:
                raise ValidationError("Correction request not found")

            if corr.status != ApprovalStatus.PENDING:
                raise ValidationError("Correction is already processed")

            corr.status = ApprovalStatus.APPROVED
            corr.approved_by = approved_by
            corr.approved_at = datetime.utcnow()
            self.correction_repository.save(corr)

            # Keep original record intact:
            # 1. Soft-delete the original attendance record
            record = self.repository.get_by_id(corr.attendance_record_id)
            if not record:
                raise ValidationError("Original attendance record not found")

            if not hasattr(self.repository, "session"):
                # Handle MockRepository in Unit Tests
                self.repository.delete(record.id)
                new_record = AttendanceRecord(
                    id=str(uuid.uuid4()),
                    person_id=record.person_id,
                    person_type=record.person_type,
                    date=record.date,
                    status=corr.new_status,
                    remarks=f"Corrected from {corr.old_status.value} to {corr.new_status.value}. Reason: {corr.reason}",
                    arrival_time=record.arrival_time,
                    departure_time=record.departure_time,
                    approval_status=ApprovalStatus.APPROVED,
                    approved_by=approved_by,
                    approved_at=corr.approved_at,
                    academic_year_id=record.academic_year_id,
                    session_id=record.session_id,
                    campus_id=record.campus_id,
                    class_id=record.class_id,
                    section_id=record.section_id,
                    period_id=record.period_id,
                )
                event = create_attendance_corrected_event(
                    correction_id=corr.id,
                    attendance_id=record.id,
                    old_status=corr.old_status,
                    new_status=corr.new_status,
                    reason=corr.reason,
                    requested_by=corr.requested_by,
                    approved_by=approved_by,
                    correlation_id=correlation_id
                )
                self.repository.save(new_record, event)
                
                _log_write_operation(
                    operation="APPROVE_CORRECTION",
                    status="SUCCESS",
                    entity_type="attendance_correction",
                    entity_id=correction_id,
                    start_time=start_time
                )
                return corr

            tenant_id = TenantContext.get_tenant_id()
            
            # Fetch original model using session to soft-delete
            from src.domain.attendance.infrastructure.models import AttendanceModel
            old_model = self.repository.session.query(AttendanceModel).filter(
                AttendanceModel.id == record.id,
                AttendanceModel.tenant_id == tenant_id
            ).first()
            
            if old_model:
                old_model.is_deleted = True
                old_model.deleted_at = datetime.utcnow()
                old_model.deleted_by = approved_by

            # 2. Insert new corrected record
            from src.shared.events.outbox import OutboxMessage
            new_record_id = str(uuid.uuid4())
            new_record = AttendanceModel(
                id=new_record_id,
                tenant_id=tenant_id,
                person_id=record.person_id,
                person_type=record.person_type,
                date=record.date,
                attendance_type=record.attendance_type,
                status=corr.new_status,
                remarks=f"Corrected from {corr.old_status.value} to {corr.new_status.value}. Reason: {corr.reason}",
                arrival_time=record.arrival_time,
                departure_time=record.departure_time,
                approval_status=ApprovalStatus.APPROVED,
                approved_by=approved_by,
                approved_at=corr.approved_at,
                academic_year_id=record.academic_year_id,
                session_id=record.session_id,
                campus_id=record.campus_id,
                class_id=record.class_id,
                section_id=record.section_id,
                period_id=record.period_id,
                created_at=datetime.utcnow()
            )
            self.repository.session.add(new_record)

            # Publish event AttendanceCorrected
            event = create_attendance_corrected_event(
                correction_id=corr.id,
                attendance_id=record.id,
                old_status=corr.old_status,
                new_status=corr.new_status,
                reason=corr.reason,
                requested_by=corr.requested_by,
                approved_by=approved_by,
                correlation_id=correlation_id
            )
            outbox_msg = OutboxMessage(
                id=event.metadata.event_id,
                topic=event.topic,
                event_type=event.event_type,
                payload=json.loads(event.json())
            )
            self.repository.session.add(outbox_msg)
            self.repository.session.commit()

            _log_write_operation(
                operation="APPROVE_CORRECTION",
                status="SUCCESS",
                entity_type="attendance_correction",
                entity_id=correction_id,
                start_time=start_time
            )
            return corr
        except Exception as e:
            if hasattr(self.repository, "session"):
                self.repository.session.rollback()
            _log_write_operation(
                operation="APPROVE_CORRECTION",
                status="FAILED",
                entity_type="attendance_correction",
                entity_id=correction_id,
                start_time=start_time
            )
            raise

    def approve_correction(
        self,
        correction_id: str,
        approved_by: str,
        correlation_id: str = "system",
    ) -> AttendanceCorrection:
        # Route legacy approve_correction to approve_attendance_correction
        return self.approve_attendance_correction(
            correction_id=correction_id,
            approved_by=approved_by,
            correlation_id=correlation_id
        )

    def reject_attendance_correction(
        self,
        correction_id: str,
        rejected_by: str,
        correlation_id: str = "system",
    ) -> AttendanceCorrection:
        start_time = time_lib.time()
        try:
            corr = self.correction_repository.get_by_id(correction_id)
            if not corr:
                raise ValidationError("Correction request not found")

            if corr.status != ApprovalStatus.PENDING:
                raise ValidationError("Correction is already processed")

            corr.status = ApprovalStatus.REJECTED
            corr.approved_by = rejected_by
            corr.approved_at = datetime.utcnow()
            self.correction_repository.save(corr)

            _log_write_operation(
                operation="REJECT_CORRECTION",
                status="SUCCESS",
                entity_type="attendance_correction",
                entity_id=correction_id,
                start_time=start_time
            )
            return corr
        except Exception as e:
            _log_write_operation(
                operation="REJECT_CORRECTION",
                status="FAILED",
                entity_type="attendance_correction",
                entity_id=correction_id,
                start_time=start_time
            )
            raise

    def reject_correction(
        self,
        correction_id: str,
        approved_by: str,
    ) -> AttendanceCorrection:
        # Route legacy reject_correction to reject_attendance_correction
        return self.reject_attendance_correction(
            correction_id=correction_id,
            rejected_by=approved_by
        )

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

    def sync_offline_device_logs(
        self,
        device_id: str,
        logs: List[Dict[str, Any]],
        chunk_size: int = 100,
        correlation_id: str = "device_sync"
    ) -> Dict[str, Any]:
        """
        Deduplicates, enqueues, and syncs offline device attendance scan logs.
        Logs should contain: scan_sequence, rfid_card_id, scan_time, tenant_id.
        Processes in transaction chunks.
        """
        start_time = time_lib.time()
        import json
        from src.domain.attendance.infrastructure.models import AttendanceDeviceQueueModel
        from src.domain.students.infrastructure.models import StudentDB
        from src.domain.attendance.infrastructure.models import AttendanceModel
        from src.shared.events.outbox import OutboxMessage
        
        # 1. Enqueue new logs with deduplication check
        enqueued_count = 0
        skipped_count = 0
        # Track sequences seen in this batch to catch in-batch duplicates
        # before they hit the DB UNIQUE constraint
        seen_sequences: set = set()
        
        for log in logs:
            tenant_id = log["tenant_id"]
            scan_sequence = log["scan_sequence"]
            rfid_card_id = log["rfid_card_id"]
            
            # Parse scan_time if string
            scan_time_val = log["scan_time"]
            if isinstance(scan_time_val, str):
                scan_time_val = datetime.fromisoformat(scan_time_val.replace("Z", "+00:00"))
                
            # Dedup key: device + tenant + sequence
            dedup_key = (device_id, tenant_id, scan_sequence)
            
            # 1a. Check in-batch duplicate first (pre-DB check)
            if dedup_key in seen_sequences:
                skipped_count += 1
                continue
            
            # 1b. Check duplicate in persisted queue
            existing_queue = self.repository.session.query(AttendanceDeviceQueueModel).filter(
                AttendanceDeviceQueueModel.tenant_id == tenant_id,
                AttendanceDeviceQueueModel.device_id == device_id,
                AttendanceDeviceQueueModel.scan_sequence == scan_sequence
            ).first()
            
            if existing_queue:
                skipped_count += 1
                continue
            
            seen_sequences.add(dedup_key)
                
            queue_item = AttendanceDeviceQueueModel(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                device_id=device_id,
                scan_sequence=scan_sequence,
                rfid_card_id=rfid_card_id,
                scan_time=scan_time_val,
                sync_status="PENDING",
                retry_count=0,
                device_timestamp=scan_time_val
            )
            self.repository.session.add(queue_item)
            enqueued_count += 1
            
        self.repository.session.commit()
        
        # 2. Query PENDING items to process for this device
        pending_items = self.repository.session.query(AttendanceDeviceQueueModel).filter(
            AttendanceDeviceQueueModel.device_id == device_id,
            AttendanceDeviceQueueModel.sync_status == "PENDING"
        ).order_by(AttendanceDeviceQueueModel.scan_sequence.asc()).all()
        
        processed_count = 0
        failed_count = 0
        
        # Process in chunks
        for idx in range(0, len(pending_items), chunk_size):
            chunk = pending_items[idx:idx + chunk_size]
            for item in chunk:
                # Execute in tenant context of the queue item!
                with TenantContext.execute_in_tenant(item.tenant_id):
                    try:
                        # Find student by RFID
                        student = self.repository.session.query(StudentDB).filter(
                            StudentDB.rfid_card_id == item.rfid_card_id,
                            StudentDB.tenant_id == item.tenant_id
                        ).first()
                        
                        if not student:
                            raise ValidationError(f"RFID card ID {item.rfid_card_id} not mapped to any active student")
                            
                        scan_date = item.scan_time.date()
                        
                        # Check duplicate attendance for the same day
                        existing = self.repository.session.query(AttendanceModel).filter(
                            AttendanceModel.person_id == student.id,
                            AttendanceModel.date == scan_date,
                            AttendanceModel.tenant_id == item.tenant_id,
                            AttendanceModel.is_deleted == False
                        ).first()
                        
                        if not existing:
                            arrival_time = item.scan_time.time()
                            status = AttendanceStatus.PRESENT
                            is_late = False
                            
                            # Late logic: after 8:30 AM is LATE
                            if arrival_time > time(8, 30):
                                status = AttendanceStatus.LATE
                                is_late = True
                                
                            record_id = str(uuid.uuid4())
                            new_record = AttendanceModel(
                                id=record_id,
                                tenant_id=item.tenant_id,
                                person_id=student.id,
                                person_type=PersonType.STUDENT,
                                date=scan_date,
                                attendance_type=AttendanceType.DAILY,
                                status=status,
                                arrival_time=arrival_time,
                                approval_status=ApprovalStatus.APPROVED,
                                created_at=datetime.utcnow()
                            )
                            self.repository.session.add(new_record)
                            
                            # Outbox: AttendanceMarked
                            event = create_attendance_marked_event(
                                attendance_id=record_id,
                                person_id=student.id,
                                person_type=PersonType.STUDENT,
                                date=scan_date.isoformat(),
                                status=status,
                                correlation_id=correlation_id
                            )
                            self.repository.session.add(OutboxMessage(
                                id=event.metadata.event_id,
                                topic=event.topic,
                                event_type=event.event_type,
                                payload=json.loads(event.json())
                            ))
                            
                            # Outbox: AttendanceLate
                            if is_late:
                                late_event = create_attendance_late_event(
                                    attendance_id=record_id,
                                    person_id=student.id,
                                    person_type=PersonType.STUDENT,
                                    date=scan_date.isoformat(),
                                    arrival_time=arrival_time.isoformat(),
                                    correlation_id=correlation_id
                                )
                                self.repository.session.add(OutboxMessage(
                                    id=late_event.metadata.event_id,
                                    topic=late_event.topic,
                                    event_type=late_event.event_type,
                                    payload=json.loads(late_event.json())
                                ))
                                
                        # Device Offline check: log was buffered offline (> 5 mins difference)
                        item.server_timestamp = datetime.utcnow()
                        if (item.server_timestamp - item.scan_time).total_seconds() > 300:
                            offline_event = create_attendance_device_offline_event(
                                device_id=device_id,
                                last_sync_at=item.scan_time.isoformat(),
                                correlation_id=correlation_id
                            )
                            self.repository.session.add(OutboxMessage(
                                id=offline_event.metadata.event_id,
                                topic=offline_event.topic,
                                event_type=offline_event.event_type,
                                payload=json.loads(offline_event.json())
                            ))
                            
                        item.sync_status = "SYNCED"
                        item.last_sync_at = datetime.utcnow()
                        processed_count += 1
                    except Exception as err:
                        logger.error(f"Sync error for sequence {item.scan_sequence}: {str(err)}")
                        item.sync_status = "FAILED"
                        item.retry_count += 1
                        item.last_sync_at = datetime.utcnow()
                        failed_count += 1
                        
            self.repository.session.commit()
            
        _log_write_operation(
            operation="SYNC_DEVICE_LOGS",
            status="SUCCESS" if failed_count == 0 else "PARTIAL_SUCCESS",
            entity_type="attendance_device_queue",
            entity_id=device_id,
            start_time=start_time
        )
        
        return {
            "enqueued": enqueued_count,
            "skipped_duplicates": skipped_count,
            "processed": processed_count,
            "failed": failed_count
        }

    def run_absence_detection(self, date_val: date, tenant_id: str, correlation_id: str = "system"):
        """
        Scans active students and publishes AttendanceAbsent outbox messages for any without daily records.
        """
        start_time = time_lib.time()
        import json
        from src.domain.students.infrastructure.models import StudentDB
        from src.domain.attendance.infrastructure.models import AttendanceModel
        from src.shared.events.outbox import OutboxMessage
        
        absent_count = 0
        try:
            with TenantContext.execute_in_tenant(tenant_id):
                students = self.repository.session.query(StudentDB).filter(
                    StudentDB.tenant_id == tenant_id,
                    StudentDB.is_deleted == False
                ).all()
                
                for student in students:
                    existing = self.repository.session.query(AttendanceModel).filter(
                        AttendanceModel.person_id == student.id,
                        AttendanceModel.date == date_val,
                        AttendanceModel.tenant_id == tenant_id,
                        AttendanceModel.is_deleted == False
                    ).first()
                    
                    if not existing:
                        record_id = str(uuid.uuid4())
                        absent_record = AttendanceModel(
                            id=record_id,
                            tenant_id=tenant_id,
                            person_id=student.id,
                            person_type=PersonType.STUDENT,
                            date=date_val,
                            attendance_type=AttendanceType.DAILY,
                            status=AttendanceStatus.ABSENT,
                            approval_status=ApprovalStatus.APPROVED,
                            created_at=datetime.utcnow()
                        )
                        self.repository.session.add(absent_record)
                        
                        event = create_attendance_absent_event(
                            attendance_id=record_id,
                            person_id=student.id,
                            person_type=PersonType.STUDENT,
                            date=date_val.isoformat(),
                            correlation_id=correlation_id
                        )
                        self.repository.session.add(OutboxMessage(
                            id=event.metadata.event_id,
                            topic=event.topic,
                            event_type=event.event_type,
                            payload=json.loads(event.json())
                        ))
                        absent_count += 1
                        
                self.repository.session.commit()
                
            _log_write_operation(
                operation="ABSENCE_DETECTION",
                status="SUCCESS",
                entity_type="attendance",
                entity_id=date_val.isoformat(),
                start_time=start_time,
                tenant_id=tenant_id
            )
        except Exception as e:
            self.repository.session.rollback()
            _log_write_operation(
                operation="ABSENCE_DETECTION",
                status="FAILED",
                entity_type="attendance",
                entity_id=date_val.isoformat(),
                start_time=start_time,
                tenant_id=tenant_id
            )
            raise

