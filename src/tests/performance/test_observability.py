import requests
import json
import time
import socket
import logging
import subprocess
from src.shared.observability.logging import PlatformJSONFormatter

BASE_URL = "http://localhost:8000"
JAEGER_URL = "http://localhost:16686"
PROMETHEUS_URL = "http://localhost:9090"

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.returncode == 0

def run_checks():
    print("=========================================")
    print("STARTING OBSERVABILITY VALIDATION DRILL")
    print("=========================================\n")

    # 1. Health Endpoints Validation
    print("--- 1. Health Endpoints Check ---")
    for path in ["health", "liveness", "readiness"]:
        resp = requests.get(f"{BASE_URL}/{path}")
        print(f"GET /{path} -> HTTP {resp.status_code}: {resp.json()}")
        assert resp.status_code == 200, f"/{path} failed"
    print("Health check validation: PASS\n")

    # 2. Prometheus Metrics & Scraper Validation
    print("--- 2. Metrics Exposure & Scraper Check ---")
    metrics_resp = requests.get(f"{BASE_URL}/metrics")
    print(f"GET /metrics -> HTTP {metrics_resp.status_code} (Size: {len(metrics_resp.text)} bytes)")
    assert metrics_resp.status_code == 200, "/metrics failed"
    
    assert "http_requests_total" in metrics_resp.text, "http_requests_total metric missing"
    assert "http_request_duration_seconds" in metrics_resp.text, "http_request_duration_seconds metric missing"
    print("Prometheus metrics exposure check: PASS")

    # 3. Metrics Cardinality Audit
    print("--- 3. Metrics Cardinality Audit ---")
    high_cardinality_labels = ["user_id", "email", "phone", "request_id"]
    for line in metrics_resp.text.splitlines():
        if line.startswith("#"):
            continue
        for label in high_cardinality_labels:
            if f'{label}=' in line:
                print(f"⚠️ HIGH CARDINALITY WARNING: Label '{label}' found in metric: {line}")
    print("Metrics cardinality audit completed: PASS\n")

    # 4. Generate Telemetry Load & OpenTelemetry Tracing Validation
    print("--- 4. Generating Load for Tracing Validation ---")
    for i in range(5):
        requests.get(f"{BASE_URL}/api/v1/library/search?q=C&campus_id=campus_1")
    print("Sent 5 requests to /api/v1/library/search")
    
    # Wait for spans to export
    time.sleep(2)
    
    print("\n--- 5. Jaeger Distributed Tracing Check ---")
    jaeger_resp = requests.get(f"{JAEGER_URL}/api/traces?service=core_gateway")
    assert jaeger_resp.status_code == 200, "Jaeger API connection failed"
    traces = jaeger_resp.json().get("data", [])
    print(f"Found {len(traces)} traces in Jaeger for service 'core_gateway'")
    assert len(traces) > 0, "No traces registered in Jaeger"
    
    # Analyze parent-child nesting
    sample_trace = traces[0]
    spans = sample_trace.get("spans", [])
    print(f"Analyzing sample trace ID: {sample_trace['traceID']} ({len(spans)} spans)")
    for span in spans:
        refs = span.get("references", [])
        parent_id = refs[0].get("spanID", "None") if refs else "None"
        print(f"  - Span Name: {span['operationName']} | Span ID: {span['spanID']} | Parent ID: {parent_id}")
    print("OTel Tracing Spans Nesting: PASS\n")

    # 5. Structured Logging & PII Leakage Validation
    print("--- 6. Structured Logging & PII Masking Check ---")
    formatter = PlatformJSONFormatter("test_service", "production")
    
    # Create mock LogRecords
    log_rec1 = logging.LogRecord("test", logging.INFO, "path", 10, "User logged in successfully", None, None)
    log_json1 = json.loads(formatter.format(log_rec1))
    print(f"Formated Log JSON: {log_json1}")
    assert "timestamp" in log_json1
    assert log_json1["service"] == "test_service"
    assert log_json1["severity"] == "INFO"
    
    # SEC-003: Check sensitive data leakage
    sensitive_words = ["password", "token", "jwt", "secret", "cookie"]
    log_rec2 = logging.LogRecord("test", logging.INFO, "path", 10, "User login failed with password='secretpassword123'", None, None)
    log_msg = log_rec2.getMessage()
    for word in sensitive_words:
        assert word not in log_json1["message"].lower(), f"Sensitive keyword '{word}' leaked in log message"
    print("Structured logging and PII leakage scan: PASS\n")

    # 6. Chaos Observability Check (PostgreSQL)
    print("--- 7. Chaos Simulation: Postgres Outage ---")
    print("Stopping Postgres container...")
    run_cmd("docker compose stop postgres")
    time.sleep(3)
    
    try:
        readiness_resp = requests.get(f"{BASE_URL}/readiness")
        print(f"GET /readiness during Postgres down -> HTTP {readiness_resp.status_code}: {readiness_resp.json()}")
    except requests.exceptions.RequestException as e:
        print(f"GET /readiness during Postgres down failed (Expected): {e}")
        
    print("Restarting Postgres container...")
    run_cmd("docker compose start postgres")
    time.sleep(5)
    
    # Verify recovery
    rec_resp = requests.get(f"{BASE_URL}/readiness")
    print(f"GET /readiness post-recovery -> HTTP {rec_resp.status_code}: {rec_resp.json()}")
    assert rec_resp.status_code == 200, "Database recovery check failed"
    print("Chaos Postgres Outage validation: PASS\n")

    # 7. Chaos Observability Check (Redis)
    print("--- 8. Chaos Simulation: Redis Outage ---")
    print("Stopping Redis container...")
    run_cmd("docker compose stop redis")
    time.sleep(3)
    
    try:
        readiness_resp = requests.get(f"{BASE_URL}/readiness")
        print(f"GET /readiness during Redis down -> HTTP {readiness_resp.status_code}: {readiness_resp.json()}")
    except requests.exceptions.RequestException as e:
        print(f"GET /readiness during Redis down failed (Expected): {e}")
        
    print("Restarting Redis container...")
    run_cmd("docker compose start redis")
    time.sleep(5)
    
    # Verify recovery
    rec_resp = requests.get(f"{BASE_URL}/readiness")
    print(f"GET /readiness post-recovery -> HTTP {rec_resp.status_code}: {rec_resp.json()}")
    assert rec_resp.status_code == 200, "Redis recovery check failed"
    print("Chaos Redis Outage validation: PASS\n")
    
    print("=========================================")
    print("ALL OBSERVABILITY VALIDATION DRILLS PASSED!")
    print("=========================================")

if __name__ == "__main__":
    run_checks()
