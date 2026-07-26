# Version Support & Lifecycle Policy

This policy defines support durations, patch releases, and version lifecycles for **My School Education OS** releases.

## 1. Release Support Lifecycle

| Release Class | Target Release | Active Support | Security Maintenance | End of Support (EOL) |
|---|---|---|---|---|
| **v1.0.x (LTS)** | `v1.0.0` | 12 Months | 24 Months | July 27, 2028 |
| **v1.1.x** | Future minor | 6 Months | 12 Months | To be decided |

## 2. Release & Maintenance Procedures

### Patch Releases (`v1.0.1`, `v1.0.2`, etc.)
*   **Cadence**: Bi-weekly (for standard non-blocking bug fixes) or immediate (for critical CVEs and vulnerabilities).
*   **Scope**: Bug fixes and security patches only. Zero database schema migrations or breaking changes are allowed in patch releases.

### Deprecation and EOL
*   **Announcement**: API features deprecations must be announced 6 months before EOL.
*   **Deprecation Period**: Deprecated elements will trigger standard warnings in API headers before removal.
*   **Security Patches**: Backported to all active LTS versions.
