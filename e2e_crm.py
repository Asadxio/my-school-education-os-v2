#!/usr/bin/env python3
"""
E2E verification for the CRM domain.
Run inside the crm container:
  docker exec silly-volta-crm-1 python /app/e2e_crm.py
"""
import sys
import random
import uuid
import os
import httpx
from sqlalchemy import create_engine, text as sa_text

KEYCLOAK = "http://keycloak:8080"
GATEWAY  = "http://api_gateway:80"
CRM      = f"{GATEWAY}/api/v1/crm"
REALM    = "my-school-os"
CLIENT   = "web-app"

client = httpx.Client(timeout=30.0)
PASS = "[PASS]"
FAIL = "[FAIL]"
results = []


def check(name, status, body, expected_status, contains=None):
    ok = status == expected_status
    if ok and contains:
        for k, v in contains.items():
            if str(body.get(k)) != str(v):
                ok = False
    icon = PASS if ok else FAIL
    results.append(ok)
    print(f"{icon} {name} | HTTP {status} | {str(body)[:160]}")
    return body


# ── Keycloak Bootstrap ────────────────────────────────────────────────────────
print("\n=== CRM Domain E2E ===\n")
print("--- Keycloak Bootstrap ---")

resp = client.post(f"{KEYCLOAK}/realms/master/protocol/openid-connect/token", data={
    "client_id": "admin-cli", "username": "admin",
    "password": "admin", "grant_type": "password",
})
if resp.status_code != 200:
    print(f"FATAL: {resp.status_code} {resp.text}"); sys.exit(1)

adm_token = resp.json()["access_token"]
adm_hdrs = {"Authorization": f"Bearer {adm_token}", "Content-Type": "application/json"}

client.post(f"{KEYCLOAK}/admin/realms", json={"realm": REALM, "enabled": True}, headers=adm_hdrs)
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/clients", json={
    "clientId": CLIENT,
    "enabled": True,
    "publicClient": True,
    "directAccessGrantsEnabled": True
}, headers=adm_hdrs)
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/roles", json={"name": "crm_agent"}, headers=adm_hdrs)
print("  role 'crm_agent' ensured")

suffix = str(random.randint(1000, 9999))

crm_user = f"crm_agent_{suffix}"
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users", json={
    "username": crm_user, "enabled": True,
    "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
}, headers=adm_hdrs)
resp = client.get(f"{KEYCLOAK}/admin/realms/{REALM}/users?username={crm_user}", headers=adm_hdrs)
crm_uid = resp.json()[0]["id"]
resp = client.get(f"{KEYCLOAK}/admin/realms/{REALM}/roles/crm_agent", headers=adm_hdrs)
crm_role = resp.json()
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users/{crm_uid}/role-mappings/realm",
            json=[{"id": crm_role["id"], "name": crm_role["name"]}], headers=adm_hdrs)
print(f"  user '{crm_user}' with 'crm_agent' role created")

plain_user = f"plain_{suffix}"
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users", json={
    "username": plain_user, "enabled": True,
    "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
}, headers=adm_hdrs)
print(f"  user '{plain_user}' (no roles) created")

resp = client.post(f"{KEYCLOAK}/realms/{REALM}/protocol/openid-connect/token", data={
    "client_id": CLIENT, "username": crm_user,
    "password": "testpass", "grant_type": "password",
})
if resp.status_code != 200:
    print(f"FATAL token: {resp.text}"); sys.exit(1)
crm_token = resp.json()["access_token"]
print(f"  crm_agent JWT obtained (len={len(crm_token)})")

resp = client.post(f"{KEYCLOAK}/realms/{REALM}/protocol/openid-connect/token", data={
    "client_id": CLIENT, "username": plain_user,
    "password": "testpass", "grant_type": "password",
})
plain_token = resp.json()["access_token"]

HDR_A   = {"Authorization": f"Bearer {crm_token}",  "X-Tenant-Id": "tenant_a"}
HDR_B   = {"Authorization": f"Bearer {crm_token}",  "X-Tenant-Id": "tenant_b"}
HDR_PLN = {"Authorization": f"Bearer {plain_token}", "X-Tenant-Id": "tenant_a"}
HDR_BAD = {"Authorization": "Bearer invalid.jwt.token"}

# ── Health / Ready ─────────────────────────────────────────────────────────────
print("\n--- Health ---")
r = client.get(f"{CRM}/health")
check("GET /health", r.status_code, r.json(), 200, {"status": "ok"})
r = client.get(f"{CRM}/ready")
check("GET /ready", r.status_code, r.json(), 200, {"status": "ready"})

# ── Auth ───────────────────────────────────────────────────────────────────────
print("\n--- Auth ---")
r = client.get(f"{CRM}/leads")
check("No token -> 401", r.status_code, r.json(), 401)
r = client.get(f"{CRM}/leads", headers=HDR_BAD)
check("Bad JWT -> 401", r.status_code, r.json(), 401)
r = client.get(f"{CRM}/leads", headers=HDR_PLN)
check("No crm_agent role -> 403", r.status_code, r.json(), 403)

# ── Lead CRUD ──────────────────────────────────────────────────────────────────
print("\n--- Lead CRUD (Tenant A) ---")
email = f"lead.{suffix}@example.com"

