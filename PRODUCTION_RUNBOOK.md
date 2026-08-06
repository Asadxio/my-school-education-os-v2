# Production Deployment Runbook

**Environment**: AWS EC2 Instance `i-05e5746ebc4c81a2b` (`52.66.214.67`)  

---

## Standard Operating Procedures

### 1. Service Inspection
```bash
docker ps --format "table {{.Names}}\t{{.Status}}"
```

### 2. Microservice Deployment & Update
```bash
git pull origin main
docker-compose build <service_name>
docker rm -f my-school-education-os_<service_name>_1 || true
docker-compose up -d --no-deps <service_name>
```

### 3. Service Verification & Health Check
```bash
curl -i http://localhost:8082/api/v1/<service_name>/health
```
