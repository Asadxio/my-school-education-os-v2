# Product Configuration Manual — Version 1.0
## My School Education OS

This manual contains details for configuring platform settings, branding templates, email/notifications, storage backends, and billing.

---

## 1. Platform & Tenant Configurations

Platform parameters are saved in the `platform_settings` table.

### Common Platform Settings
* `allow_self_registration` (`true`/`false`): Allows parent and student accounts to sign up without admin pre-creation.
* `auto_fee_invoicing` (`true`/`false`): Controls if fee plan invoices are auto-generated on academic year rollover.
* `enable_notifications` (`true`/`false`): Globally toggles notification template dispatches.

---

## 2. Branding & White Label Resolution

The Branding pipeline is loaded per tenant or resolved from domain mappings.

### Theme Variables in `PlatformBrandingDB`
* `primary_color` (hex string, e.g. `#4F46E5`): Dominant color for headers, menus, and dashboard accents.
* `secondary_color` (hex string, e.g. `#06B6D4`): Secondary accent color for call-to-actions.
* `logo_url` (absolute path / Cloudfront URL): Path to tenant logo.
* `theme_mode` (`light`/`dark`): Set theme mode.

---

## 3. Feature Flags & Licensing Tiers

Platform feature flags are resolved hierarchically:
```text
Platform defaults -> Subscription Plan -> Tenant Overrides -> Temporary Overrides
```

### Supported Features
* `ai_insights`: Toggles access to AI reports and recommendations.
* `custom_reports`: Toggles access to analytics dashboards.
* `timetable_substitution`: Toggles the automatic teacher substitution generator engine.

---

## 4. Unified Storage & Email Providers

* **Storage Abstraction**: Configured via environment parameters. The app exposes a standard factory that resolves the storage client to `LocalFileProvider` (local files directory) or `S3Provider` (AWS S3 client).
* **Email Template Providers**: Configured via the `EmailTemplateProvider` abstraction. Default provider: `DefaultHtmlProvider`. Pluggable SMTP or AWS SES providers can be registered to the provider factory.

---

## 5. Supported Environment Variables

| Variable Name | Purpose | Example Value |
|---|---|---|
| `DATABASE_URL` | State database connection string | `postgresql://postgres:pwd@pg:5432/db` |
| `REDIS_URL` | Redis cache connection string | `redis://localhost:6379/0` |
| `KAFKA_BOOTSTRAP_SERVERS` | Event broker bootstrap hosts | `kafka:9092` |
| `KEYCLOAK_SERVER_URL` | Identity server cert lookup host | `http://keycloak:8080` |
| `STORAGE_PROVIDER` | Active cloud storage engine | `LOCAL` / `AWS_S3` |
| `LOCAL_STORAGE_DIR` | Storage root path for Local provider | `./storage` |
| `AWS_ACCESS_KEY_ID` | IAM credentials for S3 uploads | `AKIA...` |
| `AWS_SECRET_ACCESS_KEY` | IAM credentials for S3 uploads | `secret` |
| `AWS_STORAGE_BUCKET_NAME` | KMS encrypted S3 bucket | `school-os-prod-docs` |
| `SMTP_SERVER` | SMTP host for template emails | `smtp.mailgun.org` |
| `PORT` | Application server port | `8000` |