r = client.post(f"{CRM}/leads", json={
    "first_name": "Jane", "last_name": "Doe",
    "email": email, "source": "website"
}, headers=HDR_A)
lead = check("POST /leads (create)", r.status_code, r.json(), 201)
lead_id = lead.get("id", "MISSING")

r = client.get(f"{CRM}/leads", headers=HDR_A)
check("GET /leads (list)", r.status_code, r.json(), 200)

r = client.get(f"{CRM}/leads/{lead_id}", headers=HDR_A)
check("GET /leads/{id}", r.status_code, r.json(), 200, {"id": lead_id})

r = client.put(f"{CRM}/leads/{lead_id}", json={
    "first_name": "Jane", "last_name": "Smith",
    "email": email, "source": "referral", "status": "contacted"
}, headers=HDR_A)
check("PUT /leads/{id} (update)", r.status_code, r.json(), 200,
      {"last_name": "Smith", "source": "referral"})

# ── Status Update ──────────────────────────────────────────────────────────────
print("\n--- Lead Status Update ---")
r = client.patch(f"{CRM}/leads/{lead_id}/status",
                 json={"status": "qualified"}, headers=HDR_A)
check("PATCH /leads/{id}/status -> qualified", r.status_code, r.json(), 200,
      {"status": "qualified"})

# ── Enquiry ────────────────────────────────────────────────────────────────────
print("\n--- Enquiry ---")
r = client.post(f"{CRM}/leads/{lead_id}/enquiries", json={
    "message": "Interested in the product", "channel": "email"
}, headers=HDR_A)
enq = check("POST /enquiries (create)", r.status_code, r.json(), 201)

r = client.get(f"{CRM}/leads/{lead_id}/enquiries", headers=HDR_A)
check("GET /enquiries (list)", r.status_code, r.json(), 200)

# ── Follow-up ──────────────────────────────────────────────────────────────────
print("\n--- Follow-up ---")
r = client.post(f"{CRM}/leads/{lead_id}/followups", json={
    "notes": "Call back on Monday", "scheduled_at": "2026-08-01T10:00:00Z"
}, headers=HDR_A)
fu = check("POST /followups (schedule)", r.status_code, r.json(), 201)

r = client.get(f"{CRM}/leads/{lead_id}/followups", headers=HDR_A)
check("GET /followups (list)", r.status_code, r.json(), 200)

# ── Delete ──────────────────────────────────────────────────────────────────────
print("\n--- Delete ---")
r = client.delete(f"{CRM}/leads/{lead_id}", headers=HDR_A)
check("DELETE /leads/{id}", r.status_code, r.json(), 200, {"status": "deleted"})

r = client.get(f"{CRM}/leads/{lead_id}", headers=HDR_A)
check("GET deleted -> 404", r.status_code, r.json(), 404)

# ── Tenant Isolation ───────────────────────────────────────────────────────────
print("\n--- Tenant Isolation ---")
email2 = f"tenant_a.{suffix}@example.com"
r = client.post(f"{CRM}/leads", json={
    "first_name": "TenantA", "last_name": "Only",
    "email": email2, "source": "direct"
}, headers=HDR_A)
ta_lead = check("Create lead as Tenant A", r.status_code, r.json(), 201)
ta_lead_id = ta_lead.get("id", "MISSING")

r = client.get(f"{CRM}/leads/{ta_lead_id}", headers=HDR_B)
check("Tenant B cannot see Tenant A lead -> 404", r.status_code, r.json(), 404)

# ── Audit & Outbox ─────────────────────────────────────────────────────────────
print("\n--- Audit & Outbox ---")
db_url = os.environ.get("DATABASE_URL", "")
if not db_url:
    print("  [SKIP] DATABASE_URL not set")
    results.extend([False, False])
else:
    eng = create_engine(db_url)
    with eng.connect() as conn:
        audit_rows = conn.execute(
            sa_text("SELECT entity_name, action FROM audit_logs ORDER BY timestamp DESC LIMIT 10")
        ).fetchall()
        print(f"  AuditLog: {[dict(r._mapping) for r in audit_rows]}")
        ok_audit = any("Lead" in str(dict(r._mapping)) for r in audit_rows)
        results.append(ok_audit)
        print(f"  {PASS if ok_audit else FAIL} Audit records exist")

        outbox_rows = conn.execute(
            sa_text("SELECT event_type, topic FROM outbox_messages ORDER BY created_at DESC LIMIT 10")
        ).fetchall()
        print(f"  Outbox: {[dict(r._mapping) for r in outbox_rows]}")
        ok_outbox = any(
            dict(r._mapping)["event_type"] in
            ("LeadCreated", "LeadUpdated", "LeadDeleted",
             "EnquiryCreated", "FollowUpScheduled")
            for r in outbox_rows
        )
        results.append(ok_outbox)
        print(f"  {PASS if ok_outbox else FAIL} Outbox events exist")

# ── Restart Probe ──────────────────────────────────────────────────────────────
print("\n--- Restart Probe ---")
r = client.get(f"{CRM}/ready")
check("Ready after ops", r.status_code, r.json(), 200, {"status": "ready"})

# ── Summary ────────────────────────────────────────────────────────────────────
print("\n=== Summary ===")
passed = sum(results)
total  = len(results)
print(f"  PASSED: {passed}/{total}")
if passed < total:
    print(f"  FAILED: {total - passed} checks")
    sys.exit(1)
else:
    print("  ALL PASS ✓")
