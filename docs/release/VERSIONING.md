# Versioning Policy — My School Education OS

This document defines the versioning strategy for all packages, APIs, and mobile releases in the My School Education OS monorepo.

---

## Semantic Versioning

All packages follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html):

```
MAJOR.MINOR.PATCH
```

| Component | Increment When |
|-----------|---------------|
| **MAJOR** | Introducing incompatible API changes, breaking schema migrations, or removing deprecated features after the sunset window. |
| **MINOR** | Adding new functionality in a backward-compatible manner (new endpoints, optional fields, feature flags). |
| **PATCH** | Backward-compatible bug fixes, security patches, documentation corrections, and dependency updates with no API surface changes. |

### Pre-release Identifiers

Pre-release versions use a hyphen-separated identifier appended to the version:

```
1.2.0-alpha.1
1.2.0-beta.3
1.2.0-rc.1
```

Pre-release versions have lower precedence than the associated release and are never deployed to production.

---

## API Versioning Strategy

All public-facing REST and GraphQL APIs are versioned using a **URL prefix**:

```
/api/v1/students
/api/v2/students
```

### Rules

1. **New versions** are introduced only when backward-incompatible changes are required.
2. **Additive changes** (new optional fields, new endpoints) do not require a version bump — they are added to the current version.
3. **Each API version** maps to a dedicated router module in the backend, enabling independent middleware and validation.

---

## Deprecation Policy

| Rule | Detail |
|------|--------|
| **Minimum supported versions** | At least **2 API versions** are supported concurrently at all times. |
| **Sunset window** | Deprecated versions receive a minimum **6-month sunset period** from the date of deprecation notice. |
| **Deprecation header** | Deprecated endpoints return the `Sunset` HTTP header ([RFC 8594](https://www.rfc-editor.org/rfc/rfc8594)) and a `Deprecation` header with the deprecation date. |
| **Communication** | Deprecation notices are published in the CHANGELOG, API documentation, and via stakeholder email at least 60 days before the sunset window begins. |
| **Removal** | After the sunset date, deprecated endpoints return `410 Gone` for one release cycle before being fully removed from the codebase. |

### Lifecycle Example

```
v1 released          ─── Jan 2026
v2 released          ─── Jul 2026  (v1 deprecated, sunset = Jan 2027)
v1 returns 410 Gone  ─── Jan 2027
v1 code removed      ─── Apr 2027  (next MAJOR release)
```

---

## Build Metadata

Build metadata is appended with a `+` sign and carries no precedence weight:

```
1.0.0+20260714.abc1234
      │        │
      │        └─ short Git SHA
      └────────── build date (YYYYMMDD)
```

Build metadata is embedded into Docker image labels (`org.opencontainers.image.revision`) and the `/health` endpoint response for traceability.

---

## Mobile Version Management (EAS)

Mobile releases managed through [Expo Application Services (EAS)](https://docs.expo.dev/eas/) follow a parallel versioning scheme:

| Field | Source | Example |
|-------|--------|---------|
| `version` (user-visible) | Mirrors the monorepo semantic version | `1.2.0` |
| `buildNumber` (iOS) / `versionCode` (Android) | Auto-incremented by EAS Build or CI | `42` |

### OTA Updates

Over-the-air (OTA) updates via EAS Update are scoped to a **runtime version** string that combines the SDK version and the native module fingerprint:

```json
{
  "runtimeVersion": {
    "policy": "fingerprint"
  }
}
```

A new native build is required only when the runtime version changes (native dependency added/removed). JavaScript-only changes are delivered via OTA without an app-store submission.

### Release Channels

| Channel | Purpose | Auto-publish |
|---------|---------|-------------|
| `development` | Local simulators, internal testing | On every push to `develop` |
| `staging` | QA and UAT | On merge to `release/*` |
| `production` | App Store / Google Play | Manual promotion from staging |
