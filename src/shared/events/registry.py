from typing import Dict
from pydantic import BaseModel

class SchemaDefinition(BaseModel):
    name: str
    version: str
    location: str

class EventDefinition(BaseModel):
    topic: str
    event_type: str
    owner: str
    event_schema: SchemaDefinition
    consumers: list[str]

class EventRegistry:
    """Centralized Schema and Version Registry."""
    _events: Dict[str, EventDefinition] = {}

    @classmethod
    def register(cls, definition: EventDefinition) -> None:
        cls._events[definition.event_type] = definition

    @classmethod
    def get(cls, event_type: str) -> EventDefinition:
        if event_type not in cls._events:
            raise ValueError(f"Event type {event_type} is not registered in the schema registry.")
        return cls._events[event_type]

# Register core platform events
EventRegistry.register(EventDefinition(
    topic="crm.leads",
    event_type="LeadCreated",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="LeadCreated", version="v1", location="schemas/crm/lead_created_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.leads",
    event_type="LeadUpdated",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="LeadUpdated", version="v1", location="schemas/crm/lead_updated_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.leads",
    event_type="LeadDeleted",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="LeadDeleted", version="v1", location="schemas/crm/lead_deleted_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.enquiries",
    event_type="EnquiryCreated",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="EnquiryCreated", version="v1", location="schemas/crm/enquiry_created_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.followups",
    event_type="FollowUpScheduled",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="FollowUpScheduled", version="v1", location="schemas/crm/followup_scheduled_v1.json")
))

