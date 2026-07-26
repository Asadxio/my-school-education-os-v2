# ADR 0005: Hybrid Multi-Tenant Isolation Architecture

- **Status**: Accepted
- **Context**: Scaling from 1 to 100,000+ educational institutions requires secure tenant isolation without excessive database connection pooling overhead.
- **Decision**: Implement row-level multi-tenancy (`tenant_id` UUID column on all entities) combined with automated Tenant Context resolution middleware via `X-Tenant-ID` header and Redis configuration caching.
- **Consequences**: Single database cluster can serve thousands of tenants securely with zero cross-tenant query leakage enforced at the repository layer.
