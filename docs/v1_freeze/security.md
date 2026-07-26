# Security Documentation & Governance — Version 1.0
## My School Education OS

This document covers all authentication, authorization, data isolation, and cryptographic governance rules.

---

## 1. Authentication & Token Architecture

### Keycloak OIDC Integration
My School Education OS delegates user identity management to an external OIDC provider (Keycloak).
* **Protocol**: OpenID Connect (OIDC) Authorization Code Flow with PKCE.
* **Token Standard**: JSON Web Tokens (JWT) signed using RSA (RS256).
* **Validation**: Tokens are validated locally by the core app using Keycloak's JSON Web Key Set (JWKS) public endpoints, caching keys to eliminate latency.
* **Access Tokens**: Short-lived tokens (expire in 15 minutes) carrying the user claims, tenant assignment, and client roles.
* **Refresh Tokens**: Long-lived tokens (expire in 7 days) stored securely in client cookies (HTTPOnly, Secure, SameSite=Strict).

---

## 2. Tenant Isolation & Row-Level Security

Tenant data separation is strictly enforced at the database driver/ORM level.
* **Metadata Scoping**: Every database entity inherits the `EnterpriseBase` class, which mandates a `tenant_id` column.
* **Query Filter Interception**: SQLAlchemy `do_orm_execute` intercepts all query compilation steps. If the execution context does not specify `include_deleted`, the filter automatically injects:
  ```sql
  WHERE tenant_id = :current_tenant_id AND deleted_at IS NULL
  ```
  This is a fail-safe mechanism: even if a developer forgets to filter by tenant in their repository queries, the database session driver enforces it.

---

## 3. RBAC & Dynamic Permission Resolution

Role-Based Access Control (RBAC) is configured in Keycloak and mapped to internal permission matrices:
1. **Super Admin**: Platform-wide configuration, impersonation capabilities, global feature flag overrides, and subscription plan management.
2. **School Owner**: Full administrative privileges over their specific tenant.
3. **Principal**: Academic management, staff roles allocation, and reporting.
4. **Office Staff**: Financial entries, applicant reviews, and inventory tracking.
5. **Teacher**: Attendance entry, grade submissions, timetable viewing, and student communications.
6. **Student / Parent**: View-only timetable, grade view, noticeboard access, and Parent-Teacher Meeting slots scheduling.

---

## 4. File Upload Security

All document uploads are processed through a hardened pipeline:
* **EXIF Metadata Stripping**: To prevent location and device tracing leaks, all uploaded images are passed through an EXIF metadata removal pipeline (using Pillow) before storage writes.
* **SVG Sanitization**: SVG uploads are sanitized using XML parser guards to prevent XML External Entity (XXE) injection and stored XSS vectors.
* **Duplicate Detection (File Hashing)**: Files are processed via SHA-256 hash digests. If a matching file hash is found in the database, the physical storage layer duplicates the DB metadata reference without writing a duplicate file block to the storage provider (reducing storage costs and detecting duplicates).
* **MIME Type Whitelisting**: Uploads are restricted by strict extension and magic byte headers validation.

---

## 5. Middleware Resiliency

### Rate Limiting & Fail-safe Redis Fallback
API endpoints are protected by rate limiters. If the Redis server becomes unavailable:
* The rate-limiting middleware catches the connection exception.
* It gracefully falls back to an in-memory, thread-safe slide-window implementation.
* Once Redis comes back online, it reconnects automatically.

### Security Headers Middleware
Every HTTP response includes standard OWASP-recommended security headers:
```text
Content-Security-Policy: default-src 'self'; frame-ancestors 'none'; object-src 'none';
Strict-Transport-Security: max-age=63072000; includeSubDomains; preload
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: geolocation=(), camera=(), microphone=()
```

---

## 6. OWASP Top 10 Compliance Checklist

- [x] **A01: Broken Access Control**: Scoped database transactions via ORM query interception and strict Keycloak-based RBAC verification.
- [x] **A02: Cryptographic Failures**: All data in transit uses TLS 1.3. Sensitive fields (e.g. passwords, client keys) are encrypted via Bcrypt/Aead.
- [x] **A03: Injection**: SQLAlchemy parameters prevent SQL injection. XML/SVG sanitizers prevent XXE.
- [x] **A04: Insecure Design**: Bounded domain context encapsulation and transactional events keep boundaries decoupled.
- [x] **A05: Security Misconfiguration**: Default headers configured. CORS origins strict-whitelists only.
- [x] **A06: Vulnerable Components**: Dependency check automation. All docker images use pinned base tags.
- [x] **A07: Identification & Auth**: Keycloak handles complex password policies, locked accounts, and MFA.
- [x] **A08: Software & Data Integrity**: JWT token signatures verified. JSON schema validation on all Kafka events.
- [x] **A09: Security Logging & Monitoring**: Audit logs trace every critical transaction with user reference.
- [x] **A10: Server-Side Request Forgery**: Network controls restrict server egress. Custom domains dns resolver restricted.
