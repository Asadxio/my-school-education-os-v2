# My School Education OS — Public Customer Documentation & Guides

**System:** My School Education OS — AI-First Enterprise SaaS Platform  
**Target Audience:** Administrators, Teachers, Parents, Students, SuperAdmins, Developers  
**Date:** July 26, 2026  

---

## 1. School Administrator Guide

### Key Workflows
- **Global Search (`Ctrl+K`):** Instantly search for any student, teacher, class, invoice, or setting across the entire platform.
- **Academic Year Configuration:** Manage term dates, grading scales, and school holidays in `/app/settings`.
- **User Management & RBAC:** Invite new staff members and assign roles (`teacher`, `accountant`, `admin`).
- **Reports Export:** Generate and export official CSV/PDF academic, financial, and attendance reports.

---

## 2. Teacher Guide

### Key Workflows
- **Class Attendance Marking:** Open `/dashboard/attendance` or the Mobile App, select class section, toggle student attendance status, and click Save (takes < 45 seconds).
- **Gradebook & LMS Quizzes:** Distribute homework assignments, create auto-graded quizzes, and enter term marks.
- **Student Profile View:** Inspect individual student academic history, attendance rate, and guardian contact details.

---

## 3. Parent Portal Guide

### Key Workflows
- **Fee Payment & Receipts:** View outstanding invoices in Parent Portal, pay securely via credit card, and download instant PDF receipts.
- **Attendance & Transport Tracking:** Monitor daily child attendance status and track school bus route stops in real-time.
- **Report Cards:** Access end-of-term digital report cards and teacher feedback notes.

---

## 4. Student Portal Guide

### Key Workflows
- **Class Timetable:** View daily class schedules and room numbers.
- **Assignment Drawer:** Submit homework files and take online LMS quizzes.
- **Library Catalog:** Search available library books and check due dates.

---

## 5. Super Admin Guide (Multi-Tenant Management)

### Key Workflows
- **Tenant Provisioning:** Provision new school instances and subdomains (`schoolname.myschool.domain.com`).
- **Subscription Billing:** Monitor tenant subscription status, active student seat counts, and plan upgrades.
- **System Metrics & Logs:** Inspect global system health, API response latencies, and tenant audit logs.

---

## 6. API Documentation Index

- **Interactive Swagger UI:** Available at `/docs` or `/redoc`.
- **OpenAPI 3.0 Specification:** Accessible at `/openapi.json` (281.5 KB JSON spec covering 200+ endpoints).
- **Authentication:** All requests require `Authorization: Bearer <OIDC_JWT>` and `X-Tenant-Id: <tenant_slug>`.

---

## 7. Frequently Asked Questions (FAQ)

- **Q: How do I import bulk student records?**  
  *A: Download the standard CSV template from `/app/student`, populate the required fields, and click Bulk Import.*
- **Q: Is data isolated between different schools?**  
  *A: Yes. All database queries enforce strict multi-tenant boundary checks (`X-Tenant-Id`), ensuring complete tenant data isolation.*
- **Q: Does the platform work offline?**  
  *A: Yes. The PWA frontend includes offline caching and an automatic sync queue that processes when network connectivity resumes.*

---

## 8. Troubleshooting Guide

- **Issue: "Invalid Tenant Header" Error**  
  *Resolution:* Ensure your browser URL uses your school's custom subdomain (e.g. `apex.myschool.domain.com`) or check `X-Tenant-Id` header settings.
- **Issue: PDF Report Card fails to download**  
  *Resolution:* Verify browser pop-up permissions for the domain or try exporting via the fallback CSV option.
