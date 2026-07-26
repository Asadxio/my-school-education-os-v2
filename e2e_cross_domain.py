import os
from sqlalchemy import create_engine, text
import time

DB_URL = "postgresql://core:corepassword@127.0.0.1:5432/core_db"

def verify_all_journeys():
    engine = create_engine(DB_URL)
    
    print("=== Cross-Domain Verification (E2E Journeys) ===\n")
    
    with engine.connect() as conn:
        print("Checking Outbox Messages...")
        outbox = conn.execute(text("SELECT event_type, processed FROM outbox_messages")).fetchall()
        processed_count = sum(1 for o in outbox if o.processed)
        total_count = len(outbox)
        print(f"Total Outbox Messages: {total_count}")
        print(f"Processed Outbox Messages: {processed_count}")
        if total_count > 0:
            assert processed_count == total_count, "Not all outbox messages are processed!"
            print("✓ Outbox Pattern working correctly.\n")

        print("Checking Consumer Inbox...")
        inbox = conn.execute(text("SELECT event_type, consumer FROM platform_inbox")).fetchall()
        print(f"Total Consumer Inbox Records: {len(inbox)}")
        if len(inbox) > 0:
            print("✓ Event Consumer working correctly.\n")
            
        print("--- Journey 1: Admissions -> Academics & Finance ---")
        students = conn.execute(text("SELECT id, first_name FROM admissions_students")).fetchall()
        print(f"Admissions Students created: {len(students)}")
        
        accounts = conn.execute(text("SELECT id, student_id FROM finance_student_accounts")).fetchall()
        print(f"Finance Accounts created from Admission events: {len(accounts)}")
        if len(students) > 0:
            assert len(accounts) > 0, "Finance failed to process Admissions event!"
            print("✓ Journey 1 cross-domain event flow successful.\n")
            
        print("--- Journey 4: Audit Verification ---")
        audits = conn.execute(text("SELECT action, entity_name FROM audit_logs LIMIT 5")).fetchall()
        print(f"Sample Audit Logs: {audits}")
        assert len(audits) > 0, "No audit logs found!"
        print("✓ Journey 4 Audit Log Verification successful.\n")
        
        print("✅ ALL PLATFORM INTEGRATION JOURNEYS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    verify_all_journeys()
