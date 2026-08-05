import pytest
from datetime import date, time, datetime, timedelta
from src.shared.domain.enums import (
    AttendanceStatus,
    AttendanceType,
    ApprovalStatus,
    PersonType,
    CalendarDayType,
    LeaveStatus,
)
from src.domain.attendance.application.services import AttendanceService, ValidationError
from src.domain.attendance.infrastructure.repositories import (
    AttendanceRepository,
    AttendanceCorrectionRepository,
    AcademicCalendarRepository,
    LeaveRequestRepository,
)
from src.domain.attendance.domain.models import (
    AttendanceRecord,
    AttendanceCorrection,
    AcademicCalendarDay,
    LeaveRequest,
)

# Mock Repositories
class MockAttendanceRepository:
    def __init__(self):
        self.records = {}
        self.saved_events = []

    def save(self, record: AttendanceRecord, event=None):
        self.records[record.id] = record
        if event:
            self.saved_events.append(event)

    def save_bulk(self, records, events):
        for r in records:
            self.records[r.id] = r
        self.saved_events.extend(events)

    def get_by_id(self, record_id: str):
        return self.records.get(record_id)

    def list_all(self):
        return list(self.records.values())

    def delete(self, record_id: str) -> bool:
        if record_id in self.records:
            del self.records[record_id]
            return True
        return False

    def query_records(self, date_from=None, date_to=None, person_id=None, person_type=None, status=None, **kwargs):
        res = []
        for r in self.records.values():
            if date_from and r.date < date_from:
                continue
            if date_to and r.date > date_to:
                continue
            if person_id and r.person_id != person_id:
                continue
            if person_type and r.person_type != person_type:
                continue
            if status and r.status != status:
                continue
            res.append(r)
        return res


class MockAttendanceCorrectionRepository:
    def __init__(self):
        self.corrections = {}

    def save(self, correction: AttendanceCorrection):
        self.corrections[correction.id] = correction

    def get_by_id(self, correction_id: str):
        return self.corrections.get(correction_id)

    def list_pending(self):
        return [c for c in self.corrections.values() if c.status == ApprovalStatus.PENDING]


class MockAcademicCalendarRepository:
    def __init__(self):
        self.days = {}

    def save(self, calendar_day: AcademicCalendarDay):
        self.days[calendar_day.date] = calendar_day

    def get_by_date(self, target_date: date):
        return self.days.get(target_date)


class MockLeaveRequestRepository:
    def __init__(self):
        self.leaves = {}

    def save(self, leave_request: LeaveRequest):
        self.leaves[leave_request.id] = leave_request

    def get_by_id(self, leave_id: str):
        return self.leaves.get(leave_id)

    def list_pending(self):
        return [l for l in self.leaves.values() if l.status == LeaveStatus.SUBMITTED]


@pytest.fixture
def service():
    return AttendanceService(
        repository=MockAttendanceRepository(),
        correction_repository=MockAttendanceCorrectionRepository(),
        calendar_repository=MockAcademicCalendarRepository(),
        leave_repository=MockLeaveRequestRepository(),
    )


def test_mark_attendance_success(service):
    target_date = date(2026, 10, 10)
    record = service.mark_attendance(
        person_id="student_123",
        person_type=PersonType.STUDENT,
        date_val=target_date,
        status=AttendanceStatus.PRESENT,
    )
    assert record.id is not None
    assert record.person_id == "student_123"
    assert record.person_type == PersonType.STUDENT
    assert record.date == target_date
    assert record.status == AttendanceStatus.PRESENT
    assert record.approval_status == ApprovalStatus.APPROVED


def test_mark_attendance_duplicate_daily(service):
    target_date = date(2026, 10, 10)
    service.mark_attendance(
        person_id="student_123",
        person_type=PersonType.STUDENT,
        date_val=target_date,
        status=AttendanceStatus.PRESENT,
    )

    with pytest.raises(ValidationError) as excinfo:
        service.mark_attendance(
            person_id="student_123",
            person_type=PersonType.STUDENT,
            date_val=target_date,
            status=AttendanceStatus.ABSENT,
        )
    assert "Daily attendance already marked" in str(excinfo.value)


