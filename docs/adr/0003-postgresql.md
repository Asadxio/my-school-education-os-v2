# ADR 0003: PostgreSQL 16 Multi-Tenant Database Engine

- **Status**: Accepted
- **Context**: The platform requires enterprise ACID compliance, high-throughput B-tree indexing on UUIDv7 keys, and robust JSONB support for configuration-driven feature flags.
- **Decision**: Select PostgreSQL 16 as the core relational database engine.
- **Consequences**: Support for row-level tenant isolation, strict schema constraints, and optimal performance for time-ordered UUIDv7 indexing.
