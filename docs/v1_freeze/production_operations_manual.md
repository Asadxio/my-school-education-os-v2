# Production Operations Manual
## Document Version: 1.0.0

This manual guides operations engineers in maintaining and configuring **My School Education OS** in production.

## 1. System Topology & Port Allocations

| Container Name | Service Target | Default Internal Port | Exposed Port |
|---|---|---|---|
| **api_gateway** | Nginx Proxy | `80` | `80` |
| **keycloak** | IAM Server | `8080` | `8080` |
| **postgres** | Database Engine | `5432` | `5432` |
| **redis** | Caching & Rate Limiting | `6379` | `6379` |
| **academics** | Academics Module | `8001` | None |
| **admissions** | Admissions Module | `8005` | None |
| **crm** | Business CRM Context | `8009` | None |

## 2. Setting Environment Overrides

All services read configurations from `/app/.env` (or Kubernetes ConfigMaps):

*   `DATABASE_URL`: Connection string (`postgresql://core:corepassword@postgres:5432/core_db`).
*   `REDIS_URL`: Cache storage endpoint (`redis://redis:6379/0`).
*   `KAFKA_BROKERS`: Event broker host (`kafka:9092`).
*   `KEYCLOAK_URL`: Auth endpoint (`http://keycloak:8080`).

## 3. Routine Operations

### Restarting Services
To restart a single microservice container without affecting other contexts:
```bash
docker compose restart academics
```

### Checking Active Connections
To verify PostgreSQL active client connection count:
```sql
SELECT count(*), state FROM pg_stat_activity GROUP BY state;
```
