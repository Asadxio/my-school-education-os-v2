"""
Circuit Breaker implementation for Education OS.

States:
  CLOSED   — Normal operation. Failures are counted.
  OPEN     — Fast-fail mode. All calls raise CircuitOpenError immediately.
  HALF_OPEN — Probe mode. One test call allowed; success → CLOSED, failure → OPEN.

Prometheus gauge `circuit_breaker_state` is updated on every state transition:
  1.0 = CLOSED, 0.5 = HALF_OPEN, 0.0 = OPEN
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional, Type

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitOpenError(Exception):
    """Raised when a call is attempted while the circuit is OPEN."""

    def __init__(self, dependency: str, retry_after: float):
        self.dependency = dependency
        self.retry_after = retry_after
        super().__init__(
            f"Circuit breaker OPEN for '{dependency}'. "
            f"Retry after {retry_after:.1f}s."
        )


_STATE_GAUGE_VALUE = {
    CircuitState.CLOSED: 1.0,
    CircuitState.HALF_OPEN: 0.5,
    CircuitState.OPEN: 0.0,
}


class CircuitBreaker:
    """
    Thread-safe circuit breaker.

    Args:
        dependency:         Name of the protected dependency (used in metrics/logs).
        failure_threshold:  Number of consecutive failures to trip CLOSED → OPEN.
        recovery_timeout:   Seconds to wait before OPEN → HALF_OPEN probe.
        success_threshold:  Consecutive successes in HALF_OPEN to return to CLOSED.
        expected_exceptions: Exception types that count as failures. All others pass through.
    """

    def __init__(
        self,
        dependency: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        success_threshold: int = 1,
        expected_exceptions: tuple[Type[Exception], ...] = (Exception,),
    ):
        self.dependency = dependency
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        self.expected_exceptions = expected_exceptions

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._opened_at: Optional[float] = None
        self._lock = threading.Lock()

        self._export_metric()

    # ── Public API ────────────────────────────────────────────────────────────

    @property
    def state(self) -> CircuitState:
        return self._state

    def call(self, func: Callable, *args: Any, **kwargs: Any) -> Any:
        """
        Execute `func` through the circuit breaker.
        Raises CircuitOpenError if circuit is OPEN and recovery_timeout has not elapsed.
        """
        with self._lock:
            self._evaluate_state()
            if self._state == CircuitState.OPEN:
                raise CircuitOpenError(
                    self.dependency,
                    retry_after=self.recovery_timeout - (time.monotonic() - self._opened_at),  # type: ignore[operator]
                )

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exceptions as exc:
            self._on_failure()
            raise

    def reset(self) -> None:
        """Manually reset circuit to CLOSED state."""
        with self._lock:
            self._transition(CircuitState.CLOSED)
            self._failure_count = 0
            self._success_count = 0
            self._opened_at = None

    # ── Internal ──────────────────────────────────────────────────────────────

    def _evaluate_state(self) -> None:
        """Called under lock. Transitions OPEN → HALF_OPEN when timeout elapses."""
        if (
            self._state == CircuitState.OPEN
            and self._opened_at is not None
            and (time.monotonic() - self._opened_at) >= self.recovery_timeout
        ):
            self._transition(CircuitState.HALF_OPEN)
            self._success_count = 0

    def _on_success(self) -> None:
        with self._lock:
            if self._state == CircuitState.HALF_OPEN:
                self._success_count += 1
                if self._success_count >= self.success_threshold:
                    self._failure_count = 0
                    self._opened_at = None
                    self._transition(CircuitState.CLOSED)
            elif self._state == CircuitState.CLOSED:
                self._failure_count = 0

    def _on_failure(self) -> None:
        with self._lock:
            self._failure_count += 1
            logger.warning(
                "Circuit breaker failure",
                extra={
                    "dependency": self.dependency,
                    "failure_count": self._failure_count,
                    "threshold": self.failure_threshold,
                    "state": self._state.value,
                },
            )
            if self._state in (CircuitState.CLOSED, CircuitState.HALF_OPEN):
                if self._failure_count >= self.failure_threshold:
                    self._opened_at = time.monotonic()
                    self._transition(CircuitState.OPEN)

    def _transition(self, new_state: CircuitState) -> None:
        """Called under lock. Records state change and updates Prometheus."""
        old_state = self._state
        self._state = new_state
        if old_state != new_state:
            logger.info(
                "Circuit breaker state transition",
                extra={
                    "dependency": self.dependency,
                    "old_state": old_state.value,
                    "new_state": new_state.value,
                },
            )
            self._export_metric()

    def _export_metric(self) -> None:
        """Update Prometheus gauge. Silently skips if prometheus_client unavailable."""
        try:
            from src.shared.observability.prometheus import CIRCUIT_BREAKER_STATE
            CIRCUIT_BREAKER_STATE.labels(dependency=self.dependency).set(
                _STATE_GAUGE_VALUE[self._state]
            )
        except Exception:
            pass
