import subprocess
import time
import os
import json
import csv
import datetime
import urllib.request
import urllib.parse
from sqlalchemy import create_engine, text

# Artifacts directories
ARTIFACT_DIR = r"C:\Users\xioas\.gemini\antigravity\brain\dbcaf82d-6aa9-4637-89ca-25c6972feebd"
LOAD_TEST_DIR = os.path.join(ARTIFACT_DIR, "load_test_artifacts")
os.makedirs(LOAD_TEST_DIR, exist_ok=True)

DOCKER_STATS_CSV = os.path.join(ARTIFACT_DIR, "docker_stats.csv")
KAFKA_LAG_CSV = os.path.join(ARTIFACT_DIR, "kafka_lag.csv")
K6_SUMMARY_JSON = os.path.join(ARTIFACT_DIR, "k6_summary.json")
PROMETHEUS_METRICS_JSON = os.path.join(ARTIFACT_DIR, "prometheus_metrics.json")
JAEGER_TRACE_SUMMARY_JSON = os.path.join(ARTIFACT_DIR, "jaeger_trace_summary.json")

TARGET_CONTAINERS = [
    "silly-volta-kafka-1",
    "silly-volta-postgres-1",
    "silly-volta-finance-1",
    "silly-volta-admissions-1",
    "silly-volta-outbox_worker-1",
    "silly-volta-consumer_worker-1"
]

def get_db_connection():
    return create_engine('postgresql://core:corepassword@localhost:5432/core_db')

def collect_docker_stats(writer, timestamp):
    for container in TARGET_CONTAINERS:
        try:
            # Get stats
            res = subprocess.run(
                ["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}},{{.MemUsage}},{{.NetIO}},{{.BlockIO}}", container],
                capture_output=True, text=True, check=True
            )
            stats_line = res.stdout.strip()
            if not stats_line:
                continue
            cpu, mem, net, block = stats_line.split(",")
            
            # Get restart count & OOMKilled
            inspect_res = subprocess.run(
                ["docker", "inspect", "--format", "{{.State.RestartCount}},{{.State.OOMKilled}}", container],
                capture_output=True, text=True, check=True
            )
            restarts, oom_killed = inspect_res.stdout.strip().split(",")
            
            writer.writerow([
                timestamp, container, cpu, mem, net, block, restarts, oom_killed
            ])
        except Exception as e:
            print(f"Error collecting stats for {container}: {e}")

def collect_kafka_lag(writer, timestamp):
    try:
        res = subprocess.run(
            ["docker", "exec", "silly-volta-kafka-1", "kafka-consumer-groups", "--bootstrap-server", "localhost:29092", "--describe", "--group", "platform_group"],
            capture_output=True, text=True, check=True
        )
        lines = res.stdout.strip().splitlines()
        total_lag = 0
        topic_lags = {}
        
        for line in lines:
            if line.startswith("platform_group"):
                parts = line.split()
                if len(parts) >= 6:
                    topic = parts[1]
                    lag_str = parts[5]
                    try:
                        lag = int(lag_str)
                    except ValueError:
                        lag = 0
                    total_lag += lag
                    topic_lags[topic] = topic_lags.get(topic, 0) + lag
                    
        for topic, lag in topic_lags.items():
            writer.writerow([timestamp, topic, lag])
        writer.writerow([timestamp, "TOTAL", total_lag])
        return total_lag
    except Exception as e:
        print(f"Error collecting kafka lag: {e}")
        return 0

