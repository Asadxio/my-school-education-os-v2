# Service Level Objectives (SLO) & SLA Policy

This document defines the service level metrics, availability targets, and support guidelines for the **My School Education OS** platform.

## 1. SLA Performance Targets

| Service Target | Metric Indicator (SLI) | Target SLA | Error Budget |
|---|---|---|---|
| **API Availability** | Inbound HTTP status codes (excluding 4xx) | **99.9%** availability | `0.1%` (43m/month) |
| **API Latency** | Median round-trip time for simple reads | **<50ms** response | `5%` leeway |
| **Database RTO** | Failover fail/restore time duration | **<5 minutes** | Not to exceed 2/year |
| **Restore RPO** | Maximum data loss duration on recovery | **<1 hour** | 0% loss target |
| **Support Response**| Ticket assignment and agent reply time | **<2 hours** (Priority 1) | 95% compliance |

## 2. Recovery targets
*   **Backup Verification**: Weekly automated restores are executed to verify backup reliability.
*   **Health Probe Check**: Gateway checks read probes every 5s; unresponsive backends are dropped from the active upstream pool in 10s.
*   **Alert escalation**: Alerts unresolved in 15 minutes are escalated automatically to secondary engineers.
