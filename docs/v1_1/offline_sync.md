# Offline Sync & Conflict Resolution Engine

This document defines the synchronization flow, background queue processing, and conflict resolution rules for mobile offline operations.

## 1. Synchronization Lifecycle Flow

When the app loses internet connectivity, transactions are saved locally:

```
[User Action] ──► [Save SQLite Database] ──► [Add Event to local_queue]
                                                    │
                                                    ▼ (Listen for connection state)
[Server DB] ◄── [Re-run Transactions] ◄── [Drain local_queue] (Network Online)
```

### SQLite Sync Queue Schema:
```sql
CREATE TABLE local_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action_type VARCHAR(32) NOT NULL,      -- 'CREATE_ATTENDANCE', 'SUBMIT_HOMEWORK'
    payload TEXT NOT NULL,                 -- JSON string
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sync_status VARCHAR(16) DEFAULT 'PENDING'
);
```

## 2. Conflict Resolution Protocols

To reconcile database conflicts when syncing local queue events:

*   **Last-Write-Wins (LWW)**: For simple record edits (e.g. updating student notes), the change with the latest timestamp overwrite previous data.
*   **Merge Policies**: For list additions (e.g. attendance records, payments), entries are merged based on student ID and date.
*   **Fail-Safe Flagging**: If a transaction fails due to validation errors (e.g. double booking fine), it is marked as `FAILED` in SQLite, and the user is alerted to resolve it manually.

## 3. Background Sync & Retry Policy

*   **Trigger**: Connection changes detected by `NetInfo` libraries.
*   **Retry Interval**: Exponential backoff (e.g. 5s, 15s, 30s) on API errors.
*   **Sync Status Indicator**: In-app indicator showing "Syncing...", "Offline", or "Sync Complete (10m ago)".
