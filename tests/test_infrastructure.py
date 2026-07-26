"""
Sprint S-4 Infrastructure Test Suite.

Tests cover:
  - Health endpoints (/health, /liveness, /readiness, /startup, /version)
  - Configuration sub-settings validation
  - Request context middleware (X-Request-ID / X-Correlation-ID)
  - Security headers middleware
  - Rate limiter (in-memory fallback, 429 behaviour)
  - Circuit breaker (CLOSED → OPEN → HALF_OPEN transitions)
  - Storage factory (local provider resolution, unknown provider error)
  - Dead Letter Queue (publish, list_pending, replay, discard)
  - Worker lifecycle (OutboxWorker start/stop)
  - Prometheus metrics endpoint (/metrics)
"""
from __future__ import annotations

import os
import time
import uuid

# Must set TESTING before any app imports
os.environ.setdefault("TESTING", "1")
os.environ.setdefault("KAFKA_BROKER_URL", "")
os.environ.setdefault("KAFKA_BROKERS", "mock")

import pytest
from fastapi.testclient import TestClient


# ── App fixture ────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def client():
    from src.main import app
    from src.shared.auth.dependencies import require_auth
    from src.shared.auth.tenant import TenantContext, UserContext

    async def mock_auth():
        TenantContext.set_tenant_id("test_tenant")
        UserContext.set_user_id("test_user")
        return {
            "sub": "test_user",
            "tenant_id": "test_tenant",
            "realm_access": {"roles": ["Super Admin"]},
        }

    old_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[require_auth] = mock_auth
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides = old_overrides


# ══════════════════════════════════════════════════════════════════════════════
# 1. Health Endpoints
# ══════════════════════════════════════════════════════════════════════════════

class TestHealthEndpoints:
    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_liveness_returns_200(self, client):
        resp = client.get("/liveness")
        assert resp.status_code == 200
        assert resp.json()["status"] == "alive"

    def test_version_returns_required_fields(self, client):
        resp = client.get("/version")
        assert resp.status_code == 200
        data = resp.json()
        assert "version" in data
        assert "git_commit" in data
        assert "build_timestamp" in data
        assert "environment" in data
        assert "service" in data

    def test_startup_returns_components(self, client):
        resp = client.get("/startup")
        assert resp.status_code == 200
        data = resp.json()
        assert "overall" in data
        assert "components" in data
        components = data["components"]
        # Configuration is always resolvable in test
        assert "configuration" in components
        assert components["configuration"]["status"] == "ok"
        # Workers module importable
        assert "workers" in components
        assert components["workers"]["status"] == "ok"

    def test_metrics_endpoint_returns_prometheus_format(self, client):
        resp = client.get("/metrics")
        assert resp.status_code == 200
        content_type = resp.headers.get("content-type", "")
        assert "text/plain" in content_type
        # Verify at least one known metric is present
        assert "http_requests_total" in resp.text or "python_info" in resp.text


# ══════════════════════════════════════════════════════════════════════════════
# 2. Configuration Sub-Settings
# ══════════════════════════════════════════════════════════════════════════════

class TestConfiguration:
    def test_database_settings_defaults(self):
        from src.shared.config.database import DatabaseSettings
        s = DatabaseSettings()
        assert s.pool_size >= 1
        assert s.max_overflow >= 0
        assert s.pool_timeout > 0

    def test_redis_settings_defaults(self):
        from src.shared.config.redis import RedisSettings
        s = RedisSettings()
        assert "redis" in s.url or "localhost" in s.url
        assert s.max_connections > 0

    def test_storage_settings_defaults(self):
        from src.shared.config.storage import StorageSettings
        s = StorageSettings()
        assert s.provider in ("local", "s3", "azure", "gcs")
        assert s.max_upload_size_mb > 0

    def test_telemetry_settings_defaults(self):
        from src.shared.config.telemetry import TelemetrySettings
        s = TelemetrySettings()
        assert s.sampling_rate > 0.0
        assert s.otlp_endpoint

    def test_security_settings_csp_configurable(self, monkeypatch):
        monkeypatch.setenv("CSP_POLICY", "default-src 'none';")
        from src.shared.config.security import SecuritySettings
        s = SecuritySettings()
        assert s.csp_policy == "default-src 'none';"

    def test_security_settings_origins_list(self):
        from src.shared.config.security import SecuritySettings
        s = SecuritySettings()
        origins = s.get_allowed_origins_list()
        assert isinstance(origins, list)
        assert len(origins) >= 1

    def test_get_settings_returns_singleton(self):
        from src.shared.config.base import get_settings
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2

    def test_backward_compat_settings_shim(self):
        """PlatformConfig and config must still be importable from settings.py."""
        from src.shared.config.settings import PlatformConfig, config
        assert PlatformConfig is not None
        assert config is not None


