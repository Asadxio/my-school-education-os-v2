# Horizontal & Vertical Scaling Guide

This guide defines sizing rules and node scaling thresholds for the platform.

## 1. Node Threshold Trigger Limits

Scale resource capacity horizontally based on monitoring metrics:

| Metric Indicator | Threshold Limit | Scale Action |
|---|---|---|
| **CPU Load** | `>80%` sustained for 3m | Add +1 worker pod replica. |
| **Memory usage** | `>85%` sustained for 3m | Restart container (if leak suspected) or increase RAM allocation. |
| **Worker Queue backlog** | `>500` items in Kafka | Add +2 Kafka listener consumer pods. |
| **Active DB connections**| `>75%` of `max_connections` | Upgrade PostgreSQL node class or enable PgBouncer. |

## 2. Horizontal Scaling Command Reference

If deploying in a Kubernetes environment:

*   **Scale admissions service**:
    ```bash
    kubectl scale deployment admissions-service --replicas=5
    ```
*   **Scale academics service**:
    ```bash
    kubectl scale deployment academics-service --replicas=5
    ```
*   **Scale Kafka consumers**:
    Increase Kafka consumer count to match partition count (e.g. 3 partitions = 3 consumers).
