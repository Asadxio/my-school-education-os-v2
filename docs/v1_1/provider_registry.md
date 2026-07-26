# Dynamic Provider Registry & Capability Discovery

This document details the registry schemas, discovery logic, and runtime switching configuration parameters.

## 1. Provider Registry Schema

All integrations are cataloged in the registry metadata database:

```sql
CREATE TABLE integration_providers (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(64) UNIQUE NOT NULL,      -- 'stripe', 'razorpay', 'sendgrid'
    category VARCHAR(32) NOT NULL,         -- 'payment', 'email', 'sms', 'ai'
    version VARCHAR(16) NOT NULL,
    config_schema JSONB NOT NULL,          -- JSON Schema validating credentials
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL
);
```

## 2. Capability Resolution & Discovery

At runtime, the registry parses provider compatibility tags to identify which adapter handles a request:

```
[Request: Send WhatsApp] ──► [Registry lookup: category='sms', capability='whatsapp']
                                                     │
                                                     ▼
                                          [WhatsAppBusinessAdapter]
```

## 3. Dynamic Provider Switching

SaaS tenants customize preferred providers in their integration dashboard settings. For instance, Tenant A maps payment traffic to Stripe, while Tenant B routes transactions to Razorpay. No server deployment or restart is required.
