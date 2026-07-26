# Release & Deployment Playbook

This playbook maps the lifecycle steps for deploying upgrades to **My School Education OS**.

## 1. Release Flow Pipeline

Every release candidate goes through five distinct phases:

```
[Release Tag] ──► [Deploy Staging] ──► [Execute Alembic] ──► [Smoke Tests] ──► [Promote Prod]
```

## 2. Upgrade Validation Steps

To perform a safe upgrade:

1.  **Backup Production DB**: Create a pg_dump archive before executing any changes.
2.  **Pull Images**: Download the release candidate docker container tags to all target nodes.
3.  **Run Alembic Migration**: Apply database changes:
    ```bash
    alembic upgrade head
    ```
4.  **Confirm API Health**: Validate health endpoints of updated modules:
    ```bash
    curl -f http://localhost/api/v1/academics/health
    ```
5.  **Audit Outbox Backlog**: Confirm outbox events continue processing without build-up.

## 3. Rollback Playbook
If a migration fails or smoke tests report a P0 issue:
1.  **Downgrade Schema**: Run `alembic downgrade -1` immediately.
2.  **Restore Images**: Reset gateway and routing targets back to the previously active release tag.