# ══════════════════════════════════════════════════════════════════════════════
# 3. Request Context Middleware
# ══════════════════════════════════════════════════════════════════════════════

class TestRequestContextMiddleware:
    def test_response_contains_request_id(self, client):
        resp = client.get("/health")
        assert "x-request-id" in resp.headers

    def test_response_contains_correlation_id(self, client):
        resp = client.get("/health")
        assert "x-correlation-id" in resp.headers

    def test_custom_request_id_propagated(self, client):
        custom_id = str(uuid.uuid4())
        resp = client.get("/health", headers={"X-Request-ID": custom_id})
        assert resp.headers.get("x-request-id") == custom_id

    def test_custom_correlation_id_propagated(self, client):
        corr_id = "corr-abc-123"
        resp = client.get("/health", headers={"X-Correlation-ID": corr_id})
        assert resp.headers.get("x-correlation-id") == corr_id

    def test_generated_request_id_is_uuid4(self, client):
        resp = client.get("/health")
        rid = resp.headers.get("x-request-id", "")
        # Should be parseable as UUID
        parsed = uuid.UUID(rid)
        assert str(parsed) == rid


# ══════════════════════════════════════════════════════════════════════════════
# 4. Security Headers Middleware
# ══════════════════════════════════════════════════════════════════════════════

class TestSecurityHeaders:
    def test_x_content_type_options(self, client):
        resp = client.get("/health")
        assert resp.headers.get("x-content-type-options") == "nosniff"

    def test_x_frame_options(self, client):
        resp = client.get("/health")
        assert resp.headers.get("x-frame-options") == "DENY"

    def test_referrer_policy(self, client):
        resp = client.get("/health")
        assert "strict-origin" in resp.headers.get("referrer-policy", "")

    def test_permissions_policy(self, client):
        resp = client.get("/health")
        policy = resp.headers.get("permissions-policy", "")
        assert "camera=()" in policy
        assert "microphone=()" in policy

    def test_content_security_policy_present(self, client):
        resp = client.get("/health")
        csp = resp.headers.get("content-security-policy", "")
        assert len(csp) > 0
        assert "default-src" in csp

    def test_hsts_header_present(self, client):
        resp = client.get("/health")
        hsts = resp.headers.get("strict-transport-security", "")
        assert "max-age=" in hsts
        assert "includeSubDomains" in hsts

    def test_security_headers_middleware_standalone(self):
        """Test the middleware directly without full app."""
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from src.shared.security.middleware import SecurityHeadersMiddleware

        test_app = FastAPI()
        test_app.add_middleware(SecurityHeadersMiddleware, csp_policy="default-src 'self';")

        @test_app.get("/ping")
        def ping():
            return {"ok": True}

        with TestClient(test_app) as tc:
            resp = tc.get("/ping")
            assert resp.headers.get("x-content-type-options") == "nosniff"
            assert resp.headers.get("x-frame-options") == "DENY"
            assert resp.headers.get("content-security-policy") == "default-src 'self';"


# ══════════════════════════════════════════════════════════════════════════════
# 5. Rate Limiter
# ══════════════════════════════════════════════════════════════════════════════

