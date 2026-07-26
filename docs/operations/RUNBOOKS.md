# Platform Operational Runbooks

These runbooks dictate diagnosis and recovery procedures for the PlatformSLO alerts configured in Prometheus. They form the standard operating procedure for the platform.

## Alert: HealthEndpointFailure
- **Cause**: A core microservice (CRM, Admissions, etc.) failed its readiness/liveness probe, likely due to a crash, database disconnect, or infinite loop.
- **Diagnosis**: 
  1. Open Grafana `Platform Event Bus & Service Health` dashboard.
  2. Query Loki for ERROR level logs from the failing service.
  3. Check DB saturation (connection pool exhausted).
- **Recovery**: If DB pool is exhausted, scale down consumers briefly to drain. If service is OOM, Kubernetes will auto-restart; investigate memory leak via tracing.
- **Escalation**: L2 Platform Infrastructure Team.

## Alert: CQRSProjectionLag (> 5 minutes)
- **Cause**: The Analytics (or other read-model) consumer is failing to process `NotificationDispatched` events at the rate they are being published, or the consumer has crashed completely.
- **Diagnosis**:
  1. Check `Events Consumed/sec` vs `Events Published/sec` in Grafana.
  2. Check Jaeger trace for the `AnalyticsService.handle_notification_dispatched` span to identify bottleneck (e.g., slow DB upsert).
- **Recovery**: Increase consumer parallelism or horizontally scale the Analytics pods.
- **Escalation**: Domain Owner (Analytics Team).

## Alert: NotificationDispatchFailure (> 1% Error Rate)
- **Cause**: The 3rd-party delivery provider (e.g. SendGrid/Twilio) is returning 5xx, or network egress is blocked.
- **Diagnosis**: 
  1. Query Loki for `event_type=NotificationDispatched` and `severity=ERROR`.
  2. Check external provider status page.
- **Recovery**: Events will automatically be buffered in the Outbox. No data is lost. Wait for provider recovery, then verify Outbox relays drain correctly.
- **Escalation**: None (Provider dependent), unless error persists > 30 minutes.

## Alert: DLQNotEmpty
- **Cause**: An event failed business validation inside a consumer repeatedly (exceeding max retries). This is a poisonous message or schema mismatch.
- **Diagnosis**:
  1. Query DLQ table for the `event_id`.
  2. Extract the `correlation_id` and view the full distributed trace in Jaeger.
  3. Validate the raw payload against the Event Registry schema.
- **Recovery**: Fix the consumer bug, deploy the fix, and replay the event from the DLQ via the Developer CLI.
- **Escalation**: Domain Owner of the failing consumer.

## Alert: OutboxPublisherLag
- **Cause**: The background Outbox relay worker is stuck, or Kafka is down/rejecting connections.
- **Diagnosis**: 
  1. Check Kafka broker health.
  2. Check Outbox worker logs for `connection refused`.
- **Recovery**: Restart Kafka. Restart Outbox workers. Because of the Transactional Outbox pattern, no business state is corrupted.
- **Escalation**: L2 Platform Infrastructure Team.
