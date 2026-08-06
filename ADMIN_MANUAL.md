# System Administrator Operations Manual

---

## 1. Multi-Tenant School Provisioning

Access Super Admin Portal at `http://52.66.214.67:3000/admin/tenants`.

1. Click **Provision New Tenant**.
2. Enter School Name, Domain, Admin Email, and Tier (Starter / Pro / Enterprise).
3. The platform provisions PostgreSQL Row-Level Security (`tenant_id`) and sends email credentials.

---

## 2. Managing Billing & Subscriptions

Access Billing Dashboard at `http://52.66.214.67:3000/admin/billing`.
- Monitor Active Subscriptions, Usage Meters, and Monthly Recurring Revenue (MRR).