class TestRateLimiter:
    def test_rate_limiter_allows_within_limit(self):
        from src.shared.resilience.rate_limiter import RateLimiter
        limiter = RateLimiter(requests=10, window_seconds=60, redis_client=None)
        for _ in range(10):
            allowed, retry_after = limiter.is_allowed("test_key")
            assert allowed is True
            assert retry_after == 0

    def test_rate_limiter_blocks_after_limit(self):
        from src.shared.resilience.rate_limiter import RateLimiter
        limiter = RateLimiter(requests=3, window_seconds=60, redis_client=None)
        for _ in range(3):
            limiter.is_allowed("block_key")
        allowed, retry_after = limiter.is_allowed("block_key")
        assert allowed is False
        assert retry_after > 0

    def test_rate_limiter_different_keys_independent(self):
        from src.shared.resilience.rate_limiter import RateLimiter
        limiter = RateLimiter(requests=2, window_seconds=60, redis_client=None)
        limiter.is_allowed("key_a")
        limiter.is_allowed("key_a")
        # key_a is now blocked
        assert limiter.is_allowed("key_a")[0] is False
        # key_b should still be allowed
        assert limiter.is_allowed("key_b")[0] is True

    def test_rate_limit_middleware_health_exempt(self, client):
        """Health endpoints are exempt from rate limiting."""
        for _ in range(200):  # Well over any limit
            resp = client.get("/health")
            assert resp.status_code == 200

    def test_rate_limiter_falls_back_to_memory_when_redis_none(self):
        from src.shared.resilience.rate_limiter import RateLimiter
        limiter = RateLimiter(requests=5, window_seconds=60, redis_client=None)
        # Should use memory fallback without error
        allowed, _ = limiter.is_allowed("fallback_test")
        assert allowed is True


# ══════════════════════════════════════════════════════════════════════════════
# 6. Circuit Breaker
# ══════════════════════════════════════════════════════════════════════════════

class TestCircuitBreaker:
    def test_initial_state_is_closed(self):
        from src.shared.resilience.circuit_breaker import CircuitBreaker, CircuitState
        cb = CircuitBreaker("test-dep-1", failure_threshold=3, recovery_timeout=1.0)
        assert cb.state == CircuitState.CLOSED

    def test_transitions_to_open_after_threshold(self):
        from src.shared.resilience.circuit_breaker import CircuitBreaker, CircuitState
        cb = CircuitBreaker("test-dep-2", failure_threshold=3, recovery_timeout=60.0)

        def failing():
            raise RuntimeError("Simulated failure")

        for _ in range(3):
            with pytest.raises(RuntimeError):
                cb.call(failing)

        assert cb.state == CircuitState.OPEN

    def test_open_circuit_raises_circuit_open_error(self):
        from src.shared.resilience.circuit_breaker import (
            CircuitBreaker, CircuitState, CircuitOpenError
        )
        cb = CircuitBreaker("test-dep-3", failure_threshold=1, recovery_timeout=60.0)

        def failing():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            cb.call(failing)

        assert cb.state == CircuitState.OPEN

        with pytest.raises(CircuitOpenError):
            cb.call(lambda: "should not reach")

    def test_transitions_to_half_open_after_timeout(self):
        from src.shared.resilience.circuit_breaker import CircuitBreaker, CircuitState
        cb = CircuitBreaker("test-dep-4", failure_threshold=1, recovery_timeout=0.1)

        def failing():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            cb.call(failing)

        assert cb.state == CircuitState.OPEN

        time.sleep(0.2)  # Wait for recovery timeout

        # Next call should probe (HALF_OPEN)
        cb.call(lambda: "probe")  # Succeeds
        assert cb.state == CircuitState.CLOSED

    def test_manual_reset(self):
        from src.shared.resilience.circuit_breaker import CircuitBreaker, CircuitState
        cb = CircuitBreaker("test-dep-5", failure_threshold=1, recovery_timeout=60.0)

        def failing():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            cb.call(failing)

        assert cb.state == CircuitState.OPEN
        cb.reset()
        assert cb.state == CircuitState.CLOSED


# ══════════════════════════════════════════════════════════════════════════════
# 7. Storage Factory
# ══════════════════════════════════════════════════════════════════════════════

