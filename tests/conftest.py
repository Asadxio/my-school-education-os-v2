import os
os.environ["TESTING"] = "1"
os.environ["KAFKA_BROKER_URL"] = ""
os.environ.setdefault("KAFKA_BROKERS", "mock")

import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.shared.auth.dependencies import require_auth
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.events.outbox import Base, engine
from src.shared.events.audit import AuditLog
from src.shared.events.outbox import OutboxMessage

_TEST_TENANT = "test_tenant"
_TEST_USER = "test_admin_user"

async def mock_require_auth():
    """Async mock so TenantContext is set in the event loop context,
    ensuring it propagates correctly to threadpool workers via ContextVar copy."""
    TenantContext.set_tenant_id(_TEST_TENANT)
    UserContext.set_user_id(_TEST_USER)
    return {
        "sub": _TEST_USER,
        "tenant_id": _TEST_TENANT,
        "realm_access": {
            "roles": ["Super Admin", "admin", "registrar", "Principal", "Office Staff", "School Owner"]
        }
    }

app.dependency_overrides[require_auth] = mock_require_auth

@pytest.fixture(autouse=True, scope="session")
def setup_test_db():
    # Import all models to ensure they are registered with Base
    from src.domain.admissions.infrastructure.models import ApplicantDB, AdmissionDocumentDB
    from src.domain.students.infrastructure.models import StudentDB, GuardianDB, StudentDocumentDB
    from src.domain.academics.infrastructure.models import AcademicYearDB, AcademicSessionDB, CampusDB, AcademicClassDB, AcademicSectionDB, SubjectDB, AcademicEnrollmentDB, AcademicEnrollmentHistoryDB
    from src.domain.finance.infrastructure.models import (
        FeeCategoryDB, FeePlanDB, FeePlanItemDB, StudentFeePlanDB,
        FeeInvoiceDB, FeeInvoiceLineDB, FeeInstallmentDB, LateFeeRuleDB,
        ScholarshipDB, StudentScholarshipDB, FeePaymentDB, FeeRefundDB,
        FeeLedgerEntryDB, FeeAuditHistoryDB, FeeAssignmentDB, FeeInvoiceSequenceDB
    )
    from src.domain.documents.infrastructure.models import DocumentDB
    from src.domain.attendance.infrastructure.models import AttendanceModel, AttendanceCorrectionModel, AttendanceDeviceQueueModel, AcademicCalendarModel
    from src.domain.examination.infrastructure.models import (
        ExamSessionModel, ExamModerationRequestModel, GpaAuditModel,
        AssessmentTemplateModel, AssessmentComponentModel, SubjectExamModel,
        MarksEntryModel, MarksAuditModel, GradeBoundaryModel, StudentResultModel,
        ResultPublicationApprovalModel, PromotionRuleModel, ReportCardModel,
        ModerationRequestModel, TranscriptModel,
    )
    from src.domain.onboarding.infrastructure.models import OnboardingRequestDB, PlatformBrandingDB, PlatformSettingDB
    from src.domain.billing.infrastructure.models import (
        SubscriptionPlanDB, PlanVersionDB, PlanFeatureDB, PlanLimitDB, PlanPricingDB, CouponDB, PromotionDB, TaxRuleDB,
        TenantSubscriptionDB, SaaSInvoiceDB, SaaSCreditNoteDB, SaaSDebitNoteDB, SaaSRefundDB, SaaSWebhookEventDB
    )
    from src.domain.super_admin.infrastructure.models import (
        TenantRegistryDB, ImpersonationSessionDB, TenantFeatureOverrideDB, ScheduledBroadcastDB,
        BrandThemeVersionDB, TenantCustomDomainDB
    )
    from src.shared.events.audit import AuditLog  # ensure AuditLog is imported
    from src.shared.events.dlq import DeadLetterMessageDB  # S-4 DLQ table
    from src.shared.events.inbox import InboxMessage  # ensure platform_inbox table is registered
    from src.domain.communication.infrastructure.portal_models import (
        ParentStudentLinkDB, CommunicationBroadcastDB, HomeworkDB,
        HomeworkSubmissionDB, ParentTeacherMessageDB, PortalNotificationDB
    )

    # Register Timetable domain models (Milestone 3)
    from src.domain.timetable.infrastructure.models import (
        BellScheduleModel, TimeSlotModel, ClassroomModel,
        TimetableHeaderModel, TimetableSlotModel, TeacherSubstitutionModel,
        SubjectConstraintModel, TeacherPreferenceModel,
    )
    
    # Register CRM domain models
    from src.domain.crm.infrastructure.models import (
        LeadDB, OpportunityDB, QuotationDB, ProposalDB, NegotiationDB,
        WorkflowDefinitionDB, WorkflowStateDB, WorkflowTransitionDB,
        ActivityTimelineDB, AttachmentDB, SupportTicketDB, TicketCommentDB,
        SLAConfigurationDB, TicketEscalationDB, KnowledgeCategoryDB,
        KnowledgeArticleDB, KnowledgeRevisionDB, CustomerHealthDB,
        FeatureUsageDB, RenewalForecastDB, CustomerRiskDB, HealthRuleDB,
        LicenseDB, LicenseAssignmentDB, CommunicationCampaignDB,
        CampaignRecipientDB, CampaignTemplateDB, MaterializedMetricsDB,
        EnquiryModel, FollowUpModel
    )
    from src.domain.library.infrastructure.models import (
        BookDB, BookCopyDB, AuthorDB, PublisherDB, BookCategoryDB,
        ShelfDB, RackDB, BookIssueDB, BookReservationDB, BookRenewalDB,
        BookFineDB, LibraryMemberDB, LibraryAuditDB, LibraryStockVerificationDB,
        LibrarySettingsDB
    )
    from src.domain.transport.infrastructure.models import (
        VehicleDB, VehicleRouteDB, VehicleStopDB, RouteStopDB,
        StudentTransportAssignmentDB, DriverDB, ConductorDB, TripDB,
        TripAttendanceDB, VehicleMaintenanceDB, FuelLogDB, InsurancePolicyDB,
        PermitDB, GpsDeviceDB, GpsLocationDB, TransportNotificationDB,
        TransportAuditDB, TransportSettingsDB
    )
    from src.domain.hostel.infrastructure.models import (
        HostelDB, HostelBuildingDB, HostelFloorDB, HostelRoomDB, HostelBedDB,
        HostelAllocationDB, HostelWaitingListDB, RoomTransferDB, CheckInDB,
        CheckOutDB, VisitorLogDB, LeaveRequestDB, HostelAttendanceDB, MessPlanDB,
        MessAttendanceDB, HostelInventoryDB, MaintenanceRequestDB, HostelDisciplinaryDB,
        HostelAuditDB, HostelSettingsDB
    )
    from src.domain.hrms.infrastructure.models import (
        DepartmentDB, DesignationDB, EmployeeDB, EmploymentContractDB,
        EmployeeDocumentDB, EmployeeQualificationDB, EmployeeExperienceDB,
        EmployeeShiftDB, EmployeeAttendanceDB, EmployeeLeaveTypeDB,
        EmployeeLeaveRequestDB, EmployeeLeaveBalanceDB, SalaryStructureDB,
        SalaryComponentDB, EmployeeSalaryDB, PayrollRunDB, PayrollLineDB,
        PayslipDB, PayrollApprovalDB, EmployeeLoanDB, LoanRepaymentDB,
        SalaryAdvanceDB, TaxConfigurationDB, PFConfigurationDB, ESIConfigurationDB,
        ProfessionalTaxConfigurationDB, RecruitmentOpeningDB, CandidateDB,
        CandidateInterviewDB, OfferLetterDB, TrainingProgramDB, TrainingAttendanceDB,
        PerformanceReviewDB, PerformanceGoalDB, ExitRequestDB,
        FullAndFinalSettlementDB, HRAuditDB, HRSettingsDB
    )
    from src.domain.inventory.infrastructure.models import (
        SupplierDB, SupplierContactDB, PurchaseRequisitionDB, PurchaseRequisitionLineDB,
        PurchaseOrderDB, PurchaseOrderLineDB, GoodsReceiptDB, GoodsReceiptLineDB,
        InventoryCategoryDB, InventoryItemDB, InventoryUnitDB, InventoryWarehouseDB,
        InventoryLocationDB, InventoryBatchDB, InventoryMovementDB, InventoryAdjustmentDB,
        InventoryStockLedgerDB, InventoryTransferDB, InventoryAuditDB, AssetCategoryDB,
        AssetDB, AssetAllocationDB, AssetTransferDB, AssetMaintenanceDB, AssetWarrantyDB,
        AssetDepreciationDB, AssetDisposalDB, AssetVerificationDB, InventorySettingsDB
    )
    from src.domain.crm.infrastructure.models import (
        CRMLeadDB, LeadActivityDB, LeadOwnerDB, CounsellorDB, CRMCampaignDB,
        CRMAdmissionApplicationDB, ApplicationDocumentDB, CRMInterviewDB,
        CRMAdmissionDecisionDB, CRMAdmissionOfferDB, CRMAdmissionAcceptanceDB,
        ApplicationAuditDB, ApplicationChecklistDB, AdmissionSettingsDB,
        EntranceExamDB, CRMMeritListDB, CRMWaitingListDB, CRMSeatMatrixDB,
        CRMSeatAllocationDB, CRMDuplicateMergeAuditDB, CRMTimelineDB
    )
    from src.domain.lms.infrastructure.models import (
        CourseDB, CourseCategoryDB, CourseEnrollmentDB, LMSSubjectDB, SyllabusDB,
        ChapterDB, LessonDB, LessonVersionDB, LessonContentDB, StudyMaterialDB,
        LMSAttachmentDB, VideoLectureDB, LiveClassDB, RecordingDB, LMSAssignmentDB,
        LMSAssignmentSubmissionDB, LMSAssignmentEvaluationDB, QuestionBankDB, QuizDB,
        QuizQuestionDB, QuizOptionDB, QuizAttemptDB, QuizResultDB, DiscussionThreadDB,
        DiscussionReplyDB, LMSAnnouncementDB, LMSAttendanceSessionDB, LearningPathDB,
        StudentProgressDB, CertificateTemplateDB, CertificateDB, LMSAuditLogDB,
        LMSSettingsDB, LMSLeaderboardDB, OfflineSyncManifestDB
    )
    from src.domain.automation.infrastructure.models import (
        AutomationWorkflowDefinitionDB, AutomationWorkflowDefVersionDB, AutomationWorkflowStepDB,
        AutomationWorkflowInstanceDB, AutomationWorkflowExecutionDB, AutomationWorkflowApprovalDB, PendingTaskDB,
        TaskAssignmentDB, AutomationWorkflowAuditDB, AutomationWorkflowTemplateDB, AutomationRuleDB,
        AutomationTriggerDB, AutomationActionDB, AutomationScheduleDB, AIAssistantDB,
        AIConversationDB, AIConversationMessageDB, AIInsightDB, AIRecommendationDB,
        AIReportDB, OCRDocumentDB, OCRResultDB, PromptTemplateDB, PromptVersionDB,
        EventSubscriptionDB, EventExecutionDB, AutomationWorkflowNotificationDB, AutomationWorkflowSettingsDB,
        AutomationWorkflowSLAConstraintDB, AutomationWorkflowRollbackLogDB, ApprovalRuleDB, ApprovalDelegateDB,
        AIProviderConfigDB, OCRProviderConfigDB, DeadLetterAutomationDB, EventReplayLogDB,
        AutomationAnalyticsSummaryDB, AutomationWorkflowDashboardSummaryDB
    )
    from src.domain.bi.infrastructure.models import (
        BITimeDimensionDB, BIDataSourceDB, BIWarehouseTableDB, BIWarehouseSnapshotDB,
        BIDimensionDB, BIFactTableDB, FactAttendanceDB, FactFeesDB, FactAdmissionsDB,
        FactPayrollDB, FactInventoryDB, FactLearningDB, FactTransportDB, FactHostelDB,
        FactLibraryDB, BIMetricDefinitionDB, BIMetricVersionDB, BIKPIDefinitionDB,
        BIKPIFormulaVersionDB, BIKPIValueDB, BIDashboardDB, BIDashboardVersionDB,
        BIDashboardWidgetDB, BIDashboardSnapshotDB, BIReportDefinitionDB, BIReportVersionDB,
        BIReportExecutionDB, BIReportScheduleDB, BIExportJobDB, BIExportQueueDB,
        BIChartDB, BIFilterDB, BIBookmarkDB, BIAlertRuleDB, BIAlertHistoryDB,
        BIForecastDB, BIForecastModelConfigDB, BITrendDB, BIDataLineageDB, BIDataFreshnessDB,
        BIQueryCacheDB, BIRefreshJobDB, BIWarehouseReplayLogDB, BIDataQualityRuleDB,
        BIDataQualityResultDB, BIDataQualityAuditDB, BIWarehouseAuditDB, BISettingsDB,
        BIMaterializedViewDB, BIPivotTableDB, BIScheduledExportDB, BIExecutiveInsightDB,
        BIAnalyticsSummaryDB, BIWarehouseDashboardSummaryDB, BIDepartmentKPIComparisonDB,
        BIAlertRecipientDB
    )
    from src.domain.platform.infrastructure.models import (
        PlatformAuditViewDB, PlatformAuditTimelineDB, PlatformAuditVerificationDB,
        PlatformMetricTraceDB, PlatformCorrelationLogDB, PlatformHealthCheckDB,
        PlatformDependencyHealthDB, PlatformNotificationInboxDB, PlatformNotificationPrefDB,
        PlatformBackgroundJobDB, PlatformWorkerPoolDB, PlatformDeadLetterJobDB,
        PlatformAPIKeyDB, PlatformRateLimitPolicyDB, PlatformIPAccessRuleDB,
        PlatformVaultSecretDB, PlatformSecretAuditDB, PlatformKeyRotationLogDB,
        PlatformTenantLifecycleDB, PlatformFeatureFlagDB, PlatformFlagRolloutDB,
        PlatformCanaryReleaseDB, PlatformSubscriptionPlanDB, PlatformUsageQuotaDB,
        PlatformUsageMeterDB, PlatformQuotaAlertDB, PlatformBackupJobDB,
        PlatformRestoreVerificationDB, PlatformBackupVerificationDB, PlatformDRDrillDB,
        PlatformDeploymentConfigDB, PlatformZeroDowntimeLogDB, PlatformClusterNodeDB,
        PlatformSystemConsoleDB, PlatformObservabilityDashboardDB, PlatformQueueMonitorDB,
        PlatformSecurityAnomalyDB, PlatformDeviceSessionDB, PlatformPasswordPolicyAuditDB,
        PlatformMFAAuditDB, PlatformSessionPolicyDB, PlatformIntrusionAlertDB,
        PlatformAPIDocMetaDB, PlatformAPIVersionDB, PlatformSDKGeneratorDB,
        PlatformBrandingSettingDB, PlatformCircuitBreakerDB, PlatformCachePolicyDB,
        PlatformDevOpsRunbookDB, PlatformPlatformSettingsDB
    )

    # Always drop and recreate to ensure schema is current
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def reset_tenant_context():
    """
    Reset TenantContext and UserContext after every test.
    Prevents ContextVar state from leaking between test functions,
    which would cause row-level isolation to use stale tenant IDs.
    """
    TenantContext.set_tenant_id("default")
    UserContext.set_user_id("system")
    yield
    # Reset again after test completes
    TenantContext.set_tenant_id("default")
    UserContext.set_user_id("system")
