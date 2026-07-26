import os
import httpx

WORKSPACE_DIR = os.getcwd()
BRAIN_DIR = r"C:\Users\xioas\.gemini\antigravity\brain\dbcaf82d-6aa9-4637-89ca-25c6972feebd"

REQUIRED_DOCS = [
    "DEPLOYMENT_GUIDE.md",
    "Administrator_Handbook.md",
    "USER_MANUAL.md",
    "API_DOCUMENTATION.md",
    "DISASTER_RECOVERY_RUNBOOK.md",
    "INCIDENT_RESPONSE.md",
    "OPERATIONS_MANUAL.md",
    "ARCHITECTURE_DIAGRAMS.md",
    "SUPPORT_PLAYBOOKS.md"
]

def run_ops_docs_checks():
    print("=========================================")
    print("STARTING PV-8 DOCUMENTATION & OPERATIONS AUDIT")
    print("=========================================\n")

    # 1. Verify existence of all required documentation files
    print("--- 1. Documentation Files Existence Check ---")
    missing_docs = []
    for doc in REQUIRED_DOCS:
        path = os.path.join(BRAIN_DIR, doc)
        if os.path.exists(path):
            print(f"  - {doc}: PASS")
        else:
            print(f"  - {doc}: FAIL (Missing)")
            missing_docs.append(doc)
            
    if not missing_docs:
        print("\n  - All required documentation files are present.")
    else:
        print(f"\n  - WARNING: {len(missing_docs)} files are missing.")

    # 2. Verify all API and dependency status endpoints are live
    print("\n--- 2. Production Health and Readiness Validation ---")
    health_urls = {
        "Gateway / Health": "http://127.0.0.1:8000/health",
        "Gateway / Readiness": "http://127.0.0.1:8000/readiness",
        "Gateway / Liveness": "http://127.0.0.1:8000/liveness"
    }
    
    for name, url in health_urls.items():
        try:
            response = httpx.get(url, timeout=10.0)
            if response.status_code == 200:
                print(f"  - {name}: PASS (HTTP 200)")
            elif response.status_code == 503:
                print(f"  - {name}: WARNING/FAIL (HTTP 503 - Service Down)")
                print(response.json())
            else:
                print(f"  - {name}: WARNING/FAIL (HTTP {response.status_code})")
        except Exception as e:
            print(f"  - {name}: FAIL (Unreachable - {type(e).__name__})")

    print("\n=========================================")
    print("PV-8 AUDIT COMPLETE")
    print("=========================================")

if __name__ == "__main__":
    run_ops_docs_checks()