class TestStorageFactory:
    def test_resolves_local_provider(self):
        from src.shared.storage.factory import StorageFactory
        from src.shared.storage.local import LocalStorageProvider
        provider = StorageFactory.get_provider("local", local_base_dir="/tmp/test_storage")
        assert isinstance(provider, LocalStorageProvider)

    def test_local_provider_capabilities(self):
        from src.shared.storage.factory import StorageFactory
        provider = StorageFactory.get_provider("local", local_base_dir="/tmp/test_storage")
        caps = provider.capabilities()
        assert caps["provider"] == "local"
        assert isinstance(caps["supports_presigned_urls"], bool)

    def test_local_provider_health(self, tmp_path):
        from src.shared.storage.local import LocalStorageProvider
        provider = LocalStorageProvider(base_dir=str(tmp_path))
        health = provider.health()
        assert health["status"] == "ok"
        assert "latency_ms" in health

    def test_local_provider_ready(self, tmp_path):
        from src.shared.storage.local import LocalStorageProvider
        provider = LocalStorageProvider(base_dir=str(tmp_path))
        assert provider.ready() is True

    def test_unknown_provider_raises_value_error(self):
        from src.shared.storage.factory import StorageFactory
        with pytest.raises(ValueError, match="Unknown storage provider"):
            StorageFactory.get_provider("nonexistent_provider")

    def test_from_settings_resolves_local(self):
        from src.shared.storage.factory import StorageFactory
        from src.shared.config.storage import StorageSettings
        settings = StorageSettings()
        settings.provider = "local"
        provider = StorageFactory.from_settings(settings)
        assert provider is not None


# ══════════════════════════════════════════════════════════════════════════════
# 8. Dead Letter Queue
# ══════════════════════════════════════════════════════════════════════════════

class TestDeadLetterQueue:
    def test_publish_creates_pending_record(self):
        from src.shared.events.dlq import DatabaseDLQ, DeadLetterMessageDB, DLQMessageStatus
        from src.shared.events.outbox import SessionLocal, Base, engine

        Base.metadata.create_all(bind=engine)

        dlq = DatabaseDLQ(session_factory=SessionLocal)
        dlq_id = dlq.publish(
            topic="test.topic",
            event_type="TEST_EVENT",
            payload={"data": "test"},
            error_message="Simulated poison message",
            retry_count=5,
            original_message_id="original-123",
        )

        assert dlq_id is not None

        # Verify in DB
        session = SessionLocal()
        try:
            msg = session.query(DeadLetterMessageDB).execution_options(include_deleted=True).filter_by(id=dlq_id).first()
            assert msg is not None
            assert msg.status == DLQMessageStatus.PENDING
            assert msg.topic == "test.topic"
            assert msg.retry_count == 5
        finally:
            session.close()

    def test_list_pending_returns_published_messages(self):
        from src.shared.events.dlq import DatabaseDLQ
        from src.shared.events.outbox import SessionLocal, Base, engine

        Base.metadata.create_all(bind=engine)
        dlq = DatabaseDLQ(session_factory=SessionLocal)

        dlq.publish(
            topic="test.list",
            event_type="LIST_EVENT",
            payload={},
            error_message="test",
            retry_count=1,
        )

        pending = dlq.list_pending(limit=50)
        assert isinstance(pending, list)
        assert any(m["topic"] == "test.list" for m in pending)

    def test_discard_updates_status(self):
        from src.shared.events.dlq import DatabaseDLQ, DeadLetterMessageDB, DLQMessageStatus
        from src.shared.events.outbox import SessionLocal, Base, engine

        Base.metadata.create_all(bind=engine)
        dlq = DatabaseDLQ(session_factory=SessionLocal)

        dlq_id = dlq.publish(
            topic="test.discard",
            event_type="DISCARD_EVENT",
            payload={},
            error_message="test",
            retry_count=1,
        )

        result = dlq.discard(dlq_id, reason="Operator discarded in test")
        assert result is True

        session = SessionLocal()
        try:
            msg = session.query(DeadLetterMessageDB).execution_options(include_deleted=True).filter_by(id=dlq_id).first()
            assert msg.status == DLQMessageStatus.DISCARDED
        finally:
            session.close()

    def test_replay_moves_message_to_outbox(self):
        from src.shared.events.dlq import DatabaseDLQ, DeadLetterMessageDB, DLQMessageStatus
        from src.shared.events.outbox import SessionLocal, Base, engine, OutboxMessage

        Base.metadata.create_all(bind=engine)
        dlq = DatabaseDLQ(session_factory=SessionLocal)

        dlq_id = dlq.publish(
            topic="test.replay",
            event_type="REPLAY_EVENT",
            payload={"key": "value"},
            error_message="test",
            retry_count=1,
        )

        result = dlq.replay(dlq_id)
        assert result is True

        session = SessionLocal()
        try:
            msg = session.query(DeadLetterMessageDB).execution_options(include_deleted=True).filter_by(id=dlq_id).first()
            assert msg.status == DLQMessageStatus.REPLAYED
            # Verify outbox entry was created
            outbox_entry = (
                session.query(OutboxMessage)
                .execution_options(include_deleted=True)
                .filter_by(event_type="REPLAY_EVENT")
                .first()
            )
            assert outbox_entry is not None
        finally:
            session.close()


