import logging
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from datetime import date, time, datetime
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
    QRScanRequest,
    DeviceScanRequest,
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

@router.get("/records", response_model=List[AttendanceResponse], dependencies=[Depends(require_role(["teacher", "student"]))])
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
            corr = service.request_attendance_correction(
                attendance_record_id=record_id,
                new_status=req.new_status,
                reason=req.reason,
                requested_by=req.requested_by or "teacher",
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
            corr = service.approve_attendance_correction(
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
            corr = service.reject_attendance_correction(
                correction_id=correction_id,
                rejected_by=approved_by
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


# ----------------- Scanning, Rate Limiting & Locking Helpers -----------------

import os
import contextlib
import time as time_lib
import threading
from jose import jwt, JWTError
from src.shared.auth.dependencies import require_auth
from src.shared.auth.tenant import TenantContext
from src.shared.caching.redis import redis_client

logger = logging.getLogger(__name__)
JWT_SECRET = os.getenv("JWT_SECRET") or "test-jwt-secret-not-for-production"

_in_memory_locks = {}
_in_memory_locks_mutex = threading.Lock()

_in_memory_nonces = {}
_in_memory_nonces_mutex = threading.Lock()

_in_memory_rate_limits = {}
_in_memory_rate_limits_mutex = threading.Lock()


@contextlib.contextmanager
def get_distributed_lock(lock_key: str, expire_seconds: int = 15):
    acquired = False
    if redis_client:
        try:
            acquired = redis_client.set(lock_key, "locked", ex=expire_seconds, nx=True)
        except Exception as e:
            logger.error(f"Redis lock error: {e}")
            
    if not redis_client or not acquired:
        now = time_lib.time()
        with _in_memory_locks_mutex:
            for k in list(_in_memory_locks.keys()):
                if _in_memory_locks[k] < now:
                    _in_memory_locks.pop(k, None)
            if lock_key not in _in_memory_locks:
                _in_memory_locks[lock_key] = now + expire_seconds
                acquired = True

    if not acquired:
        raise HTTPException(status_code=409, detail="Concurrent operation in progress. Please retry.")
        
    try:
        yield
    finally:
        if redis_client:
            try:
                redis_client.delete(lock_key)
            except Exception as e:
                logger.error(f"Redis unlock error: {e}")
        else:
            with _in_memory_locks_mutex:
                _in_memory_locks.pop(lock_key, None)


def check_and_store_nonce(nonce: str, tenant_id: str, ttl_seconds: int = 60) -> bool:
    key = f"nonce:{tenant_id}:{nonce}"
    if redis_client:
        try:
            res = redis_client.set(key, "1", ex=ttl_seconds, nx=True)
            return bool(res)
        except Exception as e:
            logger.error(f"Redis nonce error: {e}")
            
    now = time_lib.time()
    with _in_memory_nonces_mutex:
        for k in list(_in_memory_nonces.keys()):
            if _in_memory_nonces[k] < now:
                _in_memory_nonces.pop(k, None)
        if key in _in_memory_nonces:
            return False
        _in_memory_nonces[key] = now + ttl_seconds
        return True


def check_rate_limit(tenant_id: str, limit_type: str, limit: int = 20, window_seconds: int = 10) -> bool:
    key = f"ratelimit:{tenant_id}:{limit_type}"
    if redis_client:
        try:
            current = redis_client.get(key)
            if current and int(current) >= limit:
                return False
            pipe = redis_client.pipeline()
            pipe.incr(key)
            pipe.expire(key, window_seconds)
            pipe.execute()
            return True
        except Exception as e:
            logger.error(f"Redis rate limiter error: {e}")
            
    now = time_lib.time()
    with _in_memory_rate_limits_mutex:
        if key not in _in_memory_rate_limits:
            _in_memory_rate_limits[key] = []
        timestamps = [ts for ts in _in_memory_rate_limits[key] if ts > now - window_seconds]
        if len(timestamps) >= limit:
            _in_memory_rate_limits[key] = timestamps
            return False
        timestamps.append(now)
        _in_memory_rate_limits[key] = timestamps
        return True


def decode_qr_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return payload
    except JWTError as e:
        raise HTTPException(status_code=400, detail=f"Invalid QR token: {str(e)}")


# ----------------- Device & QR Scanning Endpoints -----------------

@router.post("/devices/scan")
def device_scan(
    req: DeviceScanRequest,
    current_user: dict = Depends(require_auth),
    service: AttendanceService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("device_scan") as span:
        span.set_attribute("correlation_id", x_correlation_id)
        
        tenant_id = TenantContext.get_tenant_id()
        if not check_rate_limit(tenant_id, "device_scan", limit=100, window_seconds=60):
            raise HTTPException(status_code=429, detail="Too many device sync requests. Please wait.")
            
        lock_key = f"lock:device:{tenant_id}:{req.device_id}"
        with get_distributed_lock(lock_key, expire_seconds=30):
            logs_dict = [log.dict() for log in req.logs]
            result = service.sync_offline_device_logs(
                device_id=req.device_id,
                logs=logs_dict,
                correlation_id=x_correlation_id
            )
            return result


@router.post("/qr/scan", response_model=AttendanceResponse)
def qr_scan(
    req: QRScanRequest,
    current_user: dict = Depends(require_auth),
    service: AttendanceService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("qr_scan") as span:
        span.set_attribute("correlation_id", x_correlation_id)
        
        tenant_id = TenantContext.get_tenant_id()
        if not check_rate_limit(tenant_id, "qr_scan", limit=200, window_seconds=60):
            raise HTTPException(status_code=429, detail="Too many QR scan requests. Please wait.")
            
        payload = decode_qr_token(req.token)
        
        token_tenant = payload.get("tenant_id")
        if token_tenant != tenant_id:
            raise HTTPException(status_code=403, detail="Cross-tenant QR scan rejected")
            
        exp = payload.get("expires_at")
        if exp and exp < time_lib.time():
            raise HTTPException(status_code=400, detail="QR code has expired")
            
        nonce = payload.get("nonce")
        if not nonce or not check_and_store_nonce(nonce, tenant_id, ttl_seconds=60):
            raise HTTPException(status_code=400, detail="QR code already scanned / replayed")
            
        student_id = payload.get("student_id") or payload.get("person_id")
        if not student_id:
            raise HTTPException(status_code=400, detail="QR code missing student identifier")
            
        try:
            lock_key = f"lock:attendance:{tenant_id}:{student_id}:{date.today().isoformat()}"
            with get_distributed_lock(lock_key, expire_seconds=10):
                record = service.mark_attendance(
                    person_id=student_id,
                    person_type=PersonType.STUDENT,
                    date_val=date.today(),
                    status=AttendanceStatus.PRESENT,
                    arrival_time=datetime.utcnow().time(),
                    correlation_id=x_correlation_id
                )
                # Convert the domain object or return the database mapped attributes
                # Since service.mark_attendance returns a domain AttendanceRecord, we return it
                return record
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

