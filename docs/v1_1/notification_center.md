# Unified Notification Center Architecture

This document describes the design of the in-app notification center, user subscription rules, and priority categories.

## 1. Notification Data Contract

All system notifications are captured in a transactional audit table:

```sql
CREATE TABLE notification_inbox (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    category VARCHAR(32) NOT NULL,    -- 'ACADEMIC', 'FINANCE', 'ATTENDANCE', 'TRANSPORT', 'EMERGENCY'
    priority VARCHAR(16) NOT NULL,    -- 'LOW', 'MEDIUM', 'HIGH'
    title VARCHAR(128) NOT NULL,
    content TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    deep_link VARCHAR(256),
    created_at TIMESTAMPTZ NOT NULL
);
```

## 2. In-App Inbox Features

*   **Read / Unread states**: Managed dynamically. Users can mark all as read.
*   **Deep Linking integration**: If `deep_link` is present, clicking the notification navigates directly to the target mobile screen (e.g. `schoolos://finance/receipt/pay_123`).
*   **Search & Filter**: Filter notifications by category or read/unread state.

## 3. User Preferences Notification Routing

Users configure delivery options in their profile settings:

| Category | Push Notification | Email Channel | SMS Channel |
|---|---|---|---|
| **Emergency Alerts** | Enabled (Required) | Enabled (Required) | Enabled (Required) |
| **Finance / Invoices**| Enabled | Enabled | Disabled |
| **Academic Progress** | Enabled | Disabled | Disabled |
| **Transport Update** | Enabled | Disabled | Disabled |
