import pytest
from src.shared.events.outbox import Base, GlobalScopeMixin

# Explicitly import all models to ensure they are registered in the Base metadata registry
from src.domain.onboarding.infrastructure.models import (
    OnboardingRequestDB, OnboardingSessionDB, OnboardingStepDB,
    WizardAttachmentDB, WizardAuditDB, OnboardingAnalyticsDB
)
from src.domain.super_admin.infrastructure.models import (
    TenantRegistryDB, ImpersonationSessionDB, TenantFeatureOverrideDB,
    ScheduledBroadcastDB, TenantCustomDomainDB, ProvisionLogDB
)
from src.domain.billing.infrastructure.models import SaaSWebhookEventDB


def test_global_scope_mixin_model_whitelisting():
    """
    CI Architecture Guardrail:
    Guarantees that only strictly approved platform-wide global models inherit
    from GlobalScopeMixin. Accidental inheritance or RLS bypasses will trigger
    an immediate test failure.
    """
    APPROVED_GLOBAL_MODELS = {
        OnboardingRequestDB,
        OnboardingSessionDB,
        OnboardingStepDB,
        WizardAttachmentDB,
        WizardAuditDB,
        OnboardingAnalyticsDB,
        TenantRegistryDB,
        ImpersonationSessionDB,
        TenantFeatureOverrideDB,
        ScheduledBroadcastDB,
        TenantCustomDomainDB,
        ProvisionLogDB,
        SaaSWebhookEventDB
    }

    # Extract all classes registered with the SQLAlchemy declarative mapper metadata
    actual_global_models = set()
    for mapper in Base.registry.mappers:
        model_cls = mapper.class_
        # Check if the class is a subclass of GlobalScopeMixin OR has the __global_scope__ attribute set to True
        is_sub = issubclass(model_cls, GlobalScopeMixin) and model_cls is not GlobalScopeMixin
        is_attr = getattr(model_cls, "__global_scope__", False)
        if is_sub or is_attr:
            actual_global_models.add(model_cls)

    # Assert no extra/unapproved model has bypassed RLS
    unapproved_globals = actual_global_models - APPROVED_GLOBAL_MODELS
    assert not unapproved_globals, (
        f"Security Alert: Unapproved models are subclassing GlobalScopeMixin: {unapproved_globals}. "
        f"This bypasses multi-tenant RLS filters. Any addition must be vetted by security reviews."
    )

    # Assert no approved model is missing from the actual global subclasses
    missing_globals = APPROVED_GLOBAL_MODELS - actual_global_models
    assert not missing_globals, (
        f"Configuration Error: Approved global models did not subclass GlobalScopeMixin: {missing_globals}"
    )
