import subprocess
import os
import json
import shutil
import sys
from cryptography.fernet import Fernet
import time

BACKUP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../backups"))
KEY_PATH = os.path.join(BACKUP_DIR, "backup_key.key")
MANIFEST_PATH = os.path.join(BACKUP_DIR, "manifest.json")

def load_key():
    if not os.path.exists(KEY_PATH):
        raise Exception("Backup key not found!")
    with open(KEY_PATH, 'rb') as f:
        return f.read()

def decrypt_file(filepath, key):
    cipher_suite = Fernet(key)
    with open(filepath, 'rb') as f:
        encrypted_data = f.read()
    decrypted_data = cipher_suite.decrypt(encrypted_data)
    
    decrypted_path = filepath.replace(".enc", "")
    with open(decrypted_path, 'wb') as f:
        f.write(decrypted_data)
    return decrypted_path

def run_cmd(cmd):
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        raise Exception(f"Command failed: {cmd}")
    return result.stdout

def restore_postgres(manifest, key):
    print("--- Restoring PostgreSQL ---")
    pg_backup_file = os.path.join(BACKUP_DIR, manifest["backups"]["postgres_logical"]["file"])
    decrypted_sql = decrypt_file(pg_backup_file, key)
    
    # Copy into container
    run_cmd(f"docker cp {decrypted_sql} silly-volta-postgres-1:/tmp/restore.sql")
    
    # Check if database exists first to avoid erroring if database was already dropped
    db_exists_cmd = "docker exec silly-volta-postgres-1 psql -U core -d postgres -t -c \"SELECT 1 FROM pg_database WHERE datname = 'core_db';\""
    db_exists = run_cmd(db_exists_cmd).strip()
    
    if db_exists == "1":
        # Drop and recreate database to ensure clean restore (terminating active sessions first)
        run_cmd('docker exec silly-volta-postgres-1 psql -U core -d postgres -c "REVOKE CONNECT ON DATABASE core_db FROM public;"')
        run_cmd('docker exec silly-volta-postgres-1 psql -U core -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = \'core_db\' AND pid <> pg_backend_pid();"')
        
    run_cmd("docker exec silly-volta-postgres-1 dropdb -U core --if-exists core_db")
    run_cmd("docker exec silly-volta-postgres-1 createdb -U core core_db")
    
    if db_exists == "1":
        run_cmd('docker exec silly-volta-postgres-1 psql -U core -d postgres -c "GRANT CONNECT ON DATABASE core_db TO public;"')
    
    # Restore using pg_restore
    run_cmd("docker exec silly-volta-postgres-1 pg_restore -U core -d core_db -1 /tmp/restore.sql")
    print("PostgreSQL restored successfully.")
    
def restore_redis(manifest, key):
    print("--- Restoring Redis ---")
    redis_backup_file = os.path.join(BACKUP_DIR, manifest["backups"]["redis"]["file"])
    decrypted_rdb = decrypt_file(redis_backup_file, key)
    
    # Stop redis, replace dump.rdb, restart
    run_cmd("docker compose stop redis")
    run_cmd(f"docker cp {decrypted_rdb} silly-volta-redis-1:/data/dump.rdb")
    run_cmd("docker compose start redis")
    print("Redis restored successfully.")

if __name__ == "__main__":
    try:
        key = load_key()
        with open(MANIFEST_PATH, 'r') as f:
            manifest = json.load(f)
            
        restore_postgres(manifest, key)
        restore_redis(manifest, key)
        print("ALL RESTORES COMPLETED SUCCESSFULLY.")
    except Exception as e:
        print(f"Restore failed: {e}")
        sys.exit(1)
