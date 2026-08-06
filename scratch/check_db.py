import sqlite3

def main():
    conn = sqlite3.connect('platform_phase2.db')
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cur.fetchall()]
    print(f"Total tables: {len(tables)}")
    
    for table in tables:
        try:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            cnt = cur.fetchone()[0]
            if cnt > 0:
                print(f"Table '{table}': {cnt} rows")
        except Exception as e:
            pass
            
    conn.close()

if __name__ == '__main__':
    main()
