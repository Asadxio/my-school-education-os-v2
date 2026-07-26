from sqlalchemy import create_engine, text
import os

engine = create_engine(os.getenv('DATABASE_URL'))
with engine.connect() as conn:
    print('default_consumer:', conn.execute(text("SELECT COUNT(*) FROM platform_inbox WHERE consumer = 'default'")).scalar())
    print('admissions_consumer:', conn.execute(text("SELECT COUNT(*) FROM platform_inbox WHERE consumer = 'admissions'")).scalar())
    print('finance_consumer:', conn.execute(text("SELECT COUNT(*) FROM platform_inbox WHERE consumer = 'finance'")).scalar())
    print('AdmissionsEventConsumer:', conn.execute(text("SELECT COUNT(*) FROM platform_inbox WHERE consumer = 'AdmissionsEventConsumer'")).scalar())
    print('FinanceEventConsumer:', conn.execute(text("SELECT COUNT(*) FROM platform_inbox WHERE consumer = 'FinanceEventConsumer'")).scalar())
    print('total_inbox:', conn.execute(text("SELECT COUNT(*) FROM platform_inbox")).scalar())
    print('total_invoices:', conn.execute(text("SELECT COUNT(*) FROM finance_invoices")).scalar())
    print('dup_invoices:', conn.execute(text("SELECT COUNT(id) - COUNT(DISTINCT id) FROM finance_invoices")).scalar())
    print('dup_inbox:', conn.execute(text("SELECT COUNT(id) - COUNT(DISTINCT id) FROM platform_inbox")).scalar())
    print('outbox_backlog:', conn.execute(text("SELECT COUNT(*) FROM outbox_messages WHERE processed = False")).scalar())
    print('students:', conn.execute(text("SELECT COUNT(*) FROM admissions_students")).scalar())
