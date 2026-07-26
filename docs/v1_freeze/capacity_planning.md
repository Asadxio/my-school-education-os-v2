# Capacity Planning & Infrastructure Sizing Guide

This guide provides resource estimation targets to scale **My School Education OS** based on tenant school count.

## 1. Sizing Profiles Matrix

| Sizing Profile | Total Students | CPU Target | RAM Target | Postgres Storage | Redis Allocation | Worker Replicas |
|---|---|---|---|---|---|---|
| **100 Schools** | ~50,000 | 4 Cores | 8 GB | 50 GB | 1 GB | 2 replicas |
| **500 Schools** | ~250,000 | 8 Cores | 16 GB | 200 GB | 2 GB | 4 replicas |
| **1,000 Schools**| ~500,000 | 16 Cores | 32 GB | 500 GB | 4 GB | 8 replicas |
| **5,000 Schools**| ~2,500,000 | 32 Cores | 64 GB | 2 TB | 8 GB | 16 replicas|
| **10,000 Schools**| ~5,000,000| 64 Cores | 128 GB | 4 TB | 16 GB | 32 replicas|

## 2. Infrastructure Sizing Assumptions
*   **Active Users**: Estimated at 15% of total student counts concurrent during peak school hours (e.g. morning check-ins).
*   **PostgreSQL Disk Growth**: Calculated at ~10MB per school per year (excluding uploaded media/documents).
*   **Media Storage (S3/MinIO)**: Estimated at ~2GB per school per year (admissions docs, white label assets, homework scans).
*   **Redis Usage**: Primarily holds short-lived rate-limiting buckets and active UI white-label configurations.
