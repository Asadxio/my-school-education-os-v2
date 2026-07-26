# Parent Mobile Application Layout

This document describes the interface pages, screen elements, and functional flows for the Parent Mobile App.

## 1. Dashboard Layout & Screen Mockup

The Parent Dashboard is designed for instant child oversight:

```
+-------------------------------------------------+
| [Logo] School OS               [Bell] [Profile] |
|                                                 |
| Child Switcher: (Amara) | (Kofi)                |
|                                                 |
| +---------------------------------------------+ |
| | Attendance Index: 96%          [Green Badge]| |
| | Pending Fees: $120.00          [Pay Now]    | |
| +---------------------------------------------+ |
|                                                 |
| Quick Links:                                    |
| [Bus Tracker] [PTM Scheduler] [Homework] [Leave]|
|                                                 |
| Notice Board:                                   |
| * Parent Teacher Meeting on Friday              |
| * Annual Sports Day schedule update             |
+-------------------------------------------------+
```

## 2. Core Functional Flows

### A. Live Bus Tracking
1.  Parent clicks `Bus Tracker`.
2.  App sends GET request to `/api/v1/transport/routes/{route_id}/live` tracking bus latitude/longitude.
3.  Renders map view showing live bus icon, route stops, and Estimated Time of Arrival (ETA).

### B. Online Fee Payments
1.  Parent clicks `Pay Now` next to pending invoice.
2.  Selects payment method (Card, Net Banking, UPI).
3.  App integrates with the existing payment service gateway.
4.  Updates invoice status in the database to paid and downloads a PDF receipt.

### C. Leave Request Submission
1.  Parent completes form (dates, child name, reason).
2.  Presses `Submit`.
3.  Saves record to admissions/student leave request table and alerts class teacher immediately.
