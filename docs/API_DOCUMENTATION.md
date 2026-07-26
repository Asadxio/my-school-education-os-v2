# Enterprise API Specification & Deprecation Policy

## 1. Mandatory Response Envelope

Every endpoint in My School Education OS returns the exact uniform envelope:

```typescript
interface ApiResponse<T> {
  success: boolean;
  message: string;
  data: T | null;
  error_code: string | null;
  request_id: string;
  timestamp: string; // ISO 8601 UTC
}
```

## 2. Mandatory HTTP Headers

| Header | Direction | Description |
|---|---|---|
| `X-Tenant-ID` | Request | UUIDv7 identifying the target educational institution |
| `X-Request-ID` | Request / Response | Distributed request tracing identifier |
| `Authorization` | Request | Bearer JWT Access Token |
| `Deprecation` | Response | RFC 8594 timestamp when an endpoint enters deprecation |
| `Sunset` | Response | RFC 1123 date when an endpoint will be retired |

## 3. API Versioning & Lifecycle Policy

1. **Semantic Versioning**: All internal packages follow SemVer (`MAJOR.MINOR.PATCH`).
2. **URI Versioning Prefix**: All HTTP routes must begin with `/api/v1/...`. Unversioned endpoints are strictly forbidden.
3. **Backward Compatibility Rule**: Adding optional request fields or response properties does not trigger a major version bump.
4. **Deprecation Window**: Breaking API modifications require a mandatory **12-month deprecation notice**. Endpoints return HTTP `Deprecation` and `Sunset` headers throughout the window before retirement (`HTTP 410 Gone`).
