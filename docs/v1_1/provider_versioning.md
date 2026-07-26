# Provider Versioning & Deprecation Policy

This policy outlines how API versioning, deprecation milestones, and SDK updates are managed for third-party adapters.

## 1. Version Mapping Contract

Each provider metadata entry tracks the current and supported version levels:

```json
{
  "provider": "stripe",
  "apiVersion": "2023-10-16",
  "adapterVersion": "v1.2",
  "deprecationDate": "2027-12-31",
  "migrationNotesUrl": "https://docs.myschoolos.com/migrations/stripe-v1.2"
}
```

## 2. Deprecation Workflow

1.  **Announcement**: When a provider announces API retirement, the deprecated date is added to the registry metadata.
2.  **Telemetry Warning**: Logger triggers warnings on telemetry dashboards for any tenant using deprecated endpoints.
3.  **Automatic Upgrade**: System prompts tenant admins to update credentials or switch to the latest adapter.
