# Principal Mobile Application Layout

This document describes the interface pages, screen elements, and functional flows for the Principal Mobile App.

## 1. Dashboard Layout & Screen Mockup

The Principal Dashboard provides executive oversight and quick approvals:

```
+-------------------------------------------------+
| [Icon] Principal OS            [Broadcast] [Bell] |
|                                                 |
| Administrative Oversight                         |
| Today's Date: July 27, 2026                     |
|                                                 |
| +---------------------------------------------+ |
| | Attendance Index: 94.8%         [Active]    | |
| | Fee Collected YTD: $1.2M        [Target Met]| |
| | Pending Approvals: 6 requests  [Review Now]| |
| +---------------------------------------------+ |
|                                                 |
| Action Hub:                                     |
| [Academic Scores] [Complaints Log] [Staff List] |
|                                                 |
| Recent Incidents / Alerts:                      |
| * Water pipe leak in block A (Resolved)         |
+-------------------------------------------------+
```

## 2. Core Functional Flows

### A. Principal Approvals Grid
1.  Principal clicks `Review Now` next to approvals alert.
2.  App displays list of pending items: staff leave requests, purchase invoices, student admissions.
3.  Principal reviews details and clicks `Approve` or `Reject`.
4.  App executes state transition in database and notifies the initiator.

### B. Emergency Broadcast Message
1.  Principal clicks `Broadcast` (megaphone icon) in header.
2.  Selects target audience (All Staff, All Parents, Entire School).
3.  Writes message content and clicks `Send Broadcast`.
4.  Invokes notification service to send instant push notification and SMS to target audience.
