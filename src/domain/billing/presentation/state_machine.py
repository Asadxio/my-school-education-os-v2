import logging

logger = logging.getLogger(__name__)

class SubscriptionStateError(Exception):
    pass

class SubscriptionStateMachine:
    # Key states
    TRIAL = "TRIAL"
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    SUSPENDED = "SUSPENDED"
    CANCELLED = "CANCELLED"
    GRACE_PERIOD = "GRACE_PERIOD"

    # Strict transition matrix mapping current state to allowed next states
    TRANSITIONS = {
        TRIAL: {ACTIVE, EXPIRED, CANCELLED},
        ACTIVE: {CANCELLED, GRACE_PERIOD, SUSPENDED, EXPIRED},
        GRACE_PERIOD: {ACTIVE, SUSPENDED, EXPIRED},
        SUSPENDED: {ACTIVE, EXPIRED},
        CANCELLED: {ACTIVE, EXPIRED},
        EXPIRED: {ACTIVE} # Expired subscriptions can be reactivated by buying a new plan
    }

    @classmethod
    def validate_transition(cls, current_state: str, next_state: str) -> bool:
        """Validate if a transition from current_state to next_state is legally allowed."""
        if current_state == next_state:
            return True
            
        allowed = cls.TRANSITIONS.get(current_state, set())
        if next_state not in allowed:
            logger.error(f"[STATE MACHINE] Illegal transition: {current_state} -> {next_state}")
            raise SubscriptionStateError(f"Illegal subscription state transition: {current_state} -> {next_state}")
        return True

    @classmethod
    def transition_to(cls, subscription, next_state: str) -> str:
        """Apply state transition to TenantSubscriptionDB model instance."""
        current_state = subscription.status
        cls.validate_transition(current_state, next_state)
        logger.info(f"[STATE MACHINE] Tenant {subscription.tenant_id} transitioning subscription: {current_state} -> {next_state}")
        subscription.status = next_state
        return next_state
