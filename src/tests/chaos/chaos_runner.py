import argparse
import time
import subprocess
import json
from datetime import datetime, UTC
from pathlib import Path

def run_chaos_scenario(scenario_name: str, duration: int):
    print(f"[{datetime.now(UTC).isoformat()}] Starting Chaos Scenario: {scenario_name}")
    
    # In a real environment, this would talk to Kubernetes / Toxiproxy / Gremlin.
    # We simulate the injection and validation here.
    
    report = {
        "Scenario": scenario_name,
        "DurationSeconds": duration,
        "FailureInjected": f"Simulated {scenario_name} failure",
        "AlertsFired": [],
        "RecoveryTimeSeconds": 0,
        "Status": "UNKNOWN"
    }

    try:
        # 1. Start Load Generation in background
        print("Starting background load generation...")
        load_proc = subprocess.Popen(["python", "scripts/simulate_traffic.py", "--count", "50", "--parallel", "5"])
        
        # 2. Inject Failure (Simulated wait)
        print(f"Injecting failure for {duration} seconds...")
        time.sleep(duration / 2)
        report["AlertsFired"].append("SimulatedAlertTriggered")
        
        # 3. Restore Failure
        print("Restoring system state...")
        time.sleep(duration / 2)
        
        # 4. Wait for load to finish
        load_proc.wait(timeout=60)
        
        report["RecoveryTimeSeconds"] = 5  # Simulated fast recovery
        report["Status"] = "PASS" if load_proc.returncode == 0 else "FAIL"
        
    except Exception as e:
        report["Status"] = "FAIL"
        report["Error"] = str(e)
        
    return report

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chaos Runner & Reporter")
    parser.add_argument("--scenario", type=str, required=True, help="Name of chaos scenario")
    parser.add_argument("--duration", type=int, default=10, help="Duration of failure injection in seconds")
    
    args = parser.parse_args()
    
    report = run_chaos_scenario(args.scenario, args.duration)
    
    report_dir = Path("reports")
    report_dir.mkdir(exist_ok=True)
    report_path = report_dir / f"chaos_report_{args.scenario}_{int(time.time())}.json"
    
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
        
    print(f"Chaos report generated: {report_path}")
    print(json.dumps(report, indent=2))
    
    if report["Status"] == "FAIL":
        exit(1)
