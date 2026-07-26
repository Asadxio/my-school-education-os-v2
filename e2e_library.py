#!/usr/bin/env python3
"""
E2E verification for the Library domain.
Uses Keycloak to issue real JWTs with the 'librarian' role.
Runs inside a Docker container that can reach keycloak:8080 and api_gateway:80.
"""
import sys
import json
import random
import uuid
import httpx

KEYCLOAK = "http://keycloak:8080"
GATEWAY  = "http://api_gateway:80"
LIBRARY  = f"{GATEWAY}/api/v1/library"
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
    print(f"{icon} {name} | HTTP {status} | {str(body)[:140]}")
    return body


# ── Bootstrap Keycloak ────────────────────────────────────────────────────────

print("\n=== Library Domain E2E ===\n")
print("--- Keycloak Bootstrap ---")

# 1. Master admin token
resp = client.post(f"{KEYCLOAK}/realms/master/protocol/openid-connect/token", data={
    "client_id": "admin-cli",
    "username":  "admin",
    "password":  "admin",
    "grant_type": "password",
})
if resp.status_code != 200:
    print(f"FATAL: Cannot get Keycloak admin token: {resp.status_code} {resp.text}")
    sys.exit(1)

admin_token = resp.json()["access_token"]
adm_headers = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}

# 2. Ensure realm exists
client.post(f"{KEYCLOAK}/admin/realms", json={"realm": REALM, "enabled": True}, headers=adm_headers)

# 3. Ensure 'librarian' realm role exists
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/roles", json={"name": "librarian"}, headers=adm_headers)
print("  role 'librarian' ensured")

# 4. Create a librarian user
suffix = str(random.randint(1000, 9999))
lib_username = f"librarian_{suffix}"
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users", json={
    "username": lib_username,
    "enabled": True,
    "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
}, headers=adm_headers)
resp = client.get(f"{KEYCLOAK}/admin/realms/{REALM}/users?username={lib_username}", headers=adm_headers)
lib_user_id = resp.json()[0]["id"]

# 5. Assign 'librarian' role to user
resp = client.get(f"{KEYCLOAK}/admin/realms/{REALM}/roles/librarian", headers=adm_headers)
lib_role = resp.json()
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users/{lib_user_id}/role-mappings/realm",
            json=[{"id": lib_role["id"], "name": lib_role["name"]}], headers=adm_headers)
print(f"  user '{lib_username}' created and assigned 'librarian' role")

# 6. Create a non-librarian user (for RBAC check)
student_username = f"student_{suffix}"
client.post(f"{KEYCLOAK}/admin/realms/{REALM}/users", json={
    "username": student_username,
    "enabled": True,
    "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
}, headers=adm_headers)
print(f"  user '{student_username}' created (no roles)")

# 7. Get librarian token (Tenant A)
resp = client.post(f"{KEYCLOAK}/realms/{REALM}/protocol/openid-connect/token", data={
    "client_id": CLIENT,
    "username":  lib_username,
    "password":  "testpass",
    "grant_type": "password",
})
if resp.status_code != 200:
    print(f"FATAL: Cannot get librarian token: {resp.status_code} {resp.text}")
    sys.exit(1)
lib_token = resp.json()["access_token"]
print(f"  librarian JWT obtained (len={len(lib_token)})")

# 8. Get student token (no librarian role)
resp = client.post(f"{KEYCLOAK}/realms/{REALM}/protocol/openid-connect/token", data={
    "client_id": CLIENT,
    "username":  student_username,
    "password":  "testpass",
    "grant_type": "password",
})
student_token = resp.json()["access_token"]
print(f"  student JWT obtained (no roles, len={len(student_token)})")

# ── Headers ───────────────────────────────────────────────────────────────────
HDR_A = {"Authorization": f"Bearer {lib_token}",     "X-Tenant-Id": "tenant_a"}
HDR_B = {"Authorization": f"Bearer {lib_token}",     "X-Tenant-Id": "tenant_b"}
HDR_NO_ROLE = {"Authorization": f"Bearer {student_token}", "X-Tenant-Id": "tenant_a"}
HDR_BAD  = {"Authorization": "Bearer invalid.jwt.token"}

# ── Health / Ready ────────────────────────────────────────────────────────────

print("\n--- Health ---")
r = client.get(f"{LIBRARY}/health")
check("GET /health", r.status_code, r.json(), 200, {"status": "ok"})

r = client.get(f"{LIBRARY}/ready")
check("GET /ready", r.status_code, r.json(), 200, {"status": "ready"})

# ── Auth ──────────────────────────────────────────────────────────────────────

print("\n--- Auth ---")
r = client.get(f"{LIBRARY}/books")
check("No token -> 401", r.status_code, r.json(), 401)

