# Platform Operations Manual

---

## 1. Monitoring & Telemetry Access
- **Grafana Dashboard**: `http://52.66.214.67:3000` (Port 3000)
- **Prometheus Metrics**: `http://52.66.214.67:9090` (Port 9090)
- **Jaeger Distributed Tracing**: `http://52.66.214.67:16686` (Port 16686)
- **Kafka UI**: `http://52.66.214.67:8080` (Port 8080)
- **Keycloak Admin**: `http://52.66.214.67:8081` (Port 8081)

## 2. Access Credentials
- **AWS SSM Remote Command Execution**: Handled via Python Boto3 SSM runner (`scratch/run_ssm.py`).
