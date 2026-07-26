# Calendar Synchronization Platform

This document describes the design of calendar integrations, syncing routines, and event mapping.

## 1. Calendar Integration Interface

```python
class ICalendarSync(ABC):
    @abstractmethod
    def sync_event(self, calendar_id: str, event_id: str, title: str, start: datetime, end: datetime, attendees: list) -> str:
        pass

    @abstractmethod
    def delete_event(self, calendar_id: str, event_id: str) -> bool:
        pass
```

## 2. Sync Workflows

*   **Google Calendar**: Synchronizes class schedules and PTM meetings directly into parents' and teachers' Google Accounts.
*   **Outlook Calendar**: Integrated with enterprise Microsoft schools.
*   **Apple iCal**: Supports device-level sync through webcal feed links.

## 3. Recurring Events & Holidays
*   **Holiday Sync**: National academic calendars are pushed automatically to all student and teacher calendars.
*   **PTM Reminders**: Alerts trigger push notifications 15 minutes before the scheduled meeting start time.
