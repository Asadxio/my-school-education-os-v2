# Incident Response & Escalation Framework

---

## Severity 1: Microservice Ingress Outage
- **Detection**: Prometheus / Grafana alert triggers on HTTP 502/503 from Nginx API gateway.
- **Triage**:
  1. Inspect container status: `docker ps`
  2. Inspect Nginx ingress error log: `docker logs my-school-education-os_api_gateway_1`
  3. Flush DNS resolver cache by restarting Nginx: `docker restart my-school-education-os_api_gateway_1`
