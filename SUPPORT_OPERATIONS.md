# Customer Support Operations & Incident Management Policy

**System:** My School Education OS — AI-First Enterprise SaaS Platform  
**Target Audience:** Tier-1/2/3 Support Teams, SRE On-Call Engineers  
**Date:** July 26, 2026  

---

## 1. Support Ticket Priorities & Service Level Agreements (SLAs)

| Severity Level | Definition | Response Time SLA | Target Resolution Time | Escalation Path |
| :--- | :--- | :---: | :---: | :--- |
| **P1 — Critical** | Total system outage, data loss, or primary login failure affecting all users. | `< 15 Minutes` | `< 1 Hour` | Duty SRE $\rightarrow$ CTO $\rightarrow$ DevOps Lead |
| **P2 — High** | Major feature unavailable (e.g. fee payment failing or report export broken). | `< 1 Hour` | `< 4 Hours` | Senior Support Lead $\rightarrow$ Backend Lead |
| **P3 — Medium** | Non-critical feature glitch or minor UI alignment issue. | `< 4 Hours` | `< 24 Hours` | Tier-2 Customer Support |
| **P4 — Low** | General query, documentation clarification, or feature request. | `< 12 Hours` | `< 3 Business Days` | Tier-1 Customer Support |

---

## 2. Escalation & Incident Response Matrix

```
┌─────────────────────────┐
│ Tier-1 Helpdesk / Chat │ ── (Unresolved in 15m) ──► ┌─────────────────────────┐
│ (Customer Support)      │                            │ Tier-2 Engineering      │
└─────────────────────────┘                            │ (DevOps / QA Lead)      │
                                                       └─────────────────────────┘
                                                                    │
                                                            (P1 Outage / Escalation)
                                                                    ▼
                                                       ┌─────────────────────────┐
                                                       │ Tier-3 SRE / CTO        │
                                                       │ (On-Call SRE Engineer)  │
                                                       └─────────────────────────┘
```

---

## 3. Planned Maintenance & Release Policy

- **Maintenance Window:** Scheduled during off-peak weekend hours (`Sunday 01:00 - 03:00 UTC`).
- **Customer Notification:** 72-hour advance banner in tenant dashboards and email notice.
- **Zero-Downtime Releases:** Rolling Kubernetes updates (`kubectl rollout`) ensure zero service disruption.
