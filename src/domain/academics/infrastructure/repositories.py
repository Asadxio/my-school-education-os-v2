from sqlalchemy.orm import Session
from src.domain.academics.domain.models import Course, CourseOffering, RegistrationRequest, RegistrationStatus
from src.domain.academics.infrastructure.models import CourseDB, CourseOfferingDB, RegistrationRequestDB
from src.shared.events.inbox import InboxMessage
from src.shared.events.outbox import OutboxMessage
from src.shared.events.envelope import EventEnvelope

class AcademicsRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_course_by_code(self, code: str) -> Course | None:
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        db_course = self.session.query(CourseDB).filter_by(code=code, tenant_id=tenant_id).first()
        if not db_course:
            return None
        return Course(
            id=db_course.id,
            code=db_course.code,
            title=db_course.title,
            description=db_course.description,
            credits=db_course.credits,
            prerequisites=db_course.prerequisites
        )

    def save_course(self, course: Course):
        from src.shared.auth.tenant import TenantContext
        db_course = CourseDB(
            id=course.id,
            tenant_id=TenantContext.get_tenant_id(),
            code=course.code,
            title=course.title,
            description=course.description,
            credits=course.credits,
            prerequisites=course.prerequisites
        )
        self.session.add(db_course)
        self.session.commit()

    def update_course(self, course: Course):
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        db_course = self.session.query(CourseDB).filter_by(id=course.id, tenant_id=tenant_id).first()
        if db_course:
            db_course.code = course.code
            db_course.title = course.title
            db_course.description = course.description
            db_course.credits = course.credits
            db_course.prerequisites = course.prerequisites
            self.session.commit()

    def delete_course(self, id: str):
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        db_course = self.session.query(CourseDB).filter_by(id=id, tenant_id=tenant_id).first()
        if db_course:
            self.session.delete(db_course)
            self.session.commit()

    def get_offering(self, offering_id: str) -> CourseOffering | None:
        db_offering = self.session.query(CourseOfferingDB).filter_by(id=offering_id).with_for_update().first()
        if not db_offering:
            return None
        return CourseOffering(
            id=db_offering.id,
            course_id=db_offering.course_id,
            term_id=db_offering.term_id,
            capacity=db_offering.capacity,
            enrolled_count=db_offering.enrolled_count,
            time_slots=db_offering.time_slots
        )

    def get_student_active_offerings(self, student_id: str, term_id: str) -> list[CourseOffering]:
        # Gets offerings a student is actively registered for in a term
        registrations = self.session.query(RegistrationRequestDB).filter_by(
            student_id=student_id,
            status=RegistrationStatus.REGISTERED.value
        ).all()
        
        offering_ids = [r.offering_id for r in registrations]
        if not offering_ids:
            return []
            
        db_offerings = self.session.query(CourseOfferingDB).filter(
            CourseOfferingDB.id.in_(offering_ids),
            CourseOfferingDB.term_id == term_id
        ).all()
        
        return [CourseOffering(
            id=o.id,
            course_id=o.course_id,
            term_id=o.term_id,
            capacity=o.capacity,
            enrolled_count=o.enrolled_count,
            time_slots=o.time_slots
        ) for o in db_offerings]

    def has_passed_course(self, student_id: str, course_code: str) -> bool:
        from src.domain.academics.infrastructure.models import StudentPassedCourseProjectionDB
        return self.session.query(StudentPassedCourseProjectionDB).filter_by(
            student_id=student_id,
            course_id=course_code
        ).first() is not None

    def is_event_processed(self, event_id: str, consumer: str) -> bool:
        return self.session.query(InboxMessage).filter_by(
            id=event_id, consumer=consumer
        ).first() is not None

    def save_passed_course_and_ack(self, student_id: str, course_id: str, grade_value: str, inbox_msg: InboxMessage):
        from src.domain.academics.infrastructure.models import StudentPassedCourseProjectionDB
        from datetime import datetime, UTC
        
        # Idempotent save
        proj_id = f"{student_id}_{course_id}"
        db_proj = self.session.query(StudentPassedCourseProjectionDB).filter_by(id=proj_id).first()
        if not db_proj:
            db_proj = StudentPassedCourseProjectionDB(
                id=proj_id,
                student_id=student_id,
                course_id=course_id,
                grade_value=grade_value,
                processed_at=datetime.now(UTC)
            )
            self.session.add(db_proj)
            
        self.session.add(inbox_msg)
        self.session.commit()

    def check_duplicate_enrollment(self, student_id: str, offering_id: str) -> bool:
        return self.session.query(RegistrationRequestDB).filter_by(
            student_id=student_id, 
            offering_id=offering_id,
            status=RegistrationStatus.REGISTERED.value
        ).first() is not None

    def save_registration_and_publish(self, registration: RegistrationRequest, offering: CourseOffering, outbox_events: list[EventEnvelope]):
        # Save request
        db_reg = self.session.query(RegistrationRequestDB).filter_by(id=registration.id).first()
        if not db_reg:
            db_reg = RegistrationRequestDB(id=registration.id)
            self.session.add(db_reg)
        
        db_reg.student_id = registration.student_id
        db_reg.offering_id = registration.offering_id
        db_reg.status = registration.status.value
        db_reg.rejection_reason = registration.rejection_reason
        db_reg.created_at = registration.created_at
        db_reg.updated_at = registration.updated_at

        # Update offering count
        if offering:
            db_offering = self.session.query(CourseOfferingDB).filter_by(id=offering.id).first()
            if db_offering:
                db_offering.enrolled_count = offering.enrolled_count

        # Save outbox events
        for event in outbox_events:
            db_outbox = OutboxMessage(
                id=event.metadata.event_id,
                topic=event.topic,
                event_type=event.event_type,
                payload=event.payload
            )
            self.session.add(db_outbox)

        self.session.commit()
