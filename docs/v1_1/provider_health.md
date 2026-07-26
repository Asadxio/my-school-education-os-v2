# Provider Health & Latency Monitoring

This document details the active health probe loops, quota tracking, and degradation states for external providers.

## 1. Provider Health Diagnostic Metrics

Every active provider is monitored end-to-end to verify capacity and availability:

| Metric Indicator | Description | SLA Threshold | Alert Action |
|---|---|---|---|
| **Health Status** | Ping response to verification endpoint | `HTTP 200` | Mark adapter offline on failure |
| **Ping Latency** | Time taken to process simple call | `<150ms` | Trigger slow latency alert |
| **Success Ratio** | Ratio of success to fail in last 100 calls | `>99.5%` | Trip circuit breaker |
| **Quota Tracker** | Remaining quota balance (e.g. SMS, AI tokens)| `>15%` | Dispatch low-quota email alert |

## 2. Health Monitoring Loop

*   **Cadence**: Cron task runs every 60 seconds.
*   **Trigger**: If an adapter ping fails 3 times consecutively:
    1.  Sets `is_active = FALSE` in `integration_providers`.
    2.  Prompts the Capability Resolver to route traffic to the backup provider.
    3.  Dispatches Slack/SMS page to the operations team.
