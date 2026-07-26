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
    from src.domain.academics.infrastructure.models import AcademicYearDB, AcademicSessionDB, CampusDB, AcademicClassDB, AcademicSectionDB, SubjectDB
    from src.domain.finance.infrastructure.models import FeeCategoryDB, FeePlanDB, FeePlanItemDB, StudentFeePlanDB
    from src.domain.documents.infrastructure.models import DocumentDB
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
