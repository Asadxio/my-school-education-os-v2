import time
from typing import Dict, Any, Type, Optional
from src.domain.integrations.domain.interfaces import (
    IPaymentProvider, IIdentityProvider, INotificationGateway, IEmailService, IMeetService
)

class CircuitBreakerOpenException(Exception):
    pass


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, cooldown_seconds: int = 30):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self.failure_count = 0
        self.state = "CLOSED"  # CLOSED, OPEN, HALF-OPEN
        self.last_state_change = time.time()

    def record_success(self):
        self.failure_count = 0
        self.state = "CLOSED"

    def record_failure(self):
        self.failure_count += 1
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            self.last_state_change = time.time()

    def check_state(self):
        if self.state == "OPEN":
            if time.time() - self.last_state_change > self.cooldown_seconds:
                self.state = "HALF-OPEN"
                self.last_state_change = time.time()
            else:
                raise CircuitBreakerOpenException("Circuit is OPEN. Requests temporarily blocked.")


class IntegrationHub:
    def __init__(self):
        self._providers: Dict[str, Dict[str, Any]] = {}
        self._circuit_breakers: Dict[str, CircuitBreaker] = {}

    def register_provider(self, name: str, category: str, provider_class: Type, config: Dict[str, Any]):
        self._providers[name] = {
            "name": name,
            "category": category,
            "class": provider_class,
            "config": config,
            "is_active": True
        }
        self._circuit_breakers[name] = CircuitBreaker()

    def get_provider(self, name: str) -> Any:
        provider_info = self._providers.get(name)
        if not provider_info or not provider_info["is_active"]:
            raise ValueError(f"Provider '{name}' is not registered or inactive.")
        
        # Check circuit state
        breaker = self._circuit_breakers[name]
        breaker.check_state()

        provider_cls = provider_info["class"]
        return provider_cls(provider_info["config"], breaker)
