from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from datetime import date, time
from typing import Optional, List
import uuid
from opentelemetry import trace

from src.domain.attendance.application.services import AttendanceService, ValidationError
from src.domain.attendance.infrastructure.repositories import (
    AttendanceRepository,
    AttendanceCorrectionRepository,
    AcademicCalendarRepository,
    LeaveRequestRepository,
)
from src.domain.attendance.presentation.schemas import (
    MarkAttendanceRequest,
    BulkMarkAttendanceRequest,
    UpdateAttendanceRequest,
    AttendanceResponse,
    AttendanceCorrectionRequest,
    AttendanceCorrectionResponse,
    ConfigureCalendarDayRequest,
    CalendarDayResponse,
    LeaveRequestSchema,
    LeaveRequestResponse,
)
from src.shared.events.outbox import SessionLocal
from src.shared.auth.dependencies import require_role
from src.shared.domain.enums import AttendanceStatus, PersonType, CalendarDayType

router = APIRouter(prefix="/api/v1/attendance", tags=["Attendance"])
tracer = trace.get_tracer("attendance_service")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_service(db: Session = Depends(get_db)) -> AttendanceService:
    repo = AttendanceRepository(db)
    corr_repo = AttendanceCorrectionRepository(db)
    cal_repo = AcademicCalendarRepository(db)
    leave_repo = LeaveRequestRepository(db)
    return AttendanceService(repo, corr_repo, cal_repo, leave_repo)

# ----------------- Attendance Records -----------------

