# Public API & Event Schema Contracts — Version 1.0
## My School Education OS

This document freezes all public REST payloads, DTO schemas, and event schemas.

---

## 1. Freezing REST API DTO Contracts

The REST interface uses strict Pydantic payload definitions. These DTO classes must not be modified in version 1.0 to preserve backward compatibility.

### Tenant Provisioning Signup Request DTO
**File**: `src/domain/onboarding/presentation/api.py`
```json
{
  "school_name": "string (required, min_length=3)",
  "school_email": "string (required, email format)",
  "school_phone": "string (required, phone format)",
  "principal_email": "string (required, email format)",
  "principal_password": "string (required, min_length=8)",
  "draft_data": {
    "primary_color": "string (hex format, optional)",
    "secondary_color": "string (hex format, optional)",
    "logo_url": "string (url format, optional)",
    "theme_mode": "string (light/dark, optional)"
  }
}
```

### Fee Plan Request DTO
**File**: `src/domain/finance/presentation/api.py`
```json
{
  "name": "string (required)",
  "description": "string (optional)",
  "total_amount": "number (decimal precision 10,2)",
  "due_date": "string (ISO datetime format)",
  "items": [
    {
      "name": "string",
      "amount": "number"
    }
  ]
}
```

---

## 2. Freezing Event Schemas

All events published to Kafka must conform to versioned JSON Schemas stored in the `/schemas` directory.

### `TenantProvisioned` Schema (v1)
**File**: `schemas/onboarding/tenant_provisioned_v1.json`
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "TenantProvisioned",
  "type": "object",
  "properties": {
    "tenant_id": { "type": "string" },
    "school_name": { "type": "string" },
    "logo_url": { "type": ["string", "null"] },
    "primary_color": { "type": "string" },
    "secondary_color": { "type": "string" },
    "theme_mode": { "type": "string", "enum": ["light", "dark"] }
  },
  "required": ["tenant_id", "school_name", "primary_color", "secondary_color", "theme_mode"]
}
```

### `FeeAssessed` Schema (v1)
**File**: `schemas/finance/fee_assessed_v1.json`
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "FeeAssessed",
  "type": "object",
  "properties": {
    "student_id": { "type": "string" },
    "fee_plan_id": { "type": "string" },
    "amount": { "type": "number" },
    "due_date": { "type": "string" }
  },
  "required": ["student_id", "fee_plan_id", "amount", "due_date"]
}
```