# ══════════════════════════════════════════════════════════════════════════════
# 9. Worker Lifecycle
# ══════════════════════════════════════════════════════════════════════════════

class TestWorkerLifecycle:
    def test_outbox_worker_stop_terminates_loop(self):
        """OutboxWorker.stop() must set _running=False."""
        from src.shared.events.outbox_worker import OutboxWorker
        worker = OutboxWorker(poll_interval=0.1)
        worker._running = True
        worker.stop()
        assert worker._running is False

    def test_consumer_worker_stop_terminates_loop(self):
        """ConsumerWorker.stop() must set _running=False."""
        from src.shared.events.consumer_worker import ConsumerWorker

        class FakeSubscriber:
            def consume(self, handler, timeout): pass
            def close(self): pass

        class FakeHandler:
            def process_event(self, payload): pass

        worker = ConsumerWorker.__new__(ConsumerWorker)
        worker.subscriber = FakeSubscriber()
        worker.consumer_handler = FakeHandler()
        worker._running = True
        worker._consecutive_errors = 0
        worker._start_time = time.monotonic()

        worker.stop()
        assert worker._running is False


# ══════════════════════════════════════════════════════════════════════════════
# 10. Prometheus Metrics Registration
# ══════════════════════════════════════════════════════════════════════════════

class TestPrometheusMetrics:
    def test_new_metrics_are_registered(self):
        """All new S-4 metrics must be importable and registered."""
        from src.shared.observability.prometheus import (
            DB_POOL_SIZE,
            DB_POOL_CHECKED_OUT,
            CACHE_HITS,
            CACHE_MISSES,
            QUEUE_PROCESSING_LATENCY,
            STORAGE_OPERATION_LATENCY,
            WORKER_UPTIME,
            CIRCUIT_BREAKER_STATE,
        )
        assert DB_POOL_SIZE is not None
        assert DB_POOL_CHECKED_OUT is not None
        assert CACHE_HITS is not None
        assert CACHE_MISSES is not None
        assert QUEUE_PROCESSING_LATENCY is not None
        assert STORAGE_OPERATION_LATENCY is not None
        assert WORKER_UPTIME is not None
        assert CIRCUIT_BREAKER_STATE is not None

    def test_circuit_breaker_exports_metric_on_transition(self):
        from src.shared.resilience.circuit_breaker import CircuitBreaker, CircuitState
        from src.shared.observability.prometheus import CIRCUIT_BREAKER_STATE

        dep_name = f"metric-test-dep-{uuid.uuid4().hex[:8]}"
        cb = CircuitBreaker(dep_name, failure_threshold=1, recovery_timeout=60.0)

        def failing():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            cb.call(failing)

        # After OPEN transition, verify the gauge exported 0.0 (OPEN state value)
        # Use the public collect() API to read the exported value
        gauge_samples = list(CIRCUIT_BREAKER_STATE.collect())
        assert len(gauge_samples) > 0
        found = False
        for family in gauge_samples:
            for sample in family.samples:
                if sample.labels.get("dependency") == dep_name:
                    assert sample.value == 0.0, f"Expected 0.0 for OPEN state, got {sample.value}"
                    found = True
        assert found, f"No metric sample found for dependency '{dep_name}'"
