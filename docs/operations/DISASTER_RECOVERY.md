# Disaster Recovery & Operational Objectives

## Service Level Objectives (SLOs)

| Metric | Objective | Measurement | Consequence of Breach |
|--------|-----------|-------------|-----------------------|
| API Availability | 99.9% uptime | Synthetics / Prometheus | PagerDuty incident, halt non-critical deployments. |
| Event Publishing Latency | P99 < 500ms | Outbox Relay Metrics | Investigate Kafka cluster health. |
| Projection Freshness | < 5 minutes lag | Metric: time() - last_updated | Alert Domain Owner. |
| Notification Success | 99% success rate | Provider Callback Webhooks | Escalate to Provider Support. |

## Disaster Recovery Objectives

### RPO (Recovery Point Objective)
**Target: < 5 Minutes**
- **Definition**: The maximum acceptable amount of data loss during a catastrophic infrastructure failure (e.g., total AWS region loss).
- **Mechanism**: PostgreSQL Continuous Archiving (WAL shipping) to an offsite S3 bucket every 5 minutes.

### RTO (Recovery Time Objective)
**Target: < 4 Hours**
- **Definition**: The maximum acceptable time to restore the entire platform to a functional state in a secondary region.
- **Mechanism**: Infrastructure-as-Code (Terraform) to spin up EKS/RDS in a new region + WAL restore script.

## Backup Verification
- **Frequency**: Weekly
- **Procedure**: Automated CI job restores the latest production DB snapshot into a sanitized staging environment and runs the Canonical E2E Vertical Slice test against it.

## Restore Verification
- **Frequency**: Bi-Annually
- **Procedure**: Full Game Day (Scenario: Total Region Loss). Engineering teams execute terraform apply in an isolated AWS account and measure MTTR.
