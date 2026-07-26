# Deployment & Infrastructure Guide — Version 1.0
## My School Education OS

This guide details containerization, orchestration, environment parameters, and disaster recovery strategies.

---

## 1. Containerization (Docker)

All images run as non-root users and support read-only filesystem environments. Pinned base images are used to avoid drift.

### Production Dockerfile Pattern

```dockerfile
# Pinned Python image
FROM python:3.11-slim-bookworm@sha256:d8b2d1844b20755e7146522c0e86b03387b3227918a562ef142a78f8cb00dc51 AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

FROM python:3.11-slim-bookworm@sha256:d8b2d1844b20755e7146522c0e86b03387b3227918a562ef142a78f8cb00dc51 AS runner

WORKDIR /app

# Run as non-root user
RUN groupadd -g 10001 appgroup && \
    useradd -u 10001 -g appgroup -m -s /bin/bash appuser

COPY --from=builder /root/.local /home/appuser/.local
COPY --chown=appuser:appgroup . .

ENV PATH=/home/appuser/.local/bin:$PATH
USER appuser

EXPOSE 8000

# Strict healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 2. Orchestration (Kubernetes)

To achieve high availability, pods are spread across multiple nodes and zones using Pod Anti-Affinity and Topology Spread Constraints.

### K8s Deployment Manifest Snippet

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: education-os-core
  namespace: production
  labels:
    app: education-os
spec:
  replicas: 3
  selector:
    matchLabels:
      app: education-os
  template:
    metadata:
      labels:
        app: education-os
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        fsGroup: 10001
      containers:
      - name: core-app
        image: registry.educationos.com/core:v1.0.0
        imagePullPolicy: IfNotPresent
        securityContext:
          readOnlyRootFilesystem: true
          allowPrivilegeEscalation: false
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: app-config
        - secretRef:
            name: app-secrets
        resources:
          limits:
            cpu: "1"
            memory: 1Gi
          requests:
            cpu: 200m
            memory: 256Mi
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 15
          periodSeconds: 20
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
      affinity:
        # Pod Anti-Affinity: Prevent scheduling replicas on the same node
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - labelSelector:
              matchExpressions:
              - key: app
                operator: In
                values:
                - education-os
            topologyKey: "kubernetes.io/hostname"
      # Topology Spread Constraints: Even distribution across zones
      topologySpreadConstraints:
      - maxSkew: 1
        topologyKey: "topology.kubernetes.io/zone"
        whenUnsatisfiable: DoNotSchedule
        labelSelector:
          matchLabels:
            app: education-os
```

---

## 3. Environment Variables & Secrets Management

Configuration parameters are fetched from environment variables. Real secrets (e.g. database credentials, Keycloak client secrets) are mounted as secure K8s secrets from HashiCorp Vault.

*See `configuration.md` for a complete reference list.*

---

## 4. Backups, Restore, & Restore Verification

### Database Backup Pipeline
Hourly logical database backups are generated using `pg_dump` and exported securely to an AWS S3 bucket encrypted with AWS KMS keys.
* Backup retention: 30 days.

### Restore Verification Policy (Disaster Recovery)
A daily automated cron job executes the restore verification process to ensure zero recovery-point error:
1. Spin up an ephemeral PostgreSQL instance.
2. Download the latest hourly backup dump from S3.
3. Apply the schema dump to the database.
4. Execute validation checks (row counts verification, basic select queries, migration history head check).
5. Expose results to Prometheus metrics `backup_restore_verification_success`.
6. Terminate the instance.
