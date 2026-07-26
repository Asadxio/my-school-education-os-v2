# Commercial Readiness & Subscription Billing Operations

**System:** My School Education OS — AI-First Enterprise SaaS Platform  
**Scope:** Commercial SaaS Tiering, Stripe/Billing Integration, Self-Serve Onboarding  
**Date:** July 26, 2026  

---

## 1. Executive Summary

This document establishes the commercial billing architecture, subscription tiering, automated self-serve trial flows, and invoicing mechanisms for the public commercial launch of **My School Education OS**.

---

## 2. Subscription Pricing Tiers

| Plan Tier | Target Institution Size | Monthly Price (Per Student / Month) | Annual Price (Discounted 20%) | Included Features & Limits |
| :--- | :--- | :---: | :---: | :--- |
| **Starter** | Small Schools (< 300 Students) | `$1.50 / student` | `$14.40 / student / yr` | Core SIS, Attendance, Parent Portal, Reports, Standard Support (5GB Storage) |
| **Professional** | Mid-size Schools (300 - 1,500) | `$2.50 / student` | `$24.00 / student / yr` | Full 18-Module Suite (Finance, LMS, Library, Transport, Hostel) + Mobile App (50GB Storage) |
| **Enterprise** | Multi-Branch / Networks (1,500+) | Custom / `$3.50+` | Custom SLA | Multi-Tenant SuperAdmin, Dedicated S3 Storage, Custom SSO/SAML, 24/7 Phone Support |

---

## 3. Automated Trial & Onboarding Flow

1. **14-Day Free Trial (No Credit Card Required):**
   - Self-serve registration at `https://myschool.domain.com/signup`.
   - Automated tenant provisioning (e.g. `schoolname.myschool.domain.com`) in `< 60 seconds`.
   - Pre-populated demo data sandbox toggle available for evaluation.

2. **Self-Serve Upgrade & Stripe Integration:**
   - In-app Stripe Customer Portal integration for credit card, SEPA, and ACH payments.
   - Automatic billing seat adjustments as student enrollment count scales.

3. **Invoicing & Tax Compliance:**
   - Automated monthly/annual PDF invoices generated via Stripe Invoicing.
   - Regional tax compliance (VAT, GST, Sales Tax) calculated automatically based on tenant country code.

---

## 4. Operational Email Templates

System transactional email templates configured via AWS SES / SendGrid:

- `WELCOME_TRIAL_STARTED`: Trial activation & onboarding walkthrough link.
- `INVOICE_PAYMENT_SUCCESSFUL`: Payment receipt & tax invoice attached as PDF.
- `TRIAL_EXPIRING_WARNING`: Notification 3 days prior to trial expiration.
- `PASSWORD_RESET_REQUEST`: Secure token-based password reset link (15-min expiry).

---

## 5. Commercial Readiness Verdict

**COMMERCIAL VERDICT:** **`COMMERCIALLY READY FOR PUBLIC SAAS LAUNCH`**