def test_mark_attendance_on_non_working_day(service):
    target_date = date(2026, 10, 11)
    service.configure_calendar_day(
        date_val=target_date,
        day_type=CalendarDayType.WEEKEND,
        name="Sunday",
    )

    with pytest.raises(ValidationError) as excinfo:
        service.mark_attendance(
            person_id="student_123",
            person_type=PersonType.STUDENT,
            date_val=target_date,
            status=AttendanceStatus.PRESENT,
        )
    assert "Cannot mark attendance on a non-working day" in str(excinfo.value)


def test_update_attendance_under_48h(service):
    target_date = datetime.utcnow().date()
    record = service.mark_attendance(
        person_id="student_123",
        person_type=PersonType.STUDENT,
        date_val=target_date,
        status=AttendanceStatus.PRESENT,
    )

    with pytest.raises(ValidationError) as excinfo:
        service.update_attendance(
            record_id=record.id,
            status=AttendanceStatus.LATE,
            remarks="Late arrival by 10 mins",
        )
    assert "Direct edits of attendance records are disabled" in str(excinfo.value)


def test_update_attendance_lock_after_48h(service):
    # Date 3 days ago
    target_date = datetime.utcnow().date() - timedelta(days=3)
    
    record = AttendanceRecord(
        id="rec_old",
        person_id="student_123",
        person_type=PersonType.STUDENT,
        date=target_date,
        status=AttendanceStatus.PRESENT,
        attendance_type=AttendanceType.DAILY,
    )
    service.repository.save(record)

    with pytest.raises(ValidationError) as excinfo:
        service.update_attendance(
            record_id=record.id,
            status=AttendanceStatus.ABSENT,
        )
    assert "Direct edits of attendance records are disabled" in str(excinfo.value)


def test_correction_request_flow(service):
    # Date 1 day ago (within 48 hours correction window)
    target_date = datetime.utcnow().date() - timedelta(days=1)
    record = AttendanceRecord(
        id="rec_old",
        person_id="student_123",
        person_type=PersonType.STUDENT,
        date=target_date,
        status=AttendanceStatus.ABSENT,
        attendance_type=AttendanceType.DAILY,
    )
    service.repository.save(record)

    # Submit correction
    corr = service.request_attendance_correction(
        attendance_record_id=record.id,
        new_status=AttendanceStatus.PRESENT,
        reason="Mistakenly marked absent",
        requested_by="teacher_user",
    )
    assert corr.id is not None
    assert corr.attendance_record_id == record.id
    assert corr.old_status == AttendanceStatus.ABSENT
    assert corr.new_status == AttendanceStatus.PRESENT
    assert corr.status == ApprovalStatus.PENDING

    # Approve correction
    corr_approved = service.approve_attendance_correction(
        correction_id=corr.id,
        approved_by="admin_user",
    )
    assert corr_approved.status == ApprovalStatus.APPROVED
    assert corr_approved.approved_by == "admin_user"
    assert corr_approved.approved_at is not None

    # Verify original record is soft-deleted and cannot be fetched directly
    assert service.get_attendance(record.id) is None

    # Verify corrected record status is present via search
    records = service.search_records(
        date_from=target_date,
        date_to=target_date,
        person_id="student_123",
        person_type=PersonType.STUDENT
    )
    assert len(records) == 1
    assert records[0].status == AttendanceStatus.PRESENT
    assert "Corrected from ABSENT to PRESENT" in records[0].remarks


def test_leave_request_flow(service):
    # Submit leave request
    leave = service.submit_leave_request(
        person_id="employee_789",
        person_type=PersonType.EMPLOYEE,
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 3),
        reason="Medical leave",
    )
    assert leave.id is not None
    assert leave.status == LeaveStatus.SUBMITTED

    # Approve leave request
    approved = service.approve_leave_request(
        leave_id=leave.id,
        approved_by="hr_manager",
    )
    assert approved.status == LeaveStatus.APPROVED
    assert approved.approved_by == "hr_manager"

    # Verify that attendance records were propagated as LEAVE for the range
    records = service.search_records(
        date_from=date(2026, 11, 1),
        date_to=date(2026, 11, 3),
        person_id="employee_789",
        person_type=PersonType.EMPLOYEE,
    )
    assert len(records) == 3
    for r in records:
        assert r.status == AttendanceStatus.LEAVE
        assert "Auto-sync from Approved Leave Request" in r.remarks
