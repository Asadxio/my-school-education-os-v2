# Game Day Scenarios

This document formalizes repeatable operational Game Day exercises to validate platform resilience. These scenarios must be executed quarterly.

## Scenario 1: Message Broker Outage (Kafka Unavailable)
- **Failure Injected**: Scale Kafka StatefulSet to 0 replicas.
- **Expected Behavior**: 
  - Publishers buffer outgoing events in the Transactional Outbox (PostgreSQL).
  - APIs remain 100% available for synchronous writes (e.g. Lead creation).
  - Consumers stop processing and log connection retries.
- **Alert Fired**: `OutboxPublisherLag` (>1000 messages pending)
- **Recovery Procedure**: Scale Kafka back to 3 replicas.
- **Maximum Recovery Time**: Kafka startup (~30s). Backlog drains at >500 msgs/sec.
- **Success Criteria**: 0 dropped events. Outbox queue drains to 0. Projections eventually consistent.

## Scenario 2: Primary Database Unavailable (PostgreSQL)
- **Failure Injected**: Terminate the primary PostgreSQL writer instance.
- **Expected Behavior**:
  - synchronous API writes (POST/PUT) fail with 503 Service Unavailable.
  - Consumers fail to commit Inbox/Business state and crash loop.
  - Events buffer in Kafka topic partitions.
- **Alert Fired**: `DatabaseUnavailable` and `HealthEndpointFailure`
- **Recovery Procedure**: Automated DB failover promotes read-replica to primary.
- **Maximum Recovery Time**: 60 seconds.
- **Success Criteria**: Once DB is writable, APIs recover automatically. Consumers reconnect, resume polling, and process the Kafka backlog in order. No partial transactions exist.

## Scenario 3: 3rd Party API Outage (Communication Provider)
- **Failure Injected**: Blackhole egress traffic to Twilio/SendGrid IPs.
- **Expected Behavior**:
  - `Communication` consumers fail to dispatch SMS/Email.
  - Event processing fails.
  - Messages exceed max retries and route to DLQ.
- **Alert Fired**: `NotificationDispatchFailure` and `DLQNotEmpty`.
- **Recovery Procedure**: Restore egress rules. Replay DLQ messages via CoreCLI.
- **Maximum Recovery Time**: MTTR of external provider.
- **Success Criteria**: No notifications lost. 100% of DLQ successfully replayed once provider restores service.

## Scenario 4: Redis Cache Eviction / Outage
- **Failure Injected**: Flush entire Redis cache cluster.
- **Expected Behavior**:
  - Cache misses spike to 100%.
  - Database read IOPS spike as services fallback to primary SQL lookups.
- **Alert Fired**: `CacheHitRatioDrop` (Custom)
- **Recovery Procedure**: None required. Cache naturally repopulates.
- **Maximum Recovery Time**: N/A (Performance degrades, functionality remains intact).
- **Success Criteria**: 0 user-facing 500 errors. Platform gracefully handles DB load.