@router.post("/records", response_model=AttendanceResponse, dependencies=[Depends(require_role("teacher"))])
def mark_attendance(
    req: MarkAttendanceRequest,
    service: AttendanceService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("mark_attendance") as span:
        span.set_attribute("correlation_id", x_correlation_id)
        try:
            record = service.mark_attendance(
                person_id=req.person_id,
                person_type=req.person_type,
                date_val=req.date,
                status=req.status,
                attendance_type=req.attendance_type,
                remarks=req.remarks,
                arrival_time=req.arrival_time,
                departure_time=req.departure_time,
                academic_year_id=req.academic_year_id,
                session_id=req.session_id,
                campus_id=req.campus_id,
                class_id=req.class_id,
                section_id=req.section_id,
                period_id=req.period_id,
                correlation_id=x_correlation_id,
            )
            return record
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.post("/records/bulk", response_model=List[AttendanceResponse], dependencies=[Depends(require_role("teacher"))])
def mark_attendance_bulk(
    req: BulkMarkAttendanceRequest,
    service: AttendanceService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("mark_attendance_bulk") as span:
        span.set_attribute("correlation_id", x_correlation_id)
        try:
            records_data = []
            for r in req.records:
                records_data.append({
                    "person_id": r.person_id,
                    "person_type": r.person_type,
                    "date": r.date,
                    "status": r.status,
                    "attendance_type": r.attendance_type,
                    "remarks": r.remarks,
                    "arrival_time": r.arrival_time,
                    "departure_time": r.departure_time,
                    "academic_year_id": r.academic_year_id,
                    "session_id": r.session_id,
                    "campus_id": r.campus_id,
                    "class_id": r.class_id,
                    "section_id": r.section_id,
                    "period_id": r.period_id,
                })
            records = service.mark_attendance_bulk(records_data, correlation_id=x_correlation_id)
            return records
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.get("/records/{record_id}", response_model=AttendanceResponse, dependencies=[Depends(require_role("teacher"))])
def get_attendance(
    record_id: str,
    service: AttendanceService = Depends(get_service)
):
    with tracer.start_as_current_span("get_attendance"):
        record = service.get_attendance(record_id)
        if not record:
            raise HTTPException(status_code=404, detail="Attendance record not found")
        return record

@router.get("/records", response_model=List[AttendanceResponse], dependencies=[Depends(require_role("teacher"))])
def list_attendance(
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
    service: AttendanceService = Depends(get_service)
):
    with tracer.start_as_current_span("list_attendance"):
        records = service.search_records(
            date_from=date_from,
            date_to=date_to,
            person_id=person_id,
            person_type=person_type,
            status=status,
            class_id=class_id,
            section_id=section_id,
            campus_id=campus_id,
            limit=limit,
            skip=skip
        )
        return records

@router.put("/records/{record_id}", response_model=AttendanceResponse, dependencies=[Depends(require_role("teacher"))])
def update_attendance(
    record_id: str,
    req: UpdateAttendanceRequest,
    service: AttendanceService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("update_attendance"):
        try:
            record = service.update_attendance(
                record_id=record_id,
                status=req.status,
                remarks=req.remarks,
                arrival_time=req.arrival_time,
                departure_time=req.departure_time,
                correlation_id=x_correlation_id
            )
            if not record:
                raise HTTPException(status_code=404, detail="Attendance record not found")
            return record
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.delete("/records/{record_id}", dependencies=[Depends(require_role("teacher"))])
def delete_attendance(
    record_id: str,
    service: AttendanceService = Depends(get_service)
):
    with tracer.start_as_current_span("delete_attendance"):
        success = service.delete_attendance(record_id)
        if not success:
            raise HTTPException(status_code=404, detail="Attendance record not found")
        return {"status": "deleted"}

# ----------------- Attendance Corrections -----------------

@router.post("/records/{record_id}/corrections", response_model=AttendanceCorrectionResponse, dependencies=[Depends(require_role("teacher"))])
def submit_correction(
    record_id: str,
    req: AttendanceCorrectionRequest,
    service: AttendanceService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("submit_correction"):
        try:
            corr = service.submit_correction(
                attendance_record_id=record_id,
                new_status=req.new_status,
                reason=req.reason,
                correlation_id=x_correlation_id
            )
            return corr
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.get("/corrections/pending", response_model=List[AttendanceCorrectionResponse], dependencies=[Depends(require_role("admin"))])
def list_pending_corrections(service: AttendanceService = Depends(get_service)):
    with tracer.start_as_current_span("list_pending_corrections"):
        return service.list_pending_corrections()

@router.post("/corrections/{correction_id}/approve", response_model=AttendanceCorrectionResponse, dependencies=[Depends(require_role("admin"))])
def approve_correction(
    correction_id: str,
    approved_by: str,
    service: AttendanceService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("approve_correction"):
        try:
            corr = service.approve_correction(
                correction_id=correction_id,
                approved_by=approved_by,
                correlation_id=x_correlation_id
            )
            return corr
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.post("/corrections/{correction_id}/reject", response_model=AttendanceCorrectionResponse, dependencies=[Depends(require_role("admin"))])
def reject_correction(
    correction_id: str,
    approved_by: str,
    service: AttendanceService = Depends(get_service)
):
    with tracer.start_as_current_span("reject_correction"):
        try:
            corr = service.reject_correction(
                correction_id=correction_id,
                approved_by=approved_by
            )
            return corr
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

# ----------------- Academic Calendar -----------------

@router.post("/calendar", response_model=CalendarDayResponse, dependencies=[Depends(require_role("admin"))])
def configure_calendar_day(
    req: ConfigureCalendarDayRequest,
    service: AttendanceService = Depends(get_service)
):
    with tracer.start_as_current_span("configure_calendar_day"):
        day = service.configure_calendar_day(
            date_val=req.date,
            day_type=req.day_type,
            name=req.name
        )
        return day

@router.get("/calendar/{target_date}", response_model=CalendarDayResponse, dependencies=[Depends(require_role("teacher"))])
def get_calendar_day(
    target_date: date,
    service: AttendanceService = Depends(get_service)
):
    with tracer.start_as_current_span("get_calendar_day"):
        day = service.get_calendar_day(target_date)
        if not day:
            raise HTTPException(status_code=404, detail="Calendar config not found for this date")
        return day

# ----------------- Leave Requests -----------------

@router.post("/leaves", response_model=LeaveRequestResponse, dependencies=[Depends(require_role("teacher"))])
def submit_leave_request(
    req: LeaveRequestSchema,
    service: AttendanceService = Depends(get_service)
):
    with tracer.start_as_current_span("submit_leave_request"):
        try:
            req_obj = service.submit_leave_request(
                person_id=req.person_id,
                person_type=req.person_type,
                start_date=req.start_date,
                end_date=req.end_date,
                reason=req.reason
            )
            return req_obj
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.get("/leaves/pending", response_model=List[LeaveRequestResponse], dependencies=[Depends(require_role("admin"))])
def list_pending_leaves(service: AttendanceService = Depends(get_service)):
    with tracer.start_as_current_span("list_pending_leaves"):
        return service.list_pending_leaves()

@router.post("/leaves/{leave_id}/approve", response_model=LeaveRequestResponse, dependencies=[Depends(require_role("admin"))])
def approve_leave_request(
    leave_id: str,
    approved_by: str,
    service: AttendanceService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("approve_leave_request"):
        try:
            req_obj = service.approve_leave_request(
                leave_id=leave_id,
                approved_by=approved_by,
                correlation_id=x_correlation_id
            )
            return req_obj
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.post("/leaves/{leave_id}/reject", response_model=LeaveRequestResponse, dependencies=[Depends(require_role("admin"))])
def reject_leave_request(
    leave_id: str,
    approved_by: str,
    service: AttendanceService = Depends(get_service)
):
    with tracer.start_as_current_span("reject_leave_request"):
        try:
            req_obj = service.reject_leave_request(
                leave_id=leave_id,
                approved_by=approved_by
            )
            return req_obj
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

