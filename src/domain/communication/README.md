# Communication Hub Architectural Refinements

As per the CTO's directive, the following architectural refinements govern the Communication capability.

## 1. Provider Abstraction
`NotificationDispatch` must remain entirely provider-agnostic. 
Actual physical delivery to end users (via SMTP, SES, SendGrid, Twilio, WhatsApp, Push) will happen through polymorphic `IDeliveryProvider` implementations. The domain logic dictates **what** to send and to **whom**, while the provider dictates **how**.

## 2. Template Versioning & Rendering Audit
To guarantee historical reproducibility and compliance, `NotificationDispatch` must capture the exact rendering context:
- `template_version`: The strict version of the template used at dispatch time.
- `rendered_subject_hash`: A cryptographic hash of the rendered subject line.
- `rendered_body_hash`: A cryptographic hash of the rendered body.

*Note: The system avoids storing fully rendered bodies indefinitely unless mandated by regulation. Hashes provide tampering protection while minimizing database bloat.*

## 3. Preference Resolution
The decision tree for determining the correct delivery channel and parameters follows a strict, immutable, and deterministic precedence order:

1. **Global** (e.g., System-wide emergency broadcast overrides)
2. **Category** (e.g., Financial Alerts, Marketing, Security)
3. **Channel** (e.g., Email, SMS, Push)
4. **Template Override** (e.g., A specific template forces SMS regardless of standard preference)

This resolution order guarantees predictability and respects the user's communication limits.