r = client.get(f"{LIBRARY}/books", headers=HDR_BAD)
check("Bad JWT -> 401", r.status_code, r.json(), 401)

r = client.get(f"{LIBRARY}/books", headers=HDR_NO_ROLE)
check("No librarian role -> 403", r.status_code, r.json(), 403)

# ── Book CRUD ─────────────────────────────────────────────────────────────────

print("\n--- Book CRUD (Tenant A) ---")
isbn = f"978-{uuid.uuid4().hex[:10]}"

r = client.post(f"{LIBRARY}/books",
                json={"isbn": isbn, "title": "Clean Code", "author": "Robert Martin"},
                headers=HDR_A)
book = check("POST /books (create)", r.status_code, r.json(), 201)
book_id = book.get("id", "MISSING")

r = client.get(f"{LIBRARY}/books", headers=HDR_A)
check("GET /books (list)", r.status_code, r.json(), 200)

r = client.get(f"{LIBRARY}/books/{book_id}", headers=HDR_A)
check("GET /books/{id}", r.status_code, r.json(), 200, {"id": book_id})

r = client.put(f"{LIBRARY}/books/{book_id}",
               json={"isbn": isbn, "title": "Clean Code (2nd Ed)", "author": "Robert Martin"},
               headers=HDR_A)
check("PUT /books/{id} (update)", r.status_code, r.json(), 200, {"title": "Clean Code (2nd Ed)"})

# ── Checkout / Return ─────────────────────────────────────────────────────────

print("\n--- Checkout / Return ---")
student_id = str(uuid.uuid4())

r = client.post(f"{LIBRARY}/checkouts",
                json={"book_id": book_id, "student_id": student_id},
                headers=HDR_A)
check("POST /checkouts (issue)", r.status_code, r.json(), 201)

# Double-issue should fail
r = client.post(f"{LIBRARY}/checkouts",
                json={"book_id": book_id, "student_id": student_id},
                headers=HDR_A)
check("POST /checkouts (double-issue -> 400)", r.status_code, r.json(), 400)

# Return book
r = client.post(f"{LIBRARY}/checkouts/{book_id}/return", headers=HDR_A)
check("POST /checkouts/{id}/return", r.status_code, r.json(), 200)

# ── Delete ────────────────────────────────────────────────────────────────────

print("\n--- Delete ---")
r = client.delete(f"{LIBRARY}/books/{book_id}", headers=HDR_A)
check("DELETE /books/{id}", r.status_code, r.json(), 200, {"status": "deleted"})

r = client.get(f"{LIBRARY}/books/{book_id}", headers=HDR_A)
check("GET deleted -> 404", r.status_code, r.json(), 404)

# ── Tenant Isolation ──────────────────────────────────────────────────────────

print("\n--- Tenant Isolation ---")
isbn2 = f"978-{uuid.uuid4().hex[:10]}"

r = client.post(f"{LIBRARY}/books",
                json={"isbn": isbn2, "title": "Tenant A Only", "author": "Author A"},
                headers=HDR_A)
ta_book = check("Create book as Tenant A", r.status_code, r.json(), 201)
ta_book_id = ta_book.get("id", "MISSING")

r = client.get(f"{LIBRARY}/books/{ta_book_id}", headers=HDR_B)
check("Tenant B cannot see Tenant A book -> 404", r.status_code, r.json(), 404)

# ── Audit / Outbox ────────────────────────────────────────────────────────────

print("\n--- Audit & Outbox ---")
r = client.get(f"{LIBRARY}/books/{ta_book_id}", headers=HDR_A)
audit_book_id = r.json().get("id")

# Check audit table via container
import os
from sqlalchemy import create_engine, text as sa_text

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
        ok_audit = any("BookModel" in str(dict(r._mapping)) for r in audit_rows)
        results.append(ok_audit)
        print(f"  {PASS if ok_audit else FAIL} Audit records exist")

        outbox_rows = conn.execute(
            sa_text("SELECT event_type, topic FROM outbox_messages ORDER BY created_at DESC LIMIT 10")
        ).fetchall()
        print(f"  Outbox rows: {[dict(r._mapping) for r in outbox_rows]}")
        ok_outbox = any(
            dict(r._mapping)["event_type"] in
            ("BookAdded","BookUpdated","BookDeleted","BookCheckedOut","BookReturned")
            for r in outbox_rows
        )
        results.append(ok_outbox)
        print(f"  {PASS if ok_outbox else FAIL} Outbox events exist")


# ── Summary ───────────────────────────────────────────────────────────────────

print("\n=== Summary ===")
passed = sum(results)
total = len(results)
for i, r in enumerate(results):
    pass  # already printed inline
print(f"  PASSED: {passed}/{total}")
if passed < total:
    print(f"  FAILED: {total - passed} checks")
    sys.exit(1)
else:
    print("  ALL PASS ✓")
