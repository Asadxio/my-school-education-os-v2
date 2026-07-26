from sqlalchemy import create_engine, text
import os

engine = create_engine(os.getenv('DATABASE_URL'))
with engine.connect() as conn:
    event_id = conn.execute(text("SELECT id FROM platform_inbox WHERE consumer = 'FinanceEventConsumer' LIMIT 1")).scalar()
    print("Sample Event ID:", event_id)
    rows = conn.execute(text(f"SELECT id, consumer FROM platform_inbox WHERE id = '{event_id}'")).fetchall()
    print("Query Results:")
    for r in rows:
        print(r)
