from enum import Enum

class AdmissionStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"
    WAITLISTED = "WAITLISTED"

class StudentStatus(str, Enum):
    PRE_REGISTERED = "PRE_REGISTERED"
    APPLICANT = "APPLICANT"
    ADMITTED = "ADMITTED"
    ACTIVE = "ACTIVE"
    ON_LEAVE = "ON_LEAVE"
    SUSPENDED = "SUSPENDED"
    PROMOTED = "PROMOTED"
    TRANSFERRED = "TRANSFERRED"
    GRADUATED = "GRADUATED"
    ALUMNI = "ALUMNI"
    WITHDRAWN = "WITHDRAWN"
    ARCHIVED = "ARCHIVED"
    INACTIVE = "INACTIVE"

class Gender(str, Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"
    OTHER = "OTHER"

class GuardianRelationship(str, Enum):
    FATHER = "FATHER"
    MOTHER = "MOTHER"
    GUARDIAN = "GUARDIAN"
    OTHER = "OTHER"

class DocumentType(str, Enum):
    BIRTH_CERTIFICATE = "BIRTH_CERTIFICATE"
    PREVIOUS_REPORT_CARD = "PREVIOUS_REPORT_CARD"
    MEDICAL_RECORD = "MEDICAL_RECORD"
    PROOF_OF_ADDRESS = "PROOF_OF_ADDRESS"
    OTHER = "OTHER"

class VerificationStatus(str, Enum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"

class FeeCategoryType(str, Enum):
    TUITION = "TUITION"
    TRANSPORT = "TRANSPORT"
    LIBRARY = "LIBRARY"
    LAB = "LAB"
    OTHER = "OTHER"

class BloodGroup(str, Enum):
    A_POS = "A+"
    A_NEG = "A-"
    B_POS = "B+"
    B_NEG = "B-"
    O_POS = "O+"
    O_NEG = "O-"
    AB_POS = "AB+"
    AB_NEG = "AB-"

class MedicalStatus(str, Enum):
    FIT = "FIT"
    ATTENTION_REQUIRED = "ATTENTION_REQUIRED"
    CRITICAL = "CRITICAL"

class AttendanceStatus(str, Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    LATE = "LATE"
    HALF_DAY = "HALF_DAY"
    EXCUSED = "EXCUSED"
    LEAVE = "LEAVE"
    HOLIDAY = "HOLIDAY"

class AttendanceType(str, Enum):
    DAILY = "DAILY"
    PERIOD = "PERIOD"
    SHIFT = "SHIFT"
    EVENT = "EVENT"

class ApprovalStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class PersonType(str, Enum):
    STUDENT = "STUDENT"
    EMPLOYEE = "EMPLOYEE"

class CalendarDayType(str, Enum):
    WORKING_DAY = "WORKING_DAY"
    HOLIDAY = "HOLIDAY"
    WEEKEND = "WEEKEND"
    EXAM_DAY = "EXAM_DAY"
    EVENT_DAY = "EVENT_DAY"
    EMERGENCY_CLOSURE = "EMERGENCY_CLOSURE"

class LeaveStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class DayOfWeek(str, Enum):
    MONDAY = "MONDAY"
    TUESDAY = "TUESDAY"
    WEDNESDAY = "WEDNESDAY"
    THURSDAY = "THURSDAY"
    FRIDAY = "FRIDAY"
    SATURDAY = "SATURDAY"
    SUNDAY = "SUNDAY"

class PeriodType(str, Enum):
    ACADEMIC = "ACADEMIC"
    LAB = "LAB"
    BREAK = "BREAK"
    LUNCH = "LUNCH"
    ASSEMBLY = "ASSEMBLY"
    EXTRACURRICULAR = "EXTRACURRICULAR"

class TimetableStatus(str, Enum):
    DRAFT = "DRAFT"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"

class RoomType(str, Enum):
    CLASSROOM = "CLASSROOM"
    LABORATORY = "LABORATORY"
    AUDITORIUM = "AUDITORIUM"
    SPORTS_FACILITY = "SPORTS_FACILITY"
    SEMINAR_HALL = "SEMINAR_HALL"

class SubstitutionStatus(str, Enum):
    REQUESTED = "REQUESTED"
    ASSIGNED = "ASSIGNED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


# ── Phase 3C: Examination, Grading & Report Card Engine ──────────────────────

class ExamSessionType(str, Enum):
    MIDTERM = "MIDTERM"
    FINAL = "FINAL"
    UNIT_TEST = "UNIT_TEST"
    MOCK = "MOCK"
    ANNUAL = "ANNUAL"

class ExamSessionStatus(str, Enum):
    DRAFT = "DRAFT"
    SCHEDULED = "SCHEDULED"
    ONGOING = "ONGOING"
    RESULTS_PENDING = "RESULTS_PENDING"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"

class MarksEntryStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    MODERATED = "MODERATED"
    FINALIZED = "FINALIZED"
    LOCKED = "LOCKED"

class StudentResultStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WITHHELD = "WITHHELD"
    COMPARTMENT = "COMPARTMENT"

class ModerationDecision(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class CreditSource(str, Enum):
    MANUAL = "MANUAL"
    ACADEMICS = "ACADEMICS"
    IMPORTED = "IMPORTED"

class RankingPolicy(str, Enum):
    DENSE = "DENSE"
    COMPETITION = "COMPETITION"
    ORDINAL = "ORDINAL"

class ResultApprovalStatus(str, Enum):
    PENDING_HOD = "PENDING_HOD"
    PENDING_PRINCIPAL = "PENDING_PRINCIPAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


# ── Phase 3D-A: Communication Engine ──────────────────────────────────────────

class AnnouncementTargetType(str, Enum):
    SCHOOL = "SCHOOL"
    CAMPUS = "CAMPUS"
    GRADE = "GRADE"
    SECTION = "SECTION"
    GROUP = "GROUP"
    INDIVIDUAL = "INDIVIDUAL"

class AnnouncementPriority(str, Enum):
    URGENT = "URGENT"
    NORMAL = "NORMAL"
    INFORMATIONAL = "INFORMATIONAL"

class AnnouncementStatus(str, Enum):
    DRAFT = "DRAFT"
    SCHEDULED = "SCHEDULED"
    PUBLISHED = "PUBLISHED"
    EXPIRED = "EXPIRED"
    ARCHIVED = "ARCHIVED"

class NotificationChannel(str, Enum):
    PUSH = "PUSH"
    SMS = "SMS"
    EMAIL = "EMAIL"
    IN_APP = "IN_APP"

class NotificationStatus(str, Enum):
    DRAFT = "DRAFT"
    SCHEDULED = "SCHEDULED"
    QUEUED = "QUEUED"
    DELIVERED = "DELIVERED"
    READ = "READ"
    FAILED = "FAILED"

class NotificationEventType(str, Enum):
    ATTENDANCE_ABSENT = "ATTENDANCE_ABSENT"
    EXAM_PUBLISHED = "EXAM_PUBLISHED"
    HOMEWORK_ASSIGNED = "HOMEWORK_ASSIGNED"
    HOMEWORK_DUE_SOON = "HOMEWORK_DUE_SOON"
    FEE_REMINDER = "FEE_REMINDER"
    PTM_ALERT = "PTM_ALERT"
    LEAVE_APPROVED = "LEAVE_APPROVED"
    TIMETABLE_CHANGED = "TIMETABLE_CHANGED"
    GENERAL = "GENERAL"

class ConversationType(str, Enum):
    DIRECT = "DIRECT"
    BROADCAST = "BROADCAST"
    GROUP = "GROUP"

class OfficeHoursPolicy(str, Enum):
    DELIVER_IMMEDIATELY = "DELIVER_IMMEDIATELY"
    HOLD_UNTIL_OFFICE_HOURS = "HOLD_UNTIL_OFFICE_HOURS"

class PTMMode(str, Enum):
    IN_PERSON = "IN_PERSON"
    ONLINE_VIDEO = "ONLINE_VIDEO"

class PTMSlotStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    BOOKED = "BOOKED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

class PTMBookingStatus(str, Enum):
    REQUESTED = "REQUESTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

class WidgetType(str, Enum):
    ATTENDANCE = "ATTENDANCE"
    HOMEWORK = "HOMEWORK"
    EXAMS = "EXAMS"
    TIMETABLE = "TIMETABLE"
    NOTICES = "NOTICES"
    PTM = "PTM"
    FEES = "FEES"
    MESSAGES = "MESSAGES"


# ── Phase 3D-B: Learning Management System (LMS) Engine ──────────────────────

class CourseworkType(str, Enum):
    HOMEWORK = "HOMEWORK"
    ASSIGNMENT = "ASSIGNMENT"
    PROJECT = "PROJECT"
    QUIZ = "QUIZ"
    COURSEWORK = "COURSEWORK"

class CourseworkStatus(str, Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    ARCHIVED = "ARCHIVED"

class SubmissionStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    LATE = "LATE"
    GRADED = "GRADED"
    RETURNED = "RETURNED"
    RESUBMITTED = "RESUBMITTED"

class GradebookSyncStatus(str, Enum):
    PENDING = "PENDING"
    SYNCED = "SYNCED"
    FAILED = "FAILED"

class AcademicRiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

class VirusScanStatus(str, Enum):
    PENDING = "PENDING"
    CLEAN = "CLEAN"
    INFECTED = "INFECTED"
    SKIPPED = "SKIPPED"


# ── Phase 3E-A: Library Management Engine ──────────────────────────────────────

class BookCopyStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    ISSUED = "ISSUED"
    RESERVED = "RESERVED"
    DAMAGED = "DAMAGED"
    LOST = "LOST"
    TRANSFERRED = "TRANSFERRED"

class LoanStatus(str, Enum):
    ISSUED = "ISSUED"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"
    RENEWED = "RENEWED"

class FineStatus(str, Enum):
    UNPAID = "UNPAID"
    PAID = "PAID"
    PARTIAL = "PARTIAL"
    WAIVED = "WAIVED"

class FineTransactionType(str, Enum):
    CREATED = "CREATED"
    PAYMENT = "PAYMENT"
    WAIVER = "WAIVER"
    ADJUSTMENT = "ADJUSTMENT"

class ReservationStatus(str, Enum):
    PENDING = "PENDING"
    FULFILLED = "FULFILLED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"

class BookCondition(str, Enum):
    NEW = "NEW"
    GOOD = "GOOD"
    FAIR = "FAIR"
    POOR = "POOR"
    DAMAGED = "DAMAGED"


# ── Phase 3E-B: Transport Management Engine ───────────────────────────────────

class VehicleType(str, Enum):
    BUS = "BUS"
    MINIBUS = "MINIBUS"
    VAN = "VAN"

class VehicleStatus(str, Enum):
    ACTIVE = "ACTIVE"
    MAINTENANCE = "MAINTENANCE"
    DECOMMISSIONED = "DECOMMISSIONED"

class OwnershipType(str, Enum):
    OWNED = "OWNED"
    LEASED = "LEASED"

class PassengerType(str, Enum):
    STUDENT = "STUDENT"
    STAFF = "STAFF"

class BoardingStatus(str, Enum):
    BOARDED = "BOARDED"
    DEBOARDED = "DEBOARDED"
    MISSED = "MISSED"

class ScanSource(str, Enum):
    RFID = "RFID"
    QR = "QR"
    MANUAL = "MANUAL"
    NFC = "NFC"


# ── Phase 3E-D: Inventory Management Engine ───────────────────────────────────

class ItemType(str, Enum):
    ASSET = "ASSET"           # Durable, trackable, depreciable
    CONSUMABLE = "CONSUMABLE" # Single-use / replenishable stock

class ItemStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    DISCONTINUED = "DISCONTINUED"

class AssetCondition(str, Enum):
    NEW = "NEW"
    GOOD = "GOOD"
    FAIR = "FAIR"
    POOR = "POOR"
    SCRAPPED = "SCRAPPED"

class AssetStatus(str, Enum):
    IN_STORE = "IN_STORE"
    ISSUED = "ISSUED"
    UNDER_REPAIR = "UNDER_REPAIR"
    DISPOSED = "DISPOSED"
    LOST = "LOST"

class ProcurementStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ORDERED = "ORDERED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"

class GRNStatus(str, Enum):
    PENDING = "PENDING"
    INSPECTED = "INSPECTED"
    ACCEPTED = "ACCEPTED"
    PARTIALLY_ACCEPTED = "PARTIALLY_ACCEPTED"
    REJECTED = "REJECTED"

class StockMovementType(str, Enum):
    RECEIPT = "RECEIPT"           # GRN inbound
    ISSUE = "ISSUE"               # Issued to user/department
    RETURN = "RETURN"             # Returned by user
    TRANSFER = "TRANSFER"         # Store-to-store transfer
    ADJUSTMENT = "ADJUSTMENT"     # Audit correction
    DISPOSAL = "DISPOSAL"         # Write-off / scrapping

class AuditStatus(str, Enum):
    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    DISCREPANCY_FOUND = "DISCREPANCY_FOUND"

class DepreciationMethod(str, Enum):
    STRAIGHT_LINE = "STRAIGHT_LINE"
    WRITTEN_DOWN_VALUE = "WRITTEN_DOWN_VALUE"
    UNITS_OF_PRODUCTION = "UNITS_OF_PRODUCTION"


# ── Phase 3E-E: Finance Management Engine ─────────────────────────────────────

class AccountType(str, Enum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"

class AccountNature(str, Enum):
    DEBIT = "DEBIT"      # Assets, Expenses
    CREDIT = "CREDIT"    # Liabilities, Equity, Income

class JournalEntryStatus(str, Enum):
    DRAFT = "DRAFT"
    POSTED = "POSTED"
    REVERSED = "REVERSED"
    VOID = "VOID"

class InvoiceStatus(str, Enum):
    DRAFT = "DRAFT"
    ISSUED = "ISSUED"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    CANCELLED = "CANCELLED"
    WRITTEN_OFF = "WRITTEN_OFF"

class PaymentMethod(str, Enum):
    CASH = "CASH"
    BANK_TRANSFER = "BANK_TRANSFER"
    CHEQUE = "CHEQUE"
    UPI = "UPI"
    CARD = "CARD"
    DD = "DD"
    ONLINE = "ONLINE"

class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"

class BudgetStatus(str, Enum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"

class FiscalPeriodStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    LOCKED = "LOCKED"

class BankTransactionType(str, Enum):
    CREDIT = "CREDIT"
    DEBIT = "DEBIT"

class ReconciliationStatus(str, Enum):
    UNRECONCILED = "UNRECONCILED"
    RECONCILED = "RECONCILED"
    DISPUTED = "DISPUTED"

class TaxType(str, Enum):
    GST = "GST"
    INCOME_TAX = "INCOME_TAX"
    TDS = "TDS"
    CUSTOM = "CUSTOM"

class PayrollStatus(str, Enum):
    DRAFT = "DRAFT"
    PROCESSED = "PROCESSED"
    APPROVED = "APPROVED"
    DISBURSED = "DISBURSED"

class FinancialEventType(str, Enum):
    FEE_INVOICED = "FEE_INVOICED"
    PAYMENT_RECEIVED = "PAYMENT_RECEIVED"
    INVENTORY_PURCHASED = "INVENTORY_PURCHASED"
    ASSET_DISPOSED = "ASSET_DISPOSED"
    PAYROLL_DISBURSED = "PAYROLL_DISBURSED"
    FINE_COLLECTED = "FINE_COLLECTED"
    REFUND_ISSUED = "REFUND_ISSUED"
    BUDGET_ALLOCATED = "BUDGET_ALLOCATED"


# ── Phase 4: AI, Analytics, Automation & Prediction ──────────────────────────

class KPICategory(str, Enum):
    ACADEMIC = "ACADEMIC"
    FINANCIAL = "FINANCIAL"
    OPERATIONAL = "OPERATIONAL"
    STUDENT_WELFARE = "STUDENT_WELFARE"
    STAFF = "STAFF"

class KPIStatus(str, Enum):
    HEALTHY = "HEALTHY"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    UNKNOWN = "UNKNOWN"

class PredictionDomain(str, Enum):
    ATTENDANCE = "ATTENDANCE"
    FEE_DEFAULT = "FEE_DEFAULT"
    INVENTORY_DEMAND = "INVENTORY_DEMAND"
    TRANSPORT_ETA = "TRANSPORT_ETA"
    STUDENT_PERFORMANCE = "STUDENT_PERFORMANCE"
    STAFFING = "STAFFING"

class PredictionStatus(str, Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class AutomationTriggerType(str, Enum):
    SCHEDULE = "SCHEDULE"       # cron-based
    EVENT = "EVENT"             # domain event
    THRESHOLD = "THRESHOLD"     # KPI crosses threshold
    MANUAL = "MANUAL"

class AutomationActionType(str, Enum):
    SEND_NOTIFICATION = "SEND_NOTIFICATION"
    CREATE_TASK = "CREATE_TASK"
    ESCALATE = "ESCALATE"
    GENERATE_REPORT = "GENERATE_REPORT"
    CALL_WEBHOOK = "CALL_WEBHOOK"
    POST_JOURNAL = "POST_JOURNAL"

class AutomationStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    DRAFT = "DRAFT"

class AutomationExecutionStatus(str, Enum):
    TRIGGERED = "TRIGGERED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"

class RecommendationDomain(str, Enum):
    STAFFING = "STAFFING"
    TIMETABLE = "TIMETABLE"
    PROCUREMENT = "PROCUREMENT"
    INTERVENTION = "INTERVENTION"   # at-risk student support
    TRANSPORT = "TRANSPORT"
    BUDGET = "BUDGET"

class RecommendationStatus(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"

class AIQueryStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    ANSWERED = "ANSWERED"
    FAILED = "FAILED"

class NotificationWorkflowStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ARCHIVED = "ARCHIVED"

class WorkflowExecutionStatus(str, Enum):
    TRIGGERED = "TRIGGERED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
