# Enterprise Architecture Specification — My School Education OS

## 1. System Architecture Diagram

```mermaid
graph TD
    ClientWeb["Next.js Web Client (apps/web)"] --> APIGateway["CORS & Request ID Middleware (/api/v1)"]
    ClientMobile["React Native Expo Mobile (apps/mobile)"] --> APIGateway
    APIGateway --> TenantResolver["Multi-Tenant Resolver (X-Tenant-ID)"]
    TenantResolver --> FastAPI["FastAPI Domain Controllers (backend/src/api)"]
    FastAPI --> ServiceLayer["Clean Architecture Domain Services"]
    ServiceLayer --> Repository["Repository Interface (BaseRepositoryInterface)"]
    Repository --> SQLImpl["SQLAlchemy Implementation (infra/sql_repository)"]
    SQLImpl --> Postgres[("PostgreSQL 16 Multi-Tenant DB")]
    ServiceLayer --> RedisCache[("Redis 7 Cache & Config")]
    ServiceLayer --> EventBus["Event Bus Foundation (core/events)"]
    ServiceLayer --> S3Storage[("MinIO / S3 Storage")]
```

---

## 2. Request Flow & Multi-Tenant Lifecycle

1. **Ingress**: Request hits `/api/v1/...` endpoint.
2. **Middleware**:
   - Generates or propagates `X-Request-ID`.
   - Extracts `X-Tenant-ID` header and validates against Tenant Configuration layer.
   - Sets OpenTelemetry tracing context (`traceparent`).
3. **Controller Layer**: Validates input schema via Pydantic v2 models.
4. **Service Layer**: Executes domain logic decoupled from persistence via Dependency Injection (`Depends`).
5. **Repository Layer**: Scopes queries strictly by `tenant_id` and excludes records where `deleted_at IS NOT NULL`.
6. **Response Envelope**: Wraps payload into strict `APIResponse[T]` structure:
   ```json
   {
     "success": true,
     "message": "Operation successful",
     "data": { ... },
     "error_code": null,
     "request_id": "req_...",
     "timestamp": "2026-07-13T17:25:00Z"
   }
   ```
