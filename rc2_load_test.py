import asyncio
import httpx
import time
import statistics
import sys
import uuid
import random

BASE_URL_KC = "http://keycloak:8080"
BASE_URL_API = "http://admissions:8005"
REALM = "my-school-os"

async def get_admin_token(client: httpx.AsyncClient) -> str:
    resp = await client.post(f"{BASE_URL_KC}/realms/master/protocol/openid-connect/token", data={
        "client_id": "admin-cli",
        "username": "admin",
        "password": "admin",
        "grant_type": "password"
    })
    resp.raise_for_status()
    return resp.json()["access_token"]

async def prepare_load_test_user() -> str:
    async with httpx.AsyncClient(timeout=30.0) as client:
        admin_token = await get_admin_token(client)
        headers = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}
        
        username = f"lt_user_{uuid.uuid4().hex[:8]}"
        password = "testpassword"
        
        # Ensure realm exists (ignore if it does)
        try:
            await client.post(f"{BASE_URL_KC}/admin/realms", json={"realm": REALM, "enabled": True}, headers=headers)
        except Exception:
            pass
            
        # Ensure client exists
        try:
            await client.post(f"{BASE_URL_KC}/admin/realms/{REALM}/clients", json={
                "clientId": "web-app",
                "enabled": True,
                "publicClient": True,
                "directAccessGrantsEnabled": True
            }, headers=headers)
        except Exception:
            pass
            
        # Ensure role exists
        try:
            await client.post(f"{BASE_URL_KC}/admin/realms/{REALM}/roles", json={"name": "admin"}, headers=headers)
        except Exception:
            pass
        
        # Create user
        await client.post(f"{BASE_URL_KC}/admin/realms/{REALM}/users", json={
            "username": username,
            "enabled": True,
            "credentials": [{"type": "password", "value": password, "temporary": False}]
        }, headers=headers)
        
        # Get user id
        resp = await client.get(f"{BASE_URL_KC}/admin/realms/{REALM}/users?username={username}", headers=headers)
        user_id = resp.json()[0]["id"]
        
        # Get role id
        resp = await client.get(f"{BASE_URL_KC}/admin/realms/{REALM}/roles/admin", headers=headers)
        role = resp.json()
        
        # Assign role
        await client.post(f"{BASE_URL_KC}/admin/realms/{REALM}/users/{user_id}/role-mappings/realm", json=[
            {"id": role["id"], "name": role["name"]}
        ], headers=headers)
        
        return username, password

async def user_task(task_id: int, username: str, password: str, duration: int, results: list):
    async with httpx.AsyncClient(timeout=10.0, limits=httpx.Limits(max_connections=1000, max_keepalive_connections=200)) as client:
        start_time = time.time()
        
        # 1. Authentication (Login)
        auth_start = time.time()
        try:
            resp = await client.post(f"{BASE_URL_KC}/realms/{REALM}/protocol/openid-connect/token", data={
                "client_id": "web-app",
                "username": username,
                "password": password,
                "grant_type": "password"
            })
            resp.raise_for_status()
            token = resp.json()["access_token"]
            results.append(("auth", True, time.time() - auth_start))
        except Exception as e:
            results.append(("auth", False, time.time() - auth_start, f"Exception: {e}"))
            return # If auth fails, we can't continue
            
        headers = {"Authorization": f"Bearer {token}", "X-Tenant-Id": "tenant_a"}
        
        while time.time() - start_time < duration:
            # 2. Health Endpoint
            t0 = time.time()
            try:
                r = await client.get(f"{BASE_URL_API}/api/v1/admissions/health")
                results.append(("health", r.status_code == 200, time.time() - t0, f"Status: {r.status_code} {r.text}"))
            except Exception as e:
                results.append(("health", False, time.time() - t0, f"Exception: {e}"))
                
            # 3. Create Applicant
            t0 = time.time()
            applicant_id = None
            try:
                r = await client.post(f"{BASE_URL_API}/api/v1/admissions/applicants", json={
                    "first_name": "Load",
                    "last_name": f"Tester_{task_id}_{random.randint(100, 999)}",
                    "email": f"lt_{uuid.uuid4().hex[:12]}@example.com",
                    "phone": f"9{random.randint(100000000, 999999999)}",
                    "target_grade": "Grade 10"
                }, headers=headers)
                success = r.status_code in [200, 201]
                if success:
                    applicant_id = r.json().get("id")
                results.append(("create_applicant", success, time.time() - t0, f"Status: {r.status_code} {r.text}"))
            except Exception as e:
                results.append(("create_applicant", False, time.time() - t0, f"Exception: {e}"))
                
            # 4. Get Applicant
            if applicant_id:
                t0 = time.time()
                try:
                    r = await client.get(f"{BASE_URL_API}/api/v1/admissions/applicants/{applicant_id}", headers=headers)
                    results.append(("get_applicant", r.status_code == 200, time.time() - t0, f"Status: {r.status_code} {r.text}"))
                except Exception as e:
                    results.append(("get_applicant", False, time.time() - t0, f"Exception: {e}"))
                    
            # 5. List Applicants
            t0 = time.time()
            try:
                r = await client.get(f"{BASE_URL_API}/api/v1/admissions/applicants", headers=headers)
                results.append(("list_applicants", r.status_code == 200, time.time() - t0, f"Status: {r.status_code} {r.text}"))
            except Exception as e:
                results.append(("list_applicants", False, time.time() - t0, f"Exception: {e}"))
            
            # Sleep slightly between loop iterations to simulate think time
            await asyncio.sleep(0.5)

async def run_load_test(concurrent_users: int, duration: int):
    print(f"\n--- Starting Load Test: {concurrent_users} Users for {duration}s ---")
    
    try:
        username, password = await prepare_load_test_user()
    except Exception as e:
        print(f"Failed to prepare load test user: {e}")
        return
        
    results = []
    tasks = []
    for i in range(concurrent_users):
        tasks.append(user_task(i, username, password, duration, results))
        
    start_time = time.time()
    await asyncio.gather(*tasks)
    total_time = time.time() - start_time
    
    if not results:
        print("No results collected!")
        return
        
    latencies = [r[2] for r in results]
    successes = [r for r in results if r[1]]
    failures = [r for r in results if not r[1]]
    
    avg_lat = statistics.mean(latencies)
    median_lat = statistics.median(latencies)
    p95_lat = statistics.quantiles(latencies, n=100)[94] if len(latencies) > 100 else max(latencies)
    p99_lat = statistics.quantiles(latencies, n=100)[98] if len(latencies) > 100 else max(latencies)
    max_lat = max(latencies)
    
    rps = len(results) / total_time
    error_rate = len(failures) / len(results) * 100
    
    print(f"Results for {concurrent_users} Users:")
    print(f"Total Requests: {len(results)}")
    print(f"Successful: {len(successes)}")
    print(f"Failed: {len(failures)}")
    print(f"Error Rate: {error_rate:.2f}%")
    print(f"Requests/sec: {rps:.2f}")
    print(f"Avg Latency: {avg_lat*1000:.2f} ms")
    print(f"Median Latency: {median_lat*1000:.2f} ms")
    print(f"P95 Latency: {p95_lat*1000:.2f} ms")
    print(f"P99 Latency: {p99_lat*1000:.2f} ms")
    print(f"Max Latency: {max_lat*1000:.2f} ms")
    print("-" * 50)

async def main():
    if len(sys.argv) > 1:
        users = int(sys.argv[1])
        await run_load_test(users, 30)
    else:
        for users in [10, 50, 100]:
            await run_load_test(users, 10)
            await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(main())
