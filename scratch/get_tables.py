import sqlite3
conn = sqlite3.connect('platform.db')
tables = [t[0] for t in conn.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()]
print("Tables in SQLite:")
for t in sorted(tables):
    print(f"- {t}")
