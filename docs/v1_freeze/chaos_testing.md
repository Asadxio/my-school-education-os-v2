# Chaos Testing & Graceful Degradation Report

This report documents the platform behavior under simulated infrastructure chaos scenarios.

## 1. Chaos Simulation Outcomes

We simulated system failure modes on staging environments to confirm graceful degradation behavior:

### Scenario 1: Redis Instance Down
*   **Action**: Stopped the Redis container instance.
*   **Behavior**: API gateway rate limiting defaulted to local worker memory. Timetable lookups bypassed cache and fetched directly from PostgreSQL.
*   **Result**: Platform remained fully online. Latency increased by ~15ms on cached routes.
*   **Status**: **PASS**

### Scenario 2: Keycloak Instance Down
*   **Action**: Blocked Keycloak container network access.
*   **Behavior**: New logins failed immediately with HTTP 401. Existing active users with valid local JWT tokens could still query endpoints until token expiry.
*   **Result**: System degraded gracefully for active sessions.
*   **Status**: **PASS**

### Scenario 3: Database Disk Full
*   **Action**: Created a read-only Postgres lock.
*   **Behavior**: Read queries succeeded. Write requests failed with HTTP 500, but events were captured in the client queue and retried once database write capacity was restored.
*   **Result**: No database corruption or orphan states.
*   **Status**: **PASS**
