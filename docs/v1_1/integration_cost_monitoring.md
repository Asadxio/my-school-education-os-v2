# Cost Monitoring & Usage Tracking

This document defines the metrics collection for tracking third-party API transaction costs and usage quotas.

## 1. Cost & Usage Database Schema

To track usage and API expenses:

```sql
CREATE TABLE integration_cost_logs (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    provider_name VARCHAR(64) NOT NULL,
    metric_type VARCHAR(32) NOT NULL,     -- 'email_sent', 'ai_tokens', 'sms_sent'
    units_consumed INTEGER NOT NULL,
    estimated_cost NUMERIC(10, 4) NOT NULL,
    logged_at TIMESTAMPTZ NOT NULL
);
```

## 2. Usage Tracking Logic

*   **Email/SMS Dispatch**: Hook increments count upon successful delivery webhook feedback.
*   **LLM calls**: Parse token consumption from API response headers (e.g. `usage.total_tokens`).
*   **Billing reporting**: Dashboards aggregate cost records monthly to give school owner stats on infrastructure costs.