# New Sprint S-6 CRM & Customer Success Events
EventRegistry.register(EventDefinition(
    topic="crm.leads",
    event_type="LeadAssigned",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="LeadAssigned", version="v1", location="schemas/crm/lead_assigned_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.leads",
    event_type="LeadConverted",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="LeadConverted", version="v1", location="schemas/crm/lead_converted_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.leads",
    event_type="LeadLost",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="LeadLost", version="v1", location="schemas/crm/lead_lost_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.opportunities",
    event_type="OpportunityCreated",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="OpportunityCreated", version="v1", location="schemas/crm/opportunity_created_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.opportunities",
    event_type="StageChanged",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="StageChanged", version="v1", location="schemas/crm/stage_changed_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.opportunities",
    event_type="QuotationSent",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="QuotationSent", version="v1", location="schemas/crm/quotation_sent_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.opportunities",
    event_type="DealWon",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="DealWon", version="v1", location="schemas/crm/deal_won_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.opportunities",
    event_type="DealLost",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="DealLost", version="v1", location="schemas/crm/deal_lost_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.onboarding",
    event_type="ChecklistCompleted",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="ChecklistCompleted", version="v1", location="schemas/crm/checklist_completed_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.onboarding",
    event_type="CustomerActivated",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="CustomerActivated", version="v1", location="schemas/crm/customer_activated_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.support",
    event_type="TicketCreated",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="TicketCreated", version="v1", location="schemas/crm/ticket_created_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.support",
    event_type="TicketAssigned",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="TicketAssigned", version="v1", location="schemas/crm/ticket_assigned_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.support",
    event_type="TicketResolved",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="TicketResolved", version="v1", location="schemas/crm/ticket_resolved_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="crm.support",
    event_type="SLABreached",
    owner="crm_team",
    consumers=["admissions_team"],
    event_schema=SchemaDefinition(name="SLABreached", version="v1", location="schemas/crm/sla_breached_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="admissions.applications",
    event_type="ApplicantSubmitted",
    owner="admissions_team",
    consumers=["students_team", "finance_team", "analytics_team"],
    event_schema=SchemaDefinition(name="ApplicantSubmitted", version="v1", location="schemas/admissions/applicant_submitted_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="students.enrollment",
    event_type="StudentCreated",
    owner="students_team",
    consumers=["finance_team", "communication_team"],
    event_schema=SchemaDefinition(name="StudentCreated", version="v1", location="schemas/students/student_created_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="finance.fees",
    event_type="FeeAssessed",
    owner="finance_team",
    consumers=["communication_team", "analytics_team"],
    event_schema=SchemaDefinition(name="FeeAssessed", version="v1", location="schemas/finance/fee_assessed_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="communication.notifications",
    event_type="NotificationDispatched",
    owner="communication_team",
    consumers=["analytics_team"],
    event_schema=SchemaDefinition(name="NotificationDispatched", version="v1", location="schemas/communication/notification_dispatched_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="analytics.projections",
    event_type="AnalyticsCompleted",
    owner="analytics_team",
    consumers=[],
    event_schema=SchemaDefinition(name="AnalyticsCompleted", version="v1", location="schemas/analytics/analytics_completed_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="academics.courses",
    event_type="CourseCreated",
    owner="academics_team",
    consumers=["analytics_team"],
    event_schema=SchemaDefinition(name="CourseCreated", version="v1", location="schemas/academics/course_created_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="academics.courses",
    event_type="CourseOfferingScheduled",
    owner="academics_team",
    consumers=["analytics_team", "students_team"],
    event_schema=SchemaDefinition(name="CourseOfferingScheduled", version="v1", location="schemas/academics/course_offering_scheduled_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="academics.enrollments",
    event_type="StudentRegisteredForCourse",
    owner="academics_team",
    consumers=["students_team", "finance_team", "communication_team", "analytics_team"],
    event_schema=SchemaDefinition(name="StudentRegisteredForCourse", version="v1", location="schemas/academics/student_registered_for_course_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="academics.enrollments",
    event_type="RegistrationFailed",
    owner="academics_team",
    consumers=["communication_team", "analytics_team"],
    event_schema=SchemaDefinition(name="RegistrationFailed", version="v1", location="schemas/academics/registration_failed_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="students.grades",
    event_type="GradeSubmitted",
    owner="students_team",
    consumers=[],
    event_schema=SchemaDefinition(name="GradeSubmitted", version="v1", location="schemas/students/grade_submitted_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="students.grades",
    event_type="GradePublished",
    owner="students_team",
    consumers=["analytics_team"],
    event_schema=SchemaDefinition(name="GradePublished", version="v1", location="schemas/students/grade_published_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="students.academic_standing",
    event_type="AcademicStandingUpdated",
    owner="students_team",
    consumers=["communication_team", "analytics_team"],
    event_schema=SchemaDefinition(name="AcademicStandingUpdated", version="v1", location="schemas/students/academic_standing_updated_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="students.academic_record",
    event_type="StudentPassedCourse",
    owner="students_team",
    consumers=["academics_team", "analytics_team"],
    event_schema=SchemaDefinition(name="StudentPassedCourse", version="v1", location="schemas/students/student_passed_course_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="library.inventory",
    event_type="BookAdded",
    owner="library_team",
    consumers=[],
    event_schema=SchemaDefinition(name="BookAdded", version="v1", location="schemas/library/book_added_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="library.inventory",
    event_type="BookUpdated",
    owner="library_team",
    consumers=[],
    event_schema=SchemaDefinition(name="BookUpdated", version="v1", location="schemas/library/book_updated_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="library.inventory",
    event_type="BookDeleted",
    owner="library_team",
    consumers=[],
    event_schema=SchemaDefinition(name="BookDeleted", version="v1", location="schemas/library/book_deleted_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="library.checkouts",
    event_type="BookCheckedOut",
    owner="library_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="BookCheckedOut", version="v1", location="schemas/library/book_checked_out_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="library.checkouts",
    event_type="BookReturned",
    owner="library_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="BookReturned", version="v1", location="schemas/library/book_returned_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="transportation.routes",
    event_type="RouteCreated",
    owner="transportation_team",
    consumers=["analytics_team"],
    event_schema=SchemaDefinition(name="RouteCreated", version="v1", location="schemas/transportation/route_created_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="transportation.assignments",
    event_type="StudentAssignedToRoute",
    owner="transportation_team",
    consumers=["analytics_team", "finance_team", "communication_team"],
    event_schema=SchemaDefinition(name="StudentAssignedToRoute", version="v1", location="schemas/transportation/student_assigned_to_route_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="hr.employees",
    event_type="EmployeeHired",
    owner="hr_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="EmployeeHired", version="v1", location="schemas/hr/employee_hired_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="hr.assignments",
    event_type="EmployeeAssigned",
    owner="hr_team",
    consumers=["analytics_team", "finance_team"],
    event_schema=SchemaDefinition(name="EmployeeAssigned", version="v1", location="schemas/hr/employee_assigned_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="attendance.records",
    event_type="AttendanceMarked",
    owner="attendance_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="AttendanceMarked", version="v1", location="schemas/attendance/attendance_marked_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="attendance.records",
    event_type="AttendanceUpdated",
    owner="attendance_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="AttendanceUpdated", version="v1", location="schemas/attendance/attendance_updated_v1.json")
))


EventRegistry.register(EventDefinition(
    topic="admissions.students",
    event_type="StudentAdmitted",
    owner="admissions_team",
    consumers=["analytics_team", "finance_team", "communication_team", "academics_team", "hr_team"],
    event_schema=SchemaDefinition(name="StudentAdmitted", version="v1", location="schemas/admissions/student_admitted_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="finance.invoices",
    event_type="InvoiceGenerated",
    owner="finance_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="InvoiceGenerated", version="v1", location="schemas/finance/invoice_generated_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="finance.invoices",
    event_type="InvoiceUpdated",
    owner="finance_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="InvoiceUpdated", version="v1", location="schemas/finance/invoice_updated_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="finance.invoices",
    event_type="InvoiceDeleted",
    owner="finance_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="InvoiceDeleted", version="v1", location="schemas/finance/invoice_deleted_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="finance.billing",
    event_type="StudentBilled",
    owner="finance_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="StudentBilled", version="v1", location="schemas/finance/student_billed_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="finance.payments",
    event_type="PaymentReceived",
    owner="finance_team",
    consumers=["analytics_team", "communication_team", "admissions_team"],
    event_schema=SchemaDefinition(name="PaymentReceived", version="v1", location="schemas/finance/payment_received_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="finance.payments",
    event_type="PaymentUpdated",
    owner="finance_team",
    consumers=["analytics_team", "communication_team", "admissions_team"],
    event_schema=SchemaDefinition(name="PaymentUpdated", version="v1", location="schemas/finance/payment_updated_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="finance.payments",
    event_type="PaymentDeleted",
    owner="finance_team",
    consumers=["analytics_team", "communication_team", "admissions_team"],
    event_schema=SchemaDefinition(name="PaymentDeleted", version="v1", location="schemas/finance/payment_deleted_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="communication.messages",
    event_type="MessageSent",
    owner="communication_team",
    consumers=["analytics_team"],
    event_schema=SchemaDefinition(name="MessageSent", version="v1", location="schemas/communication/message_sent_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="analytics.reports",
    event_type="ReportGenerated",
    owner="analytics_team",
    consumers=["communication_team"],
    event_schema=SchemaDefinition(name="ReportGenerated", version="v1", location="schemas/analytics/report_generated_v1.json")
))

# ── HR Events ────────────────────────────────────────────────────────────────
EventRegistry.register(EventDefinition(
    topic="hr.employees",
    event_type="EmployeeHired",
    owner="hr_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="EmployeeHired", version="v1", location="schemas/hr/employee_hired_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="hr.employees",
    event_type="EmployeeUpdated",
    owner="hr_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="EmployeeUpdated", version="v1", location="schemas/hr/employee_updated_v1.json")
))

EventRegistry.register(EventDefinition(
    topic="hr.employees",
    event_type="EmployeeTerminated",
    owner="hr_team",
    consumers=["analytics_team", "communication_team"],
    event_schema=SchemaDefinition(name="EmployeeTerminated", version="v1", location="schemas/hr/employee_terminated_v1.json")
))


# ── Tenant Provisioning Event ──
EventRegistry.register(EventDefinition(
    topic="onboarding.provisioning",
    event_type="TenantProvisioned",
    owner="onboarding_team",
    consumers=["academics_team", "finance_team", "communication_team"],
    event_schema=SchemaDefinition(name="TenantProvisioned", version="v1", location="schemas/onboarding/tenant_provisioned_v1.json")
))


# ── Automatic Consumer Registration ──
_consumers = {}

def register_consumer(event_type: str, version: str = "v1"):
    """Decorator to automatically register an event consumer class for an event type and version."""
    def decorator(cls):
        _consumers.setdefault(f"{event_type}:{version}", []).append(cls)
        return cls
    return decorator

def get_consumers_for_event(event_type: str, version: str = "v1"):
    """Get all registered consumer classes for a given event type and version."""
    return _consumers.get(f"{event_type}:{version}", [])
