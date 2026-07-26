import sqlite3
conn = sqlite3.connect('platform.db')
conn.execute("UPDATE alembic_version SET version_num = '61688f425b86'")
conn.commit()
print("Updated alembic_version version_num to:", conn.execute("SELECT * FROM alembic_version").fetchall())
conn.close()
