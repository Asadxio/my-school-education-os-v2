# Integration Policy Engine

This document details the rule-based logic for dynamic provider switching based on geolocation, quotas, and fallback criteria.

## 1. Routing Policy Schema

The policy engine evaluates active rules before routing request payloads:

```json
{
  "policyId": "payment_route_policy",
  "rules": [
    {
      "condition": "tenant.region == 'IN'",
      "primaryProvider": "razorpay",
      "fallbackProvider": "stripe"
    },
    {
      "condition": "provider.sms_quota < 100",
      "primaryProvider": "twilio",
      "fallbackProvider": "messagebird"
    }
  ]
}
```

## 2. Execution Flow

*   **Parse**: The `CapabilityResolver` loads the routing rules.
*   **Evaluate**: Checks variables (e.g. region, payment amount, active pings, quota counters).
*   **Route**: Executes call against the resolved adapter target.
