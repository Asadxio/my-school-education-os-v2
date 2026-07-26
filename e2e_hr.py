#!/usr/bin/env python3
"""
E2E verification for the HR domain.
Uses Keycloak for real JWTs. Run inside the hr container:
  docker exec silly-volta-hr-1 python /app/e2e_hr.py
"""
import sys
import random
import uuid
import os
import httpx
from sqlalchemy import create_engine, text as sa_text

KEYCLOAK = "http://keycloak:8080"
GATEWAY  = "http://api_gateway:80"
HR       = f"{GATEWAY}/api/v1/hr"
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
    print(f"{icon} {name} | HTTP {status} | {str(body)[:150]}")
    return body


# ── Keycloak Bootstrap ────────────────────────────────────────────────────────

print("\n=== HR Domain E2E ===\n")
print("--- Keycloak Bootstrap ---")

resp = client.post(f"{KEYCLOAK}/realms/master/protocol/openid-connect/token", data={
    "client_id": "admin-cli", "username": "admin",
    "password": "admin", "grant_type": "password",
})
if resp.status_code != 200:
    print(f"FATAL: {resp.status_code} {resp.text}"); sys.exit(1)

adm_token = resp.json()["access_token"]
adm_hdrs = {"Authorization": f"Bearer {adm_token}", "Content-Type": "application/json"}

# Ensure realm
client.post(f"{KEYCLOAK}/admin/realms", json={"realm": REALM, "enabled": True}, headers=adm_hdrs)

# Ensure hr_manager role
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/roles", json={"name": "hr_manager"}, headers=adm_hdrs)
print("  role 'hr_manager' ensured")

suffix = str(random.randint(1000, 9999))

# Create hr_manager user
hr_user = f"hr_mgr_{suffix}"
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users", json={
    "username": hr_user, "enabled": True,
    "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
}, headers=adm_hdrs)
resp = client.get(f"{KEYCLOAK}/admin/realms/{REALM}/users?username={hr_user}", headers=adm_hdrs)
hr_uid = resp.json()[0]["id"]
resp = client.get(f"{KEYCLOAK}/admin/realms/{REALM}/roles/hr_manager", headers=adm_hdrs)
hr_role = resp.json()
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users/{hr_uid}/role-mappings/realm",
            json=[{"id": hr_role["id"], "name": hr_role["name"]}], headers=adm_hdrs)
print(f"  user '{hr_user}' created with 'hr_manager' role")

# Create unprivileged user
plain_user = f"plain_{suffix}"
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users", json={
    "username": plain_user, "enabled": True,
    "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
}, headers=adm_hdrs)
print(f"  user '{plain_user}' created (no roles)")

# Get tokens
resp = client.post(f"{KEYCLOAK}/realms/{REALM}/protocol/openid-connect/token", data={
    "client_id": CLIENT, "username": hr_user,
    "password": "testpass", "grant_type": "password",
})
if resp.status_code != 200:
    print(f"FATAL token: {resp.text}"); sys.exit(1)
hr_token = resp.json()["access_token"]
print(f"  hr_manager JWT obtained (len={len(hr_token)})")

resp = client.post(f"{KEYCLOAK}/realms/{REALM}/protocol/openid-connect/token", data={
    "client_id": CLIENT, "username": plain_user,
    "password": "testpass", "grant_type": "password",
})
plain_token = resp.json()["access_token"]
print(f"  plain JWT obtained (no roles, len={len(plain_token)})")

HDR_A = {"Authorization": f"Bearer {hr_token}",    "X-Tenant-Id": "tenant_a"}
HDR_B = {"Authorization": f"Bearer {hr_token}",    "X-Tenant-Id": "tenant_b"}
HDR_PLAIN = {"Authorization": f"Bearer {plain_token}", "X-Tenant-Id": "tenant_a"}
HDR_BAD = {"Authorization": "Bearer invalid.jwt.token"}

# ── Health / Ready ─────────────────────────────────────────────────────────────

print("\n--- Health ---")
r = client.get(f"{HR}/health")
check("GET /health", r.status_code, r.json(), 200, {"status": "ok"})

r = client.get(f"{HR}/ready")
check("GET /ready", r.status_code, r.json(), 200, {"status": "ready"})

# ── Auth ───────────────────────────────────────────────────────────────────────

