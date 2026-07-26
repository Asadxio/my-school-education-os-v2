# Incident Response Manual

This playbook defines actions to take during system incidents and downtime events.

## 1. Severity Classifications

*   **Severity 1 (P0 - Critical)**: Core platform is down (e.g. login fails, gateway returns 502/504 for all services). Response SLA: `15 minutes`.
*   **Severity 2 (P1 - High)**: A specific module is failing (e.g. billing fails, library returned 502, but admissions and academics work). Response SLA: `1 hour`.
*   **Severity 3 (P2 - Medium)**: Performance degradation (e.g. high latency, Redis cache miss rate spikes). Response SLA: `4 hours`.

## 2. P0 Incident Troubleshooting Paths

### Target: Gateway returns 502 Bad Gateway
1.  **Check API Gateway Container Status**:
    ```bash
    docker ps | grep api_gateway
    ```
2.  **Verify Upstream Connectivity**:
    Check if the target microservices are running:
    ```bash
    docker exec silly-volta-api_gateway-1 curl -I http://academics:8001/api/v1/academics/health
    ```
3.  **Restart Gateway Proxy**:
    If upstreams are running but Nginx fails, restart the proxy to refresh container IP mappings:
    ```bash
    docker compose restart api_gateway
    ```

### Target: Database Connection Failures
1.  **Verify Disk Space**:
    Check if postgres partition is full:
    ```bash
    df -h
    ```
2.  **Verify DB Status**:
    Check if database container is dead:
    ```bash
    docker logs silly-volta-postgres-1
    ```
3.  **Clear Connection Pool**:
    If DB is locked by idle connections, restart postgres container to drop all active handles.
