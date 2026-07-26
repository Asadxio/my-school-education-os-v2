# Enterprise Threat Model — My School Education OS

This document outlines the mandatory mitigations for the 9 core enterprise threat categories across the platform.

---

## 1. Authentication Threats
- **Threat**: Credential brute forcing and token interception.
- **Mitigation**: Secure password storage via bcrypt/Argon2. Short-lived stateless JWT Access Tokens (`15m`) coupled with rotating HTTP-only, Secure, SameSite Refresh Tokens (`7d`).

## 2. Authorization Threats
- **Threat**: Horizontal/Vertical privilege escalation.
- **Mitigation**: Role and Attribute Based Access Control (`RBAC`/`ABAC`) verified via strict FastAPI Dependency Injection before entering controller/service logic.

## 3. SQL Injection (SQLi)
- **Threat**: Malicious SQL injection payloads in queries.
- **Mitigation**: Zero raw SQL string interpolation. All database interactions must use `SQLAlchemyBaseRepository` with parameterized SQLAlchemy ORM queries.

## 4. Cross-Site Scripting (XSS)
- **Threat**: Script injection into web or mobile views.
- **Mitigation**: Output sanitization, React/Next.js automatic JSX encoding, and strict Content-Security-Policy (`CSP`) headers.

## 5. Cross-Site Request Forgery (CSRF)
- **Threat**: Forged state-changing requests from authenticated browsers.
- **Mitigation**: Strict `SameSite=Strict` cookie policies and CORS origin whitelisting (`ALLOWED_ORIGINS`).

## 6. Server-Side Request Forgery (SSRF)
- **Threat**: Abusing backend servers to fetch internal network resources.
- **Mitigation**: Strict URL parsing and network domain whitelisting on outbound HTTP integrations.

## 7. Rate Limiting Denial of Service
- **Threat**: API flooding and resource exhaustion.
- **Mitigation**: Redis-backed sliding window rate limiter per IP and per `X-Tenant-ID` header (`DEFAULT: 600 req/min`).

## 8. Multi-Tenant Isolation Bleed
- **Threat**: Tenant A reading or modifying Tenant B's records.
- **Mitigation**: Repository base class automatically injects `WHERE tenant_id = :tenant_id` on all read/write operations.

## 9. Secrets Management
- **Threat**: Leaking credentials in version control or build logs.
- **Mitigation**: Zero secrets stored in git repository. Configuration injected exclusively via Pydantic environment settings.
