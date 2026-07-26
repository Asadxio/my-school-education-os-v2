# CI/CD & Release Pipeline

This document defines the deployment pipeline and tagging strategy for the **My School Education OS** platform.

## 1. CI/CD Lifecycle Workflow

All code contributions are certified through a three-stage automated pipeline:

```
[Code Push] ──► [Stage 1: Lint & Format Check]
                       │
                       ▼
                [Stage 2: Run Pytest Suite] (169 unit/integration/architecture tests)
                       │
                       ▼
                [Stage 3: Build Docker Containers] (Multi-stage cache verification)
                       │
                       ▼
                [Deploy Staging] (Automated migration execution)
```

## 2. Release & Version Tags

We follow semantic versioning rules:

*   **Release Candidate (`v1.0.0-rc1`)**: Triggered upon Sprint completion. Deployed to the staging environment for E2E validation and regression verification.
*   **Production Release (`v1.0.0`)**: Promoted from RC after approval. Tags are locked and pushed to the container registry.
*   **Patches (`v1.0.1`)**: Triggered on critical security fixes. Directly cherry-picked to the release branch.

## 3. Rollback Automation

If a production deployment fails smoke tests:
1.  **Traffic Route**: Gateway routes are reverted to the previous docker image tag immediately.
2.  **Database Migration**: Alembic rollback script is executed:
    ```bash
    alembic downgrade -1
    ```
3.  **Validation**: Inbound queues are drained, and health checks are run to confirm restore state.
