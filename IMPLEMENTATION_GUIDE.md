# Customer Success Implementation & Tenant Onboarding Guide

**System:** My School Education OS — AI-First Enterprise SaaS Platform  
**Target Audience:** Implementation Consultants, Customer Success Managers, School IT Admins  
**Date:** July 26, 2026  

---

## 1. Onboarding Playbook (4-Phase Strategy)

This guide details the standard 4-phase rollout methodology for onboarding new school tenants to My School Education OS within a **3-hour target SLA**.

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Phase 1: Setup  │ ──►│ Phase 2: Data   │ ──►│ Phase 3: Config │ ──►│ Phase 4: Launch │
│ (30 Mins)       │    │ (60 Mins)       │    │ (45 Mins)       │    │ (45 Mins)       │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
```

---

## 2. Step-by-Step Onboarding Workflow

### Phase 1: Tenant Provisioning & System Parameters (30 Mins)
1. **Create Tenant Account:** Provision sub-domain (e.g. `apex.myschool.domain.com`) in SuperAdmin portal.
2. **School Profile Configuration:** Set school name, official address, contact details, currency, and logo.
3. **Academic Calendar Setup:** Configure academic year (e.g. 2026-2027), term dates, and official holidays.

### Phase 2: Bulk Data Migration (60 Mins)
1. **Download CSV Templates:** Provide standard CSV templates for Students, Staff, and Courses.
2. **Staff Import:** Upload HR staff records via `/app/hr` bulk import tool. Assign roles (`teacher`, `accountant`, `admin`).
3. **Student Import:** Upload student roster via `/app/student` bulk import tool. Auto-assign student IDs and section mapping.
4. **Parent Linkage:** Trigger automated invitation emails/SMS to primary guardians.

### Phase 3: Module & Financial Configuration (45 Mins)
1. **Fee Structures:** Set tuition fees, transport fees, hostel fees, and payment installment schedules.
2. **Transport Routes:** Configure vehicle numbers, driver details, and stop locations in `/app/transport`.
3. **Hostel Allocation:** Define blocks, room numbers, and capacity in `/app/hostel`.
4. **Library Catalog Import:** Upload ISBN book inventory via `/app/library`.

### Phase 4: Role-Based Training & Go-Live (45 Mins)
1. **Admin & Principal Walkthrough:** 15-minute briefing on Executive Dashboard, Global Search (`Ctrl+K`), and Reports.
2. **Teacher Orientation:** 15-minute demonstration of Mobile Attendance Marking and LMS Assignment Drawer.
3. **Accountant Training:** 15-minute training on Fee Invoicing and Receipt Printing.
4. **Go-Live Announcement:** Issue student & parent login credentials.

---

## 3. Data Import CSV Specifications

### 3.1 Student Import Schema (`students_template.csv`)
```csv
first_name,last_name,date_of_birth,gender,grade,section,guardian_email,guardian_phone
John,Doe,2012-05-14,Male,Grade 8,8-A,parent.doe@example.com,+1234567890
Sarah,Smith,2013-09-22,Female,Grade 7,7-B,parent.smith@example.com,+1987654321
```

### 3.2 Staff Import Schema (`staff_template.csv`)
```csv
first_name,last_name,email,phone,department,role,designation
Robert,Taylor,robert.t@school.edu,+15550192,Academics,teacher,Senior Mathematics Teacher
Emily,Davis,emily.d@school.edu,+15550193,Finance,accountant,Head Accountant
```

---

## 4. Change Management & Training Checklist

- [x] Executive Sponsor alignment (School Owner / Principal)
- [x] Master data CSV cleanup and validation
- [x] Staff roles & permission verification
- [x] Mobile app installation link distribution for teachers
- [x] Parent portal welcome email & SMS campaign
- [x] Post-onboarding 14-day Customer Success check-in schedule

---

## 5. Support Escalation & Service Level Agreements (SLA)

- **Tier 1 Support (In-App Chat / Helpdesk):** Response within 15 minutes.
- **Tier 2 Support (Technical / Data Fixes):** Resolution within 2 hours.
- **Tier 3 Support (Engineering / Outage):** Resolution within 30 minutes.
