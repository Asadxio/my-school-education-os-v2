import requests
import uuid
import time
import random
import argparse
from concurrent.futures import ThreadPoolExecutor

API_URLS = {
    "crm": "http://localhost:8001/api/v1/leads"
}

def generate_prospect(seed=None):
    if seed is not None:
        random.seed(seed)
        uid = f"{seed}_{random.randint(1000, 9999)}"
    else:
        uid = str(uuid.uuid4())[:8]
        
    return {
        "first_name": f"Simulated_{uid}",
        "last_name": "Applicant",
        "email": f"simulated.{uid}@example.com",
        "source": "traffic_simulator"
    }

def submit_lead(payload, index, total):
    print(f"[{index}/{total}] Submitting Lead: {payload['email']}")
    try:
        resp = requests.post(API_URLS["crm"], json=payload)
        if resp.status_code == 200:
            print(f"   ✅ Success: Lead ID {resp.json().get('id')}")
            return True
        else:
            print(f"   ❌ Failed: {resp.status_code} - {resp.text}")
    except requests.exceptions.ConnectionError:
        print("   ❌ Failed: Could not connect to CRM Service on port 8001")
    return False

def simulate_traffic(count: int = 5, parallel: int = 1, seed: int = None):
    print(f"🚀 Simulating {count} prospective students entering the system (Parallelism: {parallel})...")
    
    payloads = [generate_prospect(seed + i if seed else None) for i in range(count)]
    
    with ThreadPoolExecutor(max_workers=parallel) as executor:
        futures = []
        for i, payload in enumerate(payloads):
            futures.append(executor.submit(submit_lead, payload, i+1, count))
            
        for future in futures:
            future.result()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulate traffic to the Developer Platform.")
    parser.add_argument("--count", type=int, default=10, help="Number of leads to submit")
    parser.add_argument("--parallel", type=int, default=1, help="Number of concurrent requests")
    parser.add_argument("--seed", type=int, default=None, help="Deterministic random seed")
    
    args = parser.parse_args()
    simulate_traffic(args.count, args.parallel, args.seed)
    print("Traffic generation complete. Monitor Grafana dashboards to watch the events flow.")
