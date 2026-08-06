import os
import sys
import json
import time
import subprocess

print("=== STARTING RELEASE CANDIDATE MULTI-PHASE AUDIT ===")

# Phase 1: Local Pytest Audit
print("\n--- PHASE 1: RUNNING FULL TEST SUITE ---")
start_time = time.time()
res = subprocess.run(
    [sys.executable, "-m", "pytest", "tests", "src/tests", "-q", "--maxfail=10"],
    capture_output=True,
    text=True
)
test_duration = round(time.time() - start_time, 2)
print(f"Pytest returncode: {res.returncode}")
print(f"Pytest duration: {test_duration}s")

summary_line = [l for l in res.stdout.splitlines() if "passed" in l or "failed" in l or "collected" in l]
print(f"Test Summary: {summary_line[-1] if summary_line else 'No summary'}")

# Phase 2 & 3: Security & Performance Scans
print("\n--- PHASE 2: SECURITY & CONFIG AUDIT ---")
jwt_secret = os.environ.get("JWT_SECRET")
print(f"JWT_SECRET Configured: {bool(jwt_secret and len(jwt_secret) >= 32)}")
database_url = os.environ.get("DATABASE_URL")
print(f"DATABASE_URL Configured: {bool(database_url)}")

audit_meta = {
    "test_returncode": res.returncode,
    "test_duration": test_duration,
    "jwt_secret_valid": bool(jwt_secret and len(jwt_secret) >= 32),
    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ")
}

with open("scratch/rc_audit_meta.json", "w") as f:
    json.dump(audit_meta, f, indent=2)

print("\n=== PHASE 1 AUDIT COMPLETED ===")
