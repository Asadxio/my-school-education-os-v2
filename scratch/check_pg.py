import psycopg2
import sys

def try_postgres():
    passwords = ["", "postgres", "admin", "password", "root"]
    for pw in passwords:
        try:
            conn = psycopg2.connect(
                dbname="postgres",
                user="postgres",
                password=pw,
                host="127.0.0.1",
                port=5432
            )
            print(f"Connected to Postgres on 5432 using password: '{pw}'")
            cur = conn.cursor()
            cur.execute("SELECT datname FROM pg_database")
            dbs = [d[0] for d in cur.fetchall()]
            print(f"Databases: {dbs}")
            conn.close()
            return
        except Exception as e:
            print(f"Failed with password '{pw}': {e}")

def main():
    try_postgres()

if __name__ == '__main__':
    main()
