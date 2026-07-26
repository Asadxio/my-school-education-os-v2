import httpx
import random

def test_finance():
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
    
    # Create realm if not exists
    client.post(f"{base_url}/admin/realms", json={
        "realm": "my-school-os",
        "enabled": True
    }, headers=headers)
    
    # Create finance_officer role
    print("Creating finance_officer role...")
    client.post(f"{base_url}/admin/realms/my-school-os/roles", json={
        "name": "finance_officer"
    }, headers=headers)
    
    suffix = str(random.randint(1000, 9999))
    username = f"finance_officer_{suffix}"
    
    # Create finance_officer user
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
    resp = client.get(f"{base_url}/admin/realms/my-school-os/roles/finance_officer", headers=headers)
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
    
    # HTTP endpoints
    api_gateway = "http://api_gateway:80"
    invoices_url = f"{api_gateway}/api/v1/finance/invoices"
    payments_url = f"{api_gateway}/api/v1/finance/payments"
    
    headers_a = {"Authorization": f"Bearer {user_token}", "X-Tenant-Id": "tenant_a"}
    headers_b = {"Authorization": f"Bearer {user_token}", "X-Tenant-Id": "tenant_b"}

    print("\n--- TEST: Health and Ready ---")
    resp = client.get(f"{api_gateway}/api/v1/finance/health")
    print(f"GET Health: {resp.status_code} {resp.text}")
    resp = client.get(f"{api_gateway}/api/v1/finance/ready")
    print(f"GET Ready: {resp.status_code} {resp.text}")

    print("\n--- TEST: Create Invoice (Tenant A) ---")
    resp = client.post(invoices_url, json={
        "student_id": "S123",
        "amount": 1200.50,
        "reason": "Fall Tuition 2026"
    }, headers=headers_a)
    print(f"POST {invoices_url}: {resp.status_code} {resp.text}")
    invoice_id = resp.json()["id"]

    print("\n--- TEST: List Invoices (Tenant A) ---")
    resp = client.get(invoices_url, headers=headers_a)
    print(f"GET {invoices_url}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Get Invoice (Tenant A) ---")
    resp = client.get(f"{invoices_url}/{invoice_id}", headers=headers_a)
    print(f"GET {invoices_url}/{invoice_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Tenant Isolation for Get Invoice (Tenant B) ---")
    resp = client.get(f"{invoices_url}/{invoice_id}", headers=headers_b)
    print(f"GET {invoices_url}/{invoice_id} (tenant_b): {resp.status_code} {resp.text}")

    print("\n--- TEST: Update Invoice (Tenant A) ---")
    resp = client.put(f"{invoices_url}/{invoice_id}", json={
        "amount": 1000.00,
        "reason": "Fall Tuition 2026 (Discount Applied)"
    }, headers=headers_a)
    print(f"PUT {invoices_url}/{invoice_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Create Payment (Tenant A) ---")
    resp = client.post(payments_url, json={
        "invoice_id": invoice_id,
        "amount": 500.00
    }, headers=headers_a)
    print(f"POST {payments_url}: {resp.status_code} {resp.text}")
    payment_id = resp.json()["id"]

    print("\n--- TEST: List Payments (Tenant A) ---")
    resp = client.get(payments_url, headers=headers_a)
    print(f"GET {payments_url}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Get Payment (Tenant A) ---")
    resp = client.get(f"{payments_url}/{payment_id}", headers=headers_a)
    print(f"GET {payments_url}/{payment_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Tenant Isolation for Get Payment (Tenant B) ---")
    resp = client.get(f"{payments_url}/{payment_id}", headers=headers_b)
    print(f"GET {payments_url}/{payment_id} (tenant_b): {resp.status_code} {resp.text}")

    print("\n--- TEST: Update Payment (Tenant A) ---")
    resp = client.put(f"{payments_url}/{payment_id}", json={
        "amount": 600.00
    }, headers=headers_a)
    print(f"PUT {payments_url}/{payment_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Delete Payment (Tenant A) ---")
    resp = client.delete(f"{payments_url}/{payment_id}", headers=headers_a)
    print(f"DELETE {payments_url}/{payment_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Get Payment After Delete (Tenant A) ---")
    resp = client.get(f"{payments_url}/{payment_id}", headers=headers_a)
    print(f"GET {payments_url}/{payment_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Delete Invoice (Tenant A) ---")
    resp = client.delete(f"{invoices_url}/{invoice_id}", headers=headers_a)
    print(f"DELETE {invoices_url}/{invoice_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Get Invoice After Delete (Tenant A) ---")
    resp = client.get(f"{invoices_url}/{invoice_id}", headers=headers_a)
    print(f"GET {invoices_url}/{invoice_id}: {resp.status_code} {resp.text}")

    print("\n--- TEST: Invalid JWT (401) ---")
    resp = client.get(invoices_url, headers={"Authorization": "Bearer invalid_token", "X-Tenant-Id": "tenant_a"})
    print(f"GET {invoices_url} (invalid token): {resp.status_code} {resp.text}")

    print("\n--- TEST: Insufficient Role (403) ---")
    # Create non-finance user (student)
    client.post(f"{base_url}/admin/realms/my-school-os/roles", json={"name": "student"}, headers=headers)
    student_user = f"finance_student_{suffix}"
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
    
    resp = client.post(invoices_url, json={
        "student_id": "S123",
        "amount": 100.0,
        "reason": "Test"
    }, headers={"Authorization": f"Bearer {student_token}", "X-Tenant-Id": "tenant_a"})
    print(f"POST {invoices_url} (student role): {resp.status_code} {resp.text}")

if __name__ == "__main__":
    test_finance()
