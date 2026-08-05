import logging

logger = logging.getLogger(__name__)

class TenantStateError(Exception):
    pass

class TenantStateMachine:
    # States
    REGISTERED = "REGISTERED"
    EMAIL_VERIFIED = "EMAIL_VERIFIED"
    TENANT_CREATED = "TENANT_CREATED"
    IAM_CREATED = "IAM_CREATED"
    DEFAULT_DATA = "DEFAULT_DATA"
    SUBSCRIPTION_CREATED = "SUBSCRIPTION_CREATED"
    ACTIVE = "ACTIVE"
    FAILED = "FAILED"
    SUSPENDED = "SUSPENDED"
    TRIAL = "TRIAL"
    GRACE_PERIOD = "GRACE_PERIOD"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    ARCHIVED = "ARCHIVED"

    # Strict transition matrix mapping current state to allowed next states
    TRANSITIONS = {
        "REGISTERED": {"EMAIL_VERIFIED", "FAILED", "TENANT_CREATED"},
        "EMAIL_VERIFIED": {"TENANT_CREATED", "FAILED"},
        "TENANT_CREATED": {"IAM_CREATED", "FAILED"},
        "IAM_CREATED": {"DEFAULT_DATA", "FAILED"},
        "DEFAULT_DATA": {"SUBSCRIPTION_CREATED", "FAILED"},
        "SUBSCRIPTION_CREATED": {"ACTIVE", "FAILED"},
        "ACTIVE": {"SUSPENDED", "CANCELLED", "FAILED", "GRACE_PERIOD"},
        "SUSPENDED": {"ACTIVE", "ARCHIVED"},
        "FAILED": {"REGISTERED", "TENANT_CREATED", "ACTIVE"},
        "TRIAL": {"ACTIVE", "EXPIRED", "SUSPENDED"},
        "GRACE_PERIOD": {"ACTIVE", "SUSPENDED", "EXPIRED"},
        "CANCELLED": {"EXPIRED", "ARCHIVED"},
        "EXPIRED": {"ACTIVE", "ARCHIVED"},
        "ARCHIVED": {"REGISTERED", "ACTIVE"}
    }

    @classmethod
    def validate_transition(cls, current_state: str, next_state: str) -> bool:
        """Validate if a transition from current_state to next_state is legally allowed."""
        if current_state == next_state:
            return True
            
        allowed = cls.TRANSITIONS.get(current_state, set())
        if next_state not in allowed:
            logger.error(f"[TENANT STATE MACHINE] Illegal transition: {current_state} -> {next_state}")
            raise TenantStateError(f"Illegal tenant state transition: {current_state} -> {next_state}")
        return True

    @classmethod
    def transition_to(cls, tenant_record, next_state: str) -> str:
        """Apply state transition to TenantRegistryDB model instance."""
        current_state = tenant_record.status
        cls.validate_transition(current_state, next_state)
        logger.info(f"[TENANT STATE MACHINE] Tenant {tenant_record.tenant_id} transitioning: {current_state} -> {next_state}")
        tenant_record.status = next_state
        return next_state
