import httpx
import time

def setup_keycloak_and_test():
    base_url = "http://keycloak:8080"
    client = httpx.Client(timeout=30.0)
    
    # 1. Get Master Admin Token
    print("Getting master admin token...")
    resp = client.post(f"{base_url}/realms/master/protocol/openid-connect/token", data={
        "client_id": "admin-cli",
        "username": "admin",
        "password": "admin",
        "grant_type": "password"
    })
    
    if resp.status_code != 200:
        print(f"Failed to get admin token: {resp.text}")
        return
        
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    # 2. Create my-school-os Realm
    print("Creating my-school-os realm...")
    client.post(f"{base_url}/admin/realms", json={
        "realm": "my-school-os",
        "enabled": True
    }, headers=headers)
    
    # 3. Create web-app client
    print("Creating web-app client...")
    resp = client.post(f"{base_url}/admin/realms/my-school-os/clients", json={
        "clientId": "web-app",
        "publicClient": True,
        "directAccessGrantsEnabled": True,
        "redirectUris": ["*"]
    }, headers=headers)
    
    # 4. Create admin role
    print("Creating admin role...")
    client.post(f"{base_url}/admin/realms/my-school-os/roles", json={
        "name": "admin"
    }, headers=headers)
    
    import random
    suffix = str(random.randint(1000, 9999))
    username = f"testadmin_{suffix}"
    
    # 5. Create testadmin user
    print(f"Creating {username} user...")
    resp = client.post(f"{base_url}/admin/realms/my-school-os/users", json={
        "username": username,
        "enabled": True,
        "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
    }, headers=headers)
    
    # Get user id
    resp = client.get(f"{base_url}/admin/realms/my-school-os/users?username={username}", headers=headers)
    user_id = resp.json()[0]["id"]
    
    # Get role id
    resp = client.get(f"{base_url}/admin/realms/my-school-os/roles/admin", headers=headers)
    role = resp.json()
    
    # Assign role
    client.post(f"{base_url}/admin/realms/my-school-os/users/{user_id}/role-mappings/realm", json=[
        {"id": role["id"], "name": role["name"]}
    ], headers=headers)
    
    print("Keycloak setup complete.")
    
    # 6. Get testadmin token
    print(f"Getting token for {username}...")
    resp = client.post(f"{base_url}/realms/my-school-os/protocol/openid-connect/token", data={
        "client_id": "web-app",
        "username": username,
        "password": "testpass",
        "grant_type": "password"
    })
    
    user_token = resp.json()["access_token"]
    
    # 7. Test CRUD and Tenant Isolation
    api_url = "http://academics:8001/academics/courses"
    auth_headers_a = {"Authorization": f"Bearer {user_token}", "X-Tenant-Id": "tenant_a"}
    auth_headers_b = {"Authorization": f"Bearer {user_token}", "X-Tenant-Id": "tenant_b"}
    
    print("\n--- Test 1: Create Course in tenant_a ---")
    payload = {
        "code": "CS101",
        "title": "Intro to CS",
        "description": "Basics",
        "credits": 3,
        "prerequisites": []
    }
    resp = client.post(api_url, json=payload, headers=auth_headers_a)
    print(f"POST {api_url}: {resp.status_code} {resp.text}")
    
    print("\n--- Test 2: Get Course in tenant_a ---")
    resp = client.get(f"{api_url}/CS101", headers=auth_headers_a)
    print(f"GET {api_url}/CS101: {resp.status_code} {resp.text}")
    
    print("\n--- Test 3: Get Course in tenant_b (Isolation check) ---")
    resp = client.get(f"{api_url}/CS101", headers=auth_headers_b)
    print(f"GET {api_url}/CS101: {resp.status_code} {resp.text}")
    
    print("\n--- Test 4: Delete Course in tenant_a ---")
    resp = client.delete(f"{api_url}/CS101", headers=auth_headers_a)
    print(f"DELETE {api_url}/CS101: {resp.status_code} {resp.text}")

if __name__ == "__main__":
    setup_keycloak_and_test()
