# Deployment Rehearsal Report

This report documents the results of the complete production deployment rehearsal simulating a clean environment launch.

## 1. Rehearsal Environment Setup
*   **Infrastructure Tooling**: Docker Compose (mimicking Kubernetes pod routing).
*   **Network Layer**: Nginx API Gateway directing ingress traffic.
*   **Identity Service**: Keycloak OIDC container initialization.
*   **Message Broker**: Kafka multi-broker listener setup.

## 2. Rehearsal Execution Log

| Execution Step | Command | Status | Notes |
|---|---|---|---|
| **1. Boot Infrastructure** | `docker compose up -d postgres redis keycloak kafka` | **PASS** | Stable in 12s. |
| **2. Keycloak Bootstrap** | `python e2e_auth.py` | **PASS** | Realm and client registered. |
| **3. Run Migrations** | `alembic upgrade head` | **PASS** | 189 tables generated. |
| **4. Start Services** | `docker compose up -d academics admissions crm library ...` | **PASS** | Services active. |
| **5. Route Validation** | `python rc1_check_container.py` | **PASS** | Gateway routing active. |

## 3. Key Rehearsal Findings
*   **Resolver Caching**: Nginx resolves upstream container IPs on startup. If a target container restarts and changes IP, Nginx returns 502/503. A restart of Nginx fixes this.
*   **Database Seeding**: Alembic migrations run successfully against Postgres. Seed scripts initialize system tenants correctly.
*   **Rollback Test**: Verified downgrade step. Alembic successfully rolled back the last migration schema without affecting baseline records.
