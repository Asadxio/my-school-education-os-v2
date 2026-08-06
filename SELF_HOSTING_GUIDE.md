# Self-Hosting Architecture Guide

---

## 1. Production Topology

```
Public Traffic (Port 80/443)
       │
       ▼
   [ Nginx Ingress API Gateway (Port 8082) ]
       │
       ├──► /api/v1/academics  ──► [ Academics Service:8000 ]
       ├──► /api/v1/admissions ──► [ Admissions Service:8000 ]
       ├──► /api/v1/attendance ──► [ Attendance Service:8000 ]
       ├──► /api/v1/crm        ──► [ CRM Service:8000 ]
       ├──► /api/v1/finance    ──► [ Finance Service:8000 ]
       ├──► /api/v1/hr         ──► [ HR Service:8000 ]
       └──► /api/v1/library    ──► [ Library Service:8000 ]
```

---

## 2. Environment Variables Configuration

- `JWT_SECRET`: Minimum 32-character string for HS256 JWT validation.
- `DATABASE_URL`: PostgreSQL connection string (`postgresql://user:pass@postgres:5432/school_db`).
- `REDIS_URL`: Redis caching string (`redis://redis:6379/0`).
- `KAFKA_BOOTSTRAP_SERVERS`: Event stream (`kafka:9092`).
