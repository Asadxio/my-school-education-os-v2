import psycopg2
import subprocess
import os

db_url = 'postgresql://core:corepassword@localhost:5433/core_db'

def recreate_schema():
    print("Recreating public schema in PostgreSQL...")
    conn = psycopg2.connect(db_url)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("DROP SCHEMA public CASCADE")
    cur.execute("CREATE SCHEMA public")
    cur.execute("GRANT ALL ON SCHEMA public TO core")
    cur.execute("GRANT ALL ON SCHEMA public TO public")
    conn.close()
    print("Schema recreated successfully!")

def run_migrations():
    print("Running alembic migrations on PostgreSQL...")
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    res = subprocess.run(["python", "-m", "alembic", "upgrade", "head"], capture_output=True, text=True, env=env)
    print("Stdout:", res.stdout)
    print("Stderr:", res.stderr)
    if res.returncode != 0:
        raise Exception("Alembic migrations failed!")

def seed_data():
    print("Running seed_all_data.py on PostgreSQL...")
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    res = subprocess.run(["python", "src/scripts/seed_all_data.py"], capture_output=True, text=True, env=env)
    print("Stdout:", res.stdout)
    print("Stderr:", res.stderr)
    if res.returncode != 0:
        raise Exception("Seeding failed!")

if __name__ == "__main__":
    recreate_schema()
    run_migrations()
    seed_data()
    print("PostgreSQL migration and seeding completed successfully!")
