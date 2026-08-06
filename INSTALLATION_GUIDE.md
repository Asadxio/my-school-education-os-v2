# Installation & Deployment Guide

**System**: My School Education OS  
**Version**: v1.0.0 Release Candidate  

---

## 1. Prerequisites

- **OS**: Ubuntu 22.04 / Linux or Windows 10/11 with WSL2
- **Docker Engine**: v24.0+ & Docker Compose v1/v2
- **Python**: 3.11+
- **Node.js**: v18.0+ & `pnpm` / `npm`
- **RAM / Storage**: 16 GB RAM minimum, 50 GB NVMe Storage

---

## 2. Fast-Track Single Command Deployment

```bash
# 1. Clone Repository
git clone https://github.com/Asadxio/my-school-education-os.git
cd my-school-education-os

# 2. Copy Production Environment Template
cp .env.example .env

# 3. Start Core Services & Ingress Gateway
docker-compose up -d --build
```

---

## 3. Post-Installation Verification

```bash
# Check all container statuses
docker ps

# Verify API Gateway Health
curl http://localhost:8082/api/v1/academics/health
curl http://localhost:8082/api/v1/finance/health

# Verify Frontend Portal
curl -I http://localhost:3000
```
