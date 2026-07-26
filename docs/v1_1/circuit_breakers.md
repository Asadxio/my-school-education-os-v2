# Circuit Breaker & Fallback Architecture

This document describes the circuit breaker pattern, state transitions, and retry policies for external integration calls.

## 1. Circuit Breaker State Machine

Each provider adapter call runs inside a circuit wrapper protecting the core platform from cascading delays:

```
          [Closed State] (All requests pass)
                 │
                 ▼ (Failure count > threshold)
          [Open State] (Requests blocked; fail fast)
                 │
                 ▼ (After cooldown timeout)
        [Half-Open State] (Test with single request)
           ┌─────┴─────┐
           ▼ (Success) ▼ (Failure)
    [Closed State]   [Open State]
```

## 2. Threshold Configurations
*   **Failure Threshold**: 5 consecutive errors.
*   **Cooldown Duration**: 30 seconds before half-open state transition.
*   **Timeout SLA**: Maximum wait of `5000ms` on external calls.
*   **Fallback execution**: When circuit is open, requests immediately return degraded state (e.g. empty lists or local database cached queries).
