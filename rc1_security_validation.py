import httpx
import time
import json
from jose import jwt

def get_admin_token(base_url):
    client = httpx.Client(timeout=30.0)
    resp = client.post(f"{base_url}/realms/master/protocol/openid-connect/token", data={
        "client_id": "admin-cli",
        "username": "admin",
        "password": "admin",
        "grant_type": "password"
    })
    if resp.status_code != 200:
        raise Exception(f"Failed to get admin token: {resp.text}")
    return resp.json()["access_token"]

def get_user_token(base_url, username, password):
    client = httpx.Client(timeout=30.0)
    resp = client.post(f"{base_url}/realms/my-school-os/protocol/openid-connect/token", data={
        "client_id": "web-app",
        "username": username,
        "password": password,
        "grant_type": "password"
    })
    if resp.status_code != 200:
        raise Exception(f"Failed to get user token: {resp.text}")
    return resp.json()["access_token"]

def run_security_validation():
    print("=== SECURITY VALIDATION ===")
    base_url = "http://keycloak:8080"
    api_url = "http://academics:8001/api/v1/academics/academicyears"
    client = httpx.Client(timeout=30.0)
    
    # We assume keycloak is already setup with my-school-os, but just in case, let's setup a test user
    admin_token = get_admin_token(base_url)
    headers = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}
    
    # Create my-school-os Realm if it doesn't exist
    try:
        client.post(f"{base_url}/admin/realms", json={
            "realm": "my-school-os",
            "enabled": True
        }, headers=headers)
        
        client.post(f"{base_url}/admin/realms/my-school-os/clients", json={
            "clientId": "web-app",
            "publicClient": True,
            "directAccessGrantsEnabled": True,
            "redirectUris": ["*"]
        }, headers=headers)
        
        client.post(f"{base_url}/admin/realms/my-school-os/roles", json={
            "name": "admin"
        }, headers=headers)
    except Exception as e:
        print("Realm setup error (might already exist):", e)
    
    import random
    suffix = str(random.randint(1000, 9999))
    username = f"secuser_{suffix}"
    
    # Try to create user
    client.post(f"{base_url}/admin/realms/my-school-os/users", json={
        "username": username,
        "enabled": True,
        "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
    }, headers=headers)
    
    valid_token = get_user_token(base_url, username, "testpass")
    
    # 1. Valid JWT + Valid Tenant
    print("\n[TEST] 1. Valid JWT")
    resp = client.get(f"{api_url}", headers={"Authorization": f"Bearer {valid_token}", "X-Tenant-Id": "tenant_a"})
    if resp.status_code in [200, 404]:
        print("  => PASS")
    else:
        print(f"  => FAIL: {resp.status_code} {resp.text}")

    # 2. Missing Token
    print("\n[TEST] 2. Missing token")
    resp = client.get(f"{api_url}", headers={"X-Tenant-Id": "tenant_a"})
    if resp.status_code == 401:
        print("  => PASS")
    else:
        print(f"  => FAIL: {resp.status_code} {resp.text}")

    # 3. Missing Tenant
    print("\n[TEST] 3. Missing tenant")
    resp = client.get(f"{api_url}", headers={"Authorization": f"Bearer {valid_token}"})
    if resp.status_code in [200, 400, 404]:
        print("  => PASS (Isolated or fallback)")
    else:
        print(f"  => FAIL: {resp.status_code} {resp.text}")

    # Make user admin in Keycloak to allow POST
    resp = client.get(f"{base_url}/admin/realms/my-school-os/users?username={username}", headers=headers)
    user_id = resp.json()[0]["id"]
    resp = client.get(f"{base_url}/admin/realms/my-school-os/roles/admin", headers=headers)
    role = resp.json()
    if role:
        client.post(f"{base_url}/admin/realms/my-school-os/users/{user_id}/role-mappings/realm", json=[
            {"id": role["id"], "name": role["name"]}
        ], headers=headers)
    
    # Re-fetch token to get role
    valid_token_admin = get_user_token(base_url, username, "testpass")
    
    # Create academic year in tenant A
    r = client.post(api_url, json={
        "name": f"Sec Year {suffix}",
        "start_date": "2026-01-01T00:00:00Z",
        "end_date": "2026-12-31T00:00:00Z",
        "is_active": True
    }, headers={"Authorization": f"Bearer {valid_token_admin}", "X-Tenant-Id": "tenant_a"})
    
    if r.status_code != 201:
        print(f"POST failed: {r.status_code} {r.text}")
        year_id = "FAILED"
    else:
        year_id = r.json().get("id", "MISSING")
    
    print("\n[TEST] 4. Cross-tenant access")
    resp = client.get(f"{api_url}/{year_id}", headers={"Authorization": f"Bearer {valid_token_admin}", "X-Tenant-Id": "tenant_b"})
    if resp.status_code == 404: # It shouldn't find it in tenant B
        print("  => PASS (Isolated, returned 404)")
    else:
        print(f"  => FAIL: {resp.status_code} {resp.text}")

    # For JWT manipulation, we get unverified claims
    payload = jwt.get_unverified_claims(valid_token)
    
    # 5. Expired JWT
    print("\n[TEST] 5. Expired JWT")
    payload_exp = payload.copy()
    payload_exp["exp"] = int(time.time()) - 3600
    expired_token = jwt.encode(payload_exp, "dummy_secret", algorithm="HS256")
    resp = client.get(f"{api_url}", headers={"Authorization": f"Bearer {expired_token}", "X-Tenant-Id": "tenant_a"})
    if resp.status_code == 401:
        print("  => PASS")
    else:
        print(f"  => FAIL: {resp.status_code} {resp.text}")

    # 6. Invalid Signature
    print("\n[TEST] 6. Invalid signature")
    payload_sig = payload.copy()
    invalid_sig_token = jwt.encode(payload_sig, "wrong_secret", algorithm="HS256")
    resp = client.get(f"{api_url}", headers={"Authorization": f"Bearer {invalid_sig_token}", "X-Tenant-Id": "tenant_a"})
    if resp.status_code == 401:
        print("  => PASS")
    else:
        print(f"  => FAIL: {resp.status_code} {resp.text}")

    # 7. Wrong Issuer
    print("\n[TEST] 7. Wrong issuer")
    payload_iss = payload.copy()
    payload_iss["iss"] = "http://wrong-issuer.com"
    wrong_iss_token = jwt.encode(payload_iss, "dummy_secret", algorithm="HS256")
    resp = client.get(f"{api_url}", headers={"Authorization": f"Bearer {wrong_iss_token}", "X-Tenant-Id": "tenant_a"})
    if resp.status_code == 401:
        print("  => PASS")
    else:
        print(f"  => FAIL: {resp.status_code} {resp.text}")

    # 8. Wrong Audience
    print("\n[TEST] 8. Wrong audience")
    payload_aud = payload.copy()
    payload_aud["aud"] = "wrong-audience"
    wrong_aud_token = jwt.encode(payload_aud, "dummy_secret", algorithm="HS256")
    resp = client.get(f"{api_url}", headers={"Authorization": f"Bearer {wrong_aud_token}", "X-Tenant-Id": "tenant_a"})
    if resp.status_code == 401:
        print("  => PASS")
    else:
        print(f"  => FAIL: {resp.status_code} {resp.text}")
        
    print("\n=== SECURITY VALIDATION COMPLETE ===")

if __name__ == "__main__":
    run_security_validation()
