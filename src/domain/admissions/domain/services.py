from src.domain.admissions.domain.models import AdmittedStudent
from src.domain.admissions.infrastructure.repositories import AdmissionsRepository
import uuid
import datetime
from src.shared.events.outbox import OutboxMessage

class AdmissionsService:
    def __init__(self, repo: AdmissionsRepository):
        self.repo = repo

    def submit_application(self, lead_id: str, first_name: str, last_name: str, email: str, program: str, correlation_id: str) -> None:
        from src.domain.admissions.infrastructure.models import ApplicantModel
        applicant = ApplicantModel(
            id=str(uuid.uuid4()),
            lead_id=lead_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            program=program
        )
        self.repo.session.add(applicant)
        self.repo.session.commit()

    def process_application(self, applicant_id: str, program_name: str) -> str:
        # Create Admissions Application Submitted event
        event_id = str(uuid.uuid4())
        correlation_id = str(uuid.uuid4())
        
        event_payload = {
            "topic": "admissions.applications",
            "event_type": "ApplicantSubmitted",
            "metadata": {
                "event_id": event_id,
                "correlation_id": correlation_id,
                "aggregate_id": applicant_id,
                "version": "v1",
                "occurred_at": datetime.datetime.utcnow().isoformat(),
                "owner": "admissions_team",
                "consumers": ["students_team"],
                "idempotency_key": event_id,
                "schema_location": "schemas/admissions/applicant_submitted_v1.json"
            },
            "payload": {
                "applicant_id": applicant_id,
                "program_name": program_name
            },
            "headers": {}
        }
        
        outbox_msg = OutboxMessage(
            id=event_id,
            topic="admissions.applications",
            event_type="ApplicantSubmitted",
            payload=event_payload
        )
        self.repo.session.add(outbox_msg)
        self.repo.session.commit()
        return event_id

    def admit_student(self, first_name: str, last_name: str, program: str, correlation_id: str) -> AdmittedStudent:
        student = AdmittedStudent(
            id=str(uuid.uuid4()), 
            first_name=first_name, 
            last_name=last_name, 
            program=program
        )
        event = student.create_student_admitted_event(correlation_id=correlation_id)
        self.repo.admit_student(student, event)
        return student
