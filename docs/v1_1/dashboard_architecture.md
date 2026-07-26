# Dashboard Architecture & Role Mapping
## Version: 1.1

This document defines the high-level role-based dashboard mappings, key performance indicators (KPIs), and component structures for the **My School Education OS** platform.

## 1. Unified Dashboard Aggregation Flow

All dashboard requests are routed through a unified API Gateway aggregating backend module metrics into a cacheable state:

```
           [Client UI (Web/Mobile)]
                       │
                       ▼
                 [API Gateway]
                       │
         ┌─────────────┼─────────────┐
         ▼             ▼             ▼
  [Academics Service] [CRM Service] [Finance Service]
         │             │             │
         └─────────────┼─────────────┘
                       ▼
            [Materialized Metrics] ──► [Redis Cache (SLA <50ms)]
```

## 2. Role-Based Dashboard Configurations

We map the dashboard widgets, quick actions, and trends to 12 distinct roles:

| Role Name | Key KPIs | Charts & Trends | Pending Actions / Approvals |
|---|---|---|---|
| **Super Admin** | Total Tenants, Active Subscriptions, MRR/ARR | Tenant Registration Growth | Tenant Provisioning approvals, Billing alerts |
| **School Owner**| Total Active Students, Monthly Revenue, Staff Count | Cash Flow, Attendance rate | Budget approvals, License renewals |
| **Principal** | Student Attendance %, Daily fee collections | Term-wise Performance, Complaints | Teacher leave requests, Admission validations |
| **Teacher** | Period Attendance, Homework Submitted, Classes Today | Homework completion rate | Grade submissions, Leave requests |
| **Parent** | Child Attendance %, Due Fees, Grade average | Academic progress trend | Fee payment link, PTM scheduler |
| **Student** | Attended Classes, Pending assignments, GPA | Subject progress indicators | Submit assignments, Quizzes |
| **Accountant** | Collections Today, Overdue Invoices, Defaulters count | Revenue collected vs target | Approve payments, Issue receipts |
| **HR** | Active Employees, Attendance, Open Leave Requests | Payroll trends | Employee leave approvals, Payroll generation |
| **Librarian** | Books loaned today, Overdue books, Reserved catalog | Book circulation statistics | Borrow requests, Fine collections |
| **Transport Mgr**| Active buses, Fuel cost YTD, Route completion % | Fuel & maintenance trends | Driver duty assignments, Route change approvals|
| **CRM Agent** | Daily Leads, Conversion rate, Open opportunities | Lead progression funnel | Lead follow-up calls, Quotation approvals |
| **Support Agent**| Open tickets, SLA Breach rate, Resolution time | Ticket volumes by category | Resolve tickets, Assign escalations |
