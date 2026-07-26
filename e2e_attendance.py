import httpx
import uuid

def test_attendance():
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
    
    # Try to create teacher role
    print("Creating teacher role...")
    client.post(f"{base_url}/admin/realms/my-school-os/roles", json={
        "name": "teacher"
    }, headers=headers)
    
    import random
    suffix = str(random.randint(1000, 9999))
    username = f"attendance_teacher_{suffix}"
    
    # Create teacher user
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
    resp = client.get(f"{base_url}/admin/realms/my-school-os/roles/teacher", headers=headers)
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
    api_url = "http://api_gateway:80/api/v1/attendance/records"
    
    print("\n--- TEST: Mark Attendance (Tenant A) ---")
    headers_a = {"Authorization": f"Bearer {user_token}", "X-Tenant-Id": "tenant_a"}
    resp = client.post(api_url, json={
        "student_id": "S123",
        "course_id": "C101",
        "date": "2026-07-17",
        "status": "PRESENT",
        "remarks": "On time"
    }, headers=headers_a)
    print(f"POST {api_url}: {resp.status_code} {resp.text}")
    record_id = resp.json()["id"]
    
    print("\n--- TEST: List Attendance (Tenant A) ---")
    resp = client.get(api_url, headers=headers_a)
    print(f"GET {api_url}: {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Get Attendance (Tenant A) ---")
    resp = client.get(f"{api_url}/{record_id}", headers=headers_a)
    print(f"GET {api_url}/{record_id}: {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Get Attendance Isolation (Tenant B) ---")
    headers_b = {"Authorization": f"Bearer {user_token}", "X-Tenant-Id": "tenant_b"}
    resp = client.get(f"{api_url}/{record_id}", headers=headers_b)
    print(f"GET {api_url}/{record_id} (tenant_b): {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Update Attendance (Tenant A) ---")
    resp = client.put(f"{api_url}/{record_id}", json={
        "status": "LATE",
        "remarks": "Arrived 10 minutes late"
    }, headers=headers_a)
    print(f"PUT {api_url}/{record_id}: {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Delete Attendance (Tenant A) ---")
    resp = client.delete(f"{api_url}/{record_id}", headers=headers_a)
    print(f"DELETE {api_url}/{record_id}: {resp.status_code} {resp.text}")
    
    print("\n--- TEST: Get Attendance After Delete (Tenant A) ---")
    resp = client.get(f"{api_url}/{record_id}", headers=headers_a)
    print(f"GET {api_url}/{record_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Invalid JWT (401) ---")
    resp = client.get(api_url, headers={"Authorization": "Bearer invalid_token", "X-Tenant-Id": "tenant_a"})
    print(f"GET {api_url} (invalid token): {resp.status_code} {resp.text}")

    print("\n--- TEST: Insufficient Role (403) ---")
    # Create student role/user if not exists
    client.post(f"{base_url}/admin/realms/my-school-os/roles", json={"name": "student"}, headers=headers)
    student_user = f"attendance_student_{suffix}"
    client.post(f"{base_url}/admin/realms/my-school-os/users", json={
        "username": student_user,
        "enabled": True,
        "credentials": [{"type": "password", "value": "testpass", "temporary": False}]
    }, headers=headers)
    resp = client.get(f"{base_url}/admin/realms/my-school-os/users?username={student_user}", headers=headers)
    student_uid = resp.json()[0]["id"]
    resp = client.get(f"{base_url}/admin/realms/my-school-os/roles/student", headers=headers)
    student_role = resp.json()
    client.post(f"{base_url}/admin/realms/my-school-os/users/{student_uid}/role-mappings/realm", json=[
        {"id": student_role["id"], "name": student_role["name"]}
    ], headers=headers)
    
    resp = client.post(f"{base_url}/realms/my-school-os/protocol/openid-connect/token", data={
        "client_id": "web-app",
        "username": student_user,
        "password": "testpass",
        "grant_type": "password"
    })
    student_token = resp.json()["access_token"]
    
    # Try to mark attendance with student role
    resp = client.post(api_url, json={
        "student_id": "S123",
        "course_id": "C101",
        "date": "2026-07-17",
        "status": "PRESENT"
    }, headers={"Authorization": f"Bearer {student_token}", "X-Tenant-Id": "tenant_a"})
    print(f"POST {api_url} (student role): {resp.status_code} {resp.text}")

if __name__ == "__main__":
    test_attendance()
