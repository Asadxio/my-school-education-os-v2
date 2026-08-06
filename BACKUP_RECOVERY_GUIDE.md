# Backup & Disaster Recovery Guide

---

## 1. Automated PostgreSQL Backups
```bash
# Export full database dump
docker exec -t my-school-education-os_postgres_1 pg_dump -U school_admin school_db > backup_$(date +%Y%m%d_%H%M%S).sql
```

## 2. Restoration Procedure
```bash
# Restore PostgreSQL from SQL dump
cat backup.sql | docker exec -i my-school-education-os_postgres_1 psql -U school_admin -d school_db
```
