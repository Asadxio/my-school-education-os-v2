import subprocess
import os
import time
import json
import hashlib
import requests
from sqlalchemy import create_engine, text

# Database configurations
DB_URL = "postgresql://core:corepassword@127.0.0.1:5433/core_db"
BACKUP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../backups"))
MANIFEST_PATH = os.path.join(BACKUP_DIR, "manifest.json")
KEY_PATH = os.path.join(BACKUP_DIR, "backup_key.key")

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"Command failed: {cmd}\nError: {result.stderr}")
    return result.stdout.strip()

def get_row_counts():
    engine = create_engine(DB_URL)
    counts = {}
    with engine.connect() as conn:
        try:
            counts["attendance_records"] = conn.execute(text("SELECT COUNT(*) FROM attendance_records")).scalar()
        except Exception:
            counts["attendance_records"] = 0
            
        try:
            counts["finance_journal_entries"] = conn.execute(text("SELECT COUNT(*) FROM finance_journal_entries")).scalar()
        except Exception:
            counts["finance_journal_entries"] = 0
            
        try:
            counts["students_enrollment"] = conn.execute(text("SELECT COUNT(*) FROM students_enrollment")).scalar()
        except Exception:
            counts["students_enrollment"] = 0
            
        try:
            alembic_version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
            counts["alembic_version"] = alembic_version
        except Exception:
            counts["alembic_version"] = None
    return counts

def run_smoke_test():
    print("Running application smoke tests...")
    # Health check
    resp = requests.get("http://localhost:8000/health")
    assert resp.status_code == 200, f"Health check failed: {resp.status_code}"
    print("Health check OK.")
    
    # Simple unauthenticated list endpoints with retry for pool reconnection
    for attempt in range(5):
        try:
            resp = requests.get("http://localhost:8000/api/v1/library/search?q=C&campus_id=campus_1")
            if resp.status_code == 200:
                break
        except Exception:
            pass
        time.sleep(2)
    assert resp.status_code == 200, f"Library search failed: {resp.status_code}"
    print("Smoke tests passed successfully!")

def seed_dummy_attendance():
    print("Seeding dummy attendance records...")
    engine = create_engine(DB_URL)
    with engine.connect() as conn:
        conn.execute(text("""
            INSERT INTO attendance_records (id, person_id, person_type, date, attendance_type, status, approval_status, tenant_id, version)
            VALUES 
            ('att_test_1', 'emp_1', 'EMPLOYEE', '2026-07-25', 'DAILY', 'PRESENT', 'APPROVED', 'default', 1),
            ('att_test_2', 'emp_2', 'EMPLOYEE', '2026-07-25', 'DAILY', 'PRESENT', 'APPROVED', 'default', 1)
            ON CONFLICT (id) DO NOTHING;
        """))
        conn.commit()

def run_drill():
    metrics = {}
    
    # 0. Seed dummy data
    seed_dummy_attendance()
    
    # 1. Capture initial counts
    print("Step 1: Capturing initial database state...")
    initial_counts = get_row_counts()
    print(f"Initial State: {initial_counts}")
    
    # 2. Execute Backup
    print("\nStep 2: Executing database and cache backup...")
    start_backup = time.time()
    # Set host port env vars for container-based execution
    os.environ["DATABASE_URL"] = DB_URL
    backup_output = run_cmd("python src/scripts/backup.py")
    backup_duration = time.time() - start_backup
    metrics["backup_duration_seconds"] = round(backup_duration, 2)
    print(f"Backup completed in {metrics['backup_duration_seconds']}s")
    
    # Get backup file sizes
    with open(MANIFEST_PATH, "r") as f:
        manifest = json.load(f)
    
    pg_file = os.path.join(BACKUP_DIR, manifest["backups"]["postgres_logical"]["file"])
    redis_file = os.path.join(BACKUP_DIR, manifest["backups"]["redis"]["file"])
    metrics["pg_backup_size_bytes"] = os.path.getsize(pg_file)
    metrics["redis_backup_size_bytes"] = os.path.getsize(redis_file)
    print(f"Postgres backup size: {metrics['pg_backup_size_bytes']} bytes")
    print(f"Redis backup size: {metrics['redis_backup_size_bytes']} bytes")
    
    # Check checksums
    with open(pg_file, "rb") as f:
        pg_hash = hashlib.sha256(f.read()).hexdigest()
    assert pg_hash == manifest["backups"]["postgres_logical"]["sha256"], "Postgres backup SHA-256 mismatch!"
    metrics["integrity_check"] = "PASS"
    print("Backup integrity verified successfully (SHA-256 match).")
    
    # 3. Simulate Failure Scenarios
    print("\nStep 3: Simulating disaster scenarios...")
    
    # Scenario A: Delete rows from attendance
    print("Simulating Scenario A: Accidental row deletion...")
    engine = create_engine(DB_URL)
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM attendance_records"))
        conn.commit()
    counts_after_delete = get_row_counts()
    print(f"State after delete: {counts_after_delete}")
    assert counts_after_delete["attendance_records"] == 0, "Failed to simulate delete failure"
    
    # Scenario B: Drop the entire database
    print("Simulating Scenario B: Database accidentally dropped...")
    run_cmd('docker exec silly-volta-postgres-1 psql -U core -d postgres -c "REVOKE CONNECT ON DATABASE core_db FROM public;"')
    run_cmd('docker exec silly-volta-postgres-1 psql -U core -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = \'core_db\' AND pid <> pg_backend_pid();"')
    run_cmd("docker exec silly-volta-postgres-1 dropdb -U core --if-exists core_db")
    
    # Scenario C: Cache loss (Flush Redis)
    print("Simulating Scenario C: Redis cache loss...")
    run_cmd("docker exec silly-volta-redis-1 redis-cli FLUSHALL")
    
    # 4. Execute Restore
    print("\nStep 4: Executing restore recovery procedures...")
    start_restore = time.time()
    restore_output = run_cmd("python src/scripts/restore.py")
    restore_duration = time.time() - start_restore
    metrics["restore_duration_seconds"] = round(restore_duration, 2)
    print(f"Restore completed in {metrics['restore_duration_seconds']}s")
    
    # 5. Recovery Validation
    print("\nStep 5: Validating recovered state...")
    recovered_counts = get_row_counts()
    print(f"Recovered State: {recovered_counts}")
    
    # Assertions
    assert recovered_counts["attendance_records"] == initial_counts["attendance_records"], "Attendance records mismatch after restore!"
    assert recovered_counts["finance_journal_entries"] == initial_counts["finance_journal_entries"], "Journal entries mismatch after restore!"
    assert recovered_counts["students_enrollment"] == initial_counts["students_enrollment"], "Students mismatch after restore!"
    assert recovered_counts["alembic_version"] == initial_counts["alembic_version"], "Alembic schema version mismatch after restore!"
    
    metrics["data_loss_rows"] = 0
    print("All database records and schema versions recovered with 0 data loss.")
    
    # Run application smoke tests post-restore
    run_smoke_test()
    metrics["smoke_test"] = "PASS"
    
    # Save final metrics
    metrics_file = os.path.join(BACKUP_DIR, "recovery_metrics.json")
    with open(metrics_file, "w") as f:
        json.dump(metrics, f, indent=4)
        
    print("\nDR DRILL COMPLETED SUCCESSFULLY!")
    print(metrics)

if __name__ == "__main__":
    run_drill()
