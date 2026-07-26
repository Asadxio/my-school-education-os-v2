import requests
import time
from sqlalchemy import create_engine, text

DB_URL = "postgresql://core:corepassword@postgres:5432/core_db"

SERVICES = {
    "academics": "http://api_gateway/api/v1/academics/health",
    "admissions": "http://api_gateway/api/v1/admissions/health",
    "attendance": "http://api_gateway/api/v1/attendance/health",
    "crm": "http://api_gateway/api/v1/crm/health",
    "finance": "http://api_gateway/api/v1/finance/health",
    "hr": "http://api_gateway/api/v1/hr/health",
    "library": "http://api_gateway/api/v1/library/health"
}

def check_infrastructure():
    print("=== PHASE 2: INFRASTRUCTURE VALIDATION ===")
    all_healthy = True
    
    # Wait for services to be up (give it up to 30s)
    print("Waiting 15 seconds for application gateways to route traffic...")
    time.sleep(15)
    
    for name, url in SERVICES.items():
        try:
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                print(f"[PASS] {name} is healthy")
            else:
                print(f"[FAIL] {name} returned status code {resp.status_code}")
                all_healthy = False
        except Exception as e:
            print(f"[FAIL] {name} failed to respond: {e}")
            all_healthy = False
            
    return all_healthy

def check_database():
    print("\n=== PHASE 3: DATABASE VALIDATION ===")
    try:
        engine = create_engine(DB_URL)
        with engine.connect() as conn:
            tables = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema='public'
            """)).fetchall()
            
            table_names = [t[0] for t in tables]
            print(f"Total tables auto-created: {len(table_names)}")
            
            required_tables = [
                'academics_courses', 'admissions_applicants', 'attendance_records',
                'crm_leads', 'finance_invoices', 'hr_employees', 'library_books',
                'outbox_messages', 'platform_inbox', 'audit_logs', 'alembic_version'
            ]
            
            missing = [t for t in required_tables if t not in table_names]
            if missing:
                print(f"[FAIL] Missing tables: {missing}")
                return False
            else:
                print("[PASS] All required core tables and Alembic metadata present.")
                
            # Check if outbox is empty (fresh environment)
            outbox_count = conn.execute(text("SELECT count(*) FROM outbox_messages")).scalar()
            print(f"[INFO] Initial outbox count: {outbox_count}")
            
            return True
    except Exception as e:
        print(f"[FAIL] Database connection or query failed: {e}")
        return False

if __name__ == "__main__":
    infra_ok = check_infrastructure()
    db_ok = check_database()
    
    if infra_ok and db_ok:
        print("\n=> CLEAN DEPLOYMENT FULLY OPERATIONAL (PASS)")
    else:
        print("\n=> CLEAN DEPLOYMENT FAILED (FAIL)")
        exit(1)
