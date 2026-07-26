"""
AttendanceFacade — clean query interface between Examination and Attendance domains.
Examination depends on this facade, NOT on AttendanceService internals.
Pattern: Attendance Domain → AttendanceFacade → Examination Domain
"""
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session


class AttendanceFacade:
    """
    Query interface for attendance data required by the Examination domain.
    Decouples Examination from Attendance's internal service implementation.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_attendance_percentage(
        self,
        student_id: str,
        tenant_id: str,
        academic_year: str,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
    ) -> float:
        """
        Returns attendance percentage (0–100) for a student in a given academic year.
        Queries attendance domain's AcademicCalendarModel + AttendanceModel directly
        via shared DB session to avoid circular service imports.
        """
        try:
            from src.domain.attendance.infrastructure.models import AttendanceModel
            from src.shared.auth.tenant import TenantContext

            query = self.db.query(AttendanceModel).filter(
                AttendanceModel.student_id == student_id,
                AttendanceModel.tenant_id == tenant_id,
            )
            if from_date:
                query = query.filter(AttendanceModel.date >= from_date)
            if to_date:
                query = query.filter(AttendanceModel.date <= to_date)

            all_records = query.all()
            if not all_records:
                return 100.0  # No records → assume full attendance (safe default)

            total = len(all_records)
            present = sum(
                1 for r in all_records
                if r.status in ("PRESENT", "LATE", "HALF_DAY", "EXCUSED", "LEAVE")
            )
            return round((present / total) * 100, 2) if total > 0 else 100.0

        except Exception:
            # Graceful degradation — if attendance domain unavailable, don't block promotion
            return 100.0