print("\n--- Auth ---")
r = client.get(f"{HR}/employees")
check("No token -> 401", r.status_code, r.json(), 401)

r = client.get(f"{HR}/employees", headers=HDR_BAD)
check("Bad JWT -> 401", r.status_code, r.json(), 401)

r = client.get(f"{HR}/employees", headers=HDR_PLAIN)
check("No hr_manager role -> 403", r.status_code, r.json(), 403)

# ── Employee CRUD ──────────────────────────────────────────────────────────────

print("\n--- Employee CRUD (Tenant A) ---")
email = f"alice.{suffix}@example.com"

r = client.post(f"{HR}/employees", json={
    "first_name": "Alice", "last_name": "Smith",
    "email": email, "department": "Engineering",
    "designation": "Software Engineer"
}, headers=HDR_A)
emp = check("POST /employees (hire)", r.status_code, r.json(), 201)
emp_id = emp.get("id", "MISSING")

r = client.get(f"{HR}/employees", headers=HDR_A)
check("GET /employees (list)", r.status_code, r.json(), 200)

r = client.get(f"{HR}/employees/{emp_id}", headers=HDR_A)
check("GET /employees/{id}", r.status_code, r.json(), 200, {"id": emp_id})

r = client.put(f"{HR}/employees/{emp_id}", json={
    "first_name": "Alice", "last_name": "Johnson",
    "email": email, "department": "Product",
    "designation": "Senior Engineer", "status": "active"
}, headers=HDR_A)
check("PUT /employees/{id} (update)", r.status_code, r.json(), 200,
      {"last_name": "Johnson", "department": "Product"})

# ── Status Update ──────────────────────────────────────────────────────────────

print("\n--- Status Update ---")
r = client.put(f"{HR}/employees/{emp_id}", json={
    "first_name": "Alice", "last_name": "Johnson",
    "email": email, "department": "Product",
    "designation": "Senior Engineer", "status": "on_leave"
}, headers=HDR_A)
check("PUT status -> on_leave", r.status_code, r.json(), 200, {"status": "on_leave"})

# ── Delete (Terminate) ─────────────────────────────────────────────────────────

print("\n--- Terminate ---")
r = client.delete(f"{HR}/employees/{emp_id}", headers=HDR_A)
check("DELETE /employees/{id}", r.status_code, r.json(), 200, {"status": "terminated"})

r = client.get(f"{HR}/employees/{emp_id}", headers=HDR_A)
check("GET terminated -> 404", r.status_code, r.json(), 404)

# ── Tenant Isolation ───────────────────────────────────────────────────────────

print("\n--- Tenant Isolation ---")
email2 = f"bob.{suffix}@example.com"
r = client.post(f"{HR}/employees", json={
    "first_name": "Bob", "last_name": "Tenant-A",
    "email": email2, "department": "HR",
    "designation": "Recruiter"
}, headers=HDR_A)
ta_emp = check("Create employee as Tenant A", r.status_code, r.json(), 201)
ta_emp_id = ta_emp.get("id", "MISSING")

r = client.get(f"{HR}/employees/{ta_emp_id}", headers=HDR_B)
check("Tenant B cannot see Tenant A employee -> 404", r.status_code, r.json(), 404)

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
        print(f"  AuditLog rows: {[dict(r._mapping) for r in audit_rows]}")
        ok_audit = any("EmployeeModel" in str(dict(r._mapping)) for r in audit_rows)
        results.append(ok_audit)
        print(f"  {PASS if ok_audit else FAIL} Audit records exist")

        outbox_rows = conn.execute(
            sa_text("SELECT event_type, topic FROM outbox_messages ORDER BY created_at DESC LIMIT 10")
        ).fetchall()
        print(f"  Outbox rows: {[dict(r._mapping) for r in outbox_rows]}")
        ok_outbox = any(
            dict(r._mapping)["event_type"] in
            ("EmployeeHired", "EmployeeUpdated", "EmployeeTerminated")
            for r in outbox_rows
        )
        results.append(ok_outbox)
        print(f"  {PASS if ok_outbox else FAIL} Outbox events exist")

# ── Restart Check ──────────────────────────────────────────────────────────────

print("\n--- Restart (ready probe) ---")
r = client.get(f"{HR}/ready")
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
