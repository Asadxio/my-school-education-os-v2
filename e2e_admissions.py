import httpx
import uuid

def test_admissions():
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
    
    # Try to create my-school-os realm (might exist)
    client.post(f"{base_url}/admin/realms", json={
        "realm": "my-school-os",
        "enabled": True
    }, headers=headers)
    
    # Try to create admissions_officer role
    print("Creating admissions_officer role...")
    client.post(f"{base_url}/admin/realms/my-school-os/roles", json={
        "name": "admissions_officer"
    }, headers=headers)
    
    import random
    suffix = str(random.randint(1000, 9999))
    username = f"admissions_admin_{suffix}"
    
    # Create admissions_admin user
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
    resp = client.get(f"{base_url}/admin/realms/my-school-os/roles/admissions_officer", headers=headers)
    role = resp.json()
    
    # Assign role
    client.post(f"{base_url}/admin/realms/my-school-os/users/{user_id}/role-mappings/realm", json=[
        {"id": role["id"], "name": role["name"]}
    ], headers=headers)
    
    # Get user token
    print(f"Getting token for {username}...")
    resp = client.post(f"{base_url}/realms/my-school-os/protocol/openid-connect/token", data={
        "client_id": "web-app",
        "username": username,
        "password": "testpass",
        "grant_type": "password"
    })
    user_token = resp.json()["access_token"]
    
    # TEST CRUD
    api_url = "http://localhost:8005/api/v1/admissions/students"
    
    print("\n--- TEST: Create Student (Tenant A) ---")
    headers_a = {"Authorization": f"Bearer {user_token}", "X-Tenant-Id": "tenant_a"}
    resp = client.post(api_url, json={
        "first_name": "Alice",
        "last_name": "Smith",
        "program": "Engineering"
    }, headers=headers_a)
    print(f"POST {api_url}: {resp.status_code} {resp.text}")
    student_id = resp.json()["id"]
    
    print("\n--- TEST: List Students (Tenant A) ---")
    resp = client.get(api_url, headers=headers_a)
    print(f"GET {api_url}: {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Get Student (Tenant A) ---")
    resp = client.get(f"{api_url}/{student_id}", headers=headers_a)
    print(f"GET {api_url}/{student_id}: {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Get Student Isolation (Tenant B) ---")
    headers_b = {"Authorization": f"Bearer {user_token}", "X-Tenant-Id": "tenant_b"}
    resp = client.get(f"{api_url}/{student_id}", headers=headers_b)
    print(f"GET {api_url}/{student_id} (tenant_b): {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Update Student (Tenant A) ---")
    resp = client.put(f"{api_url}/{student_id}", json={
        "first_name": "Alice Updated",
        "last_name": "Smith",
        "program": "Engineering"
    }, headers=headers_a)
    print(f"PUT {api_url}/{student_id}: {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Delete Student (Tenant A) ---")
    resp = client.delete(f"{api_url}/{student_id}", headers=headers_a)
    print(f"DELETE {api_url}/{student_id}: {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Get Student After Delete (Tenant A) ---")
    resp = client.get(f"{api_url}/{student_id}", headers=headers_a)
    print(f"GET {api_url}/{student_id}: {resp.status_code} {resp.text}")

if __name__ == "__main__":
    test_admissions()
