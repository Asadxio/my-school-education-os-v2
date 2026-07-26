import logging

logger = logging.getLogger(__name__)

class TenantStateError(Exception):
    pass

class TenantStateMachine:
    # States
    PROVISIONED = "PROVISIONED"
    TRIAL = "TRIAL"
    ACTIVE = "ACTIVE"
    GRACE_PERIOD = "GRACE_PERIOD"
    SUSPENDED = "SUSPENDED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    ARCHIVED = "ARCHIVED"

    # Strict transition matrix mapping current state to allowed next states
    TRANSITIONS = {
        PROVISIONED: {TRIAL, ACTIVE},
        TRIAL: {ACTIVE, EXPIRED, SUSPENDED},
        ACTIVE: {SUSPENDED, GRACE_PERIOD, CANCELLED},
        GRACE_PERIOD: {ACTIVE, SUSPENDED, EXPIRED},
        SUSPENDED: {ACTIVE, ARCHIVED},
        CANCELLED: {EXPIRED, ARCHIVED},
        EXPIRED: {ACTIVE, ARCHIVED},
        ARCHIVED: {PROVISIONED} # Restore path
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