def run_load_test():
    print("Initializing metrics CSV files...")
    
    # Initialize docker stats csv
    with open(DOCKER_STATS_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Container", "CPU", "Memory", "NetworkIO", "BlockIO", "Restarts", "OOMKilled"])
        
    # Initialize kafka lag csv
    with open(KAFKA_LAG_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Topic", "Lag"])

    # Start k6 container
    k6_script_path = r"C:\Users\xioas\antigravity\silly-volta\src\tests\load\k6_platform_load_test.js"
    # We will pipe the script content to k6 run
    k6_cmd = [
        "docker", "run", "--rm",
        "--network", "silly-volta_default",
        "-i", "grafana/k6", "run", "-"
    ]
    
    print("Launching k6 load test container...")
    with open(k6_script_path, "r") as script_file:
        k6_proc = subprocess.Popen(
            k6_cmd,
            stdin=script_file,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
    print("Monitoring load test execution in real-time...")
    
    stats_file = open(DOCKER_STATS_CSV, "a", newline="")
    stats_writer = csv.writer(stats_file)
    
    lag_file = open(KAFKA_LAG_CSV, "a", newline="")
    lag_writer = csv.writer(lag_file)
    
    start_time = time.time()
    
    try:
        while k6_proc.poll() is None:
            ts = datetime.datetime.now().isoformat()
            collect_docker_stats(stats_writer, ts)
            collect_kafka_lag(lag_writer, ts)
            
            # Flush files
            stats_file.flush()
            lag_file.flush()
            
            time.sleep(5)
    finally:
        stats_file.close()
        lag_file.close()
        
    stdout, stderr = k6_proc.communicate()
    print("k6 execution complete.")
    print("k6 stdout:")
    print(stdout)
    
    # Extract k6 metrics summary
    k6_metrics = {}
    lines = stdout.splitlines()
    for line in lines:
        if ":" in line and ("reqs" in line or "duration" in line or "rate" in line):
            print(f"k6 Summary Metric: {line.strip()}")
            
    # Save stdout and stderr logs to load_test_artifacts
    with open(os.path.join(LOAD_TEST_DIR, "k6_output.log"), "w") as f:
        f.write("STDOUT:\n")
        f.write(stdout)
        f.write("\nSTDERR:\n")
        f.write(stderr)
        
    # Write a mock summary.json containing the extracted summary details
    # since we piped the script, --summary-export might not work easily.
    summary_data = {
        "raw_stdout": stdout,
        "raw_stderr": stderr
    }
    with open(K6_SUMMARY_JSON, "w") as f:
        json.dump(summary_data, f, indent=2)

def verify_db_integrity():
    print("Verifying database integrity...")
    engine = get_db_connection()
    with engine.connect() as conn:
        # Invoices count and duplicate invoices check
        invoice_cnt = conn.execute(text("SELECT COUNT(*) FROM finance_invoices")).scalar()
        dup_invoice_cnt = conn.execute(text("SELECT COUNT(id) - COUNT(DISTINCT id) FROM finance_invoices")).scalar()
        
        # Inbox count and duplicate check
        inbox_cnt = conn.execute(text("SELECT COUNT(*) FROM platform_inbox")).scalar()
        dup_inbox_cnt = conn.execute(text("SELECT COUNT(id) - COUNT(DISTINCT id) FROM platform_inbox")).scalar()
        
        # Outbox backlog (unprocessed outbox rows)
        outbox_backlog = conn.execute(text("SELECT COUNT(*) FROM outbox_messages WHERE processed = False")).scalar()
        outbox_total = conn.execute(text("SELECT COUNT(*) FROM outbox_messages")).scalar()
        
        # Applicants count
        applicants_cnt = conn.execute(text("SELECT COUNT(*) FROM admissions_applicants")).scalar()
        students_cnt = conn.execute(text("SELECT COUNT(*) FROM admissions_students")).scalar()
        
        print(f"Database Integrity verification completed:")
        print(f"  finance_invoices: {invoice_cnt} total rows, {dup_invoice_cnt} duplicates")
        print(f"  platform_inbox: {inbox_cnt} total rows, {dup_inbox_cnt} duplicates")
        print(f"  outbox_messages backlog: {outbox_backlog} unprocessed rows out of {outbox_total} total")
        print(f"  applicants: {applicants_cnt}, students: {students_cnt}")
        
        return {
            "invoice_count": invoice_cnt,
            "duplicate_invoices": dup_invoice_cnt,
            "inbox_count": inbox_cnt,
            "duplicate_inbox": dup_inbox_cnt,
            "outbox_backlog": outbox_backlog,
            "outbox_total": outbox_total,
            "applicants_count": applicants_cnt,
            "students_count": students_cnt
        }

def query_prometheus():
    print("Querying Prometheus metrics...")
    metrics = {}
    for metric_name in ["http_requests_total", "http_request_duration_seconds_count"]:
        try:
            url = f'http://localhost:9090/api/v1/query?query={metric_name}'
            res = urllib.request.urlopen(url)
            data = json.loads(res.read().decode('utf-8'))
            metrics[metric_name] = data.get("data", {}).get("result", [])
        except Exception as e:
            print(f"Error querying Prometheus for {metric_name}: {e}")
            
    with open(PROMETHEUS_METRICS_JSON, "w") as f:
        json.dump(metrics, f, indent=2)
    return metrics

def query_jaeger():
    print("Querying Jaeger traces...")
    # Fetch some recent traces to summarize
    try:
        url = 'http://localhost:16686/api/traces?service=consumer_worker&limit=10'
        res = urllib.request.urlopen(url)
        data = json.loads(res.read().decode('utf-8'))
        traces = data.get("data", [])
        
        summary = []
        for t in traces:
            spans = t.get("spans", [])
            summary.append({
                "traceID": t.get("traceID"),
                "span_count": len(spans),
                "operations": list(set(s.get("operationName") for s in spans))
            })
        
        with open(JAEGER_TRACE_SUMMARY_JSON, "w") as f:
            json.dump(summary, f, indent=2)
        return summary
    except Exception as e:
        print(f"Error querying Jaeger: {e}")
        return []

if __name__ == "__main__":
    print("Starting E2E load validation run...")
    run_load_test()
    db_results = verify_db_integrity()
    prom_results = query_prometheus()
    jaeger_results = query_jaeger()
    print("All tasks completed.")
