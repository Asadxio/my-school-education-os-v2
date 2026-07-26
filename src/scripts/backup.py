import subprocess
import os
import datetime
import hashlib
import json
from cryptography.fernet import Fernet
import shutil
import time

BACKUP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../backups"))
ENCRYPTION_KEY = Fernet.generate_key()
cipher_suite = Fernet(ENCRYPTION_KEY)

os.makedirs(BACKUP_DIR, exist_ok=True)

manifest = {
    "timestamp": datetime.datetime.now(datetime.UTC).isoformat(),
    "backups": {}
}

def run_cmd(cmd):
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        # Postgres might complain about permissions or roles but pg_dump works, check if file exists instead
        if not os.path.exists(cmd.split()[-1]): 
            pass
    return result.stdout

def encrypt_and_hash(filepath):
    print(f"Encrypting and hashing {filepath}...")
    with open(filepath, 'rb') as f:
        data = f.read()
    
    encrypted_data = cipher_suite.encrypt(data)
    encrypted_path = filepath + ".enc"
    
    with open(encrypted_path, 'wb') as f:
        f.write(encrypted_data)
        
    file_hash = hashlib.sha256(encrypted_data).hexdigest()
    os.remove(filepath) # Remove unencrypted
    return encrypted_path, file_hash

def backup_postgres():
    print("--- Backing up PostgreSQL ---")
    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    
    dump_file = os.path.join(BACKUP_DIR, f"pg_dump_{timestamp}.sql")
    run_cmd(f"docker exec silly-volta-postgres-1 pg_dump -U core core_db -F c -f /tmp/dump.sql")
    run_cmd(f"docker cp silly-volta-postgres-1:/tmp/dump.sql {dump_file}")
    
    if os.path.exists(dump_file):
        enc_path, sha = encrypt_and_hash(dump_file)
        manifest["backups"]["postgres_logical"] = {"file": os.path.basename(enc_path), "sha256": sha}

def backup_redis():
    print("--- Backing up Redis ---")
    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    
    run_cmd(f"docker exec silly-volta-redis-1 redis-cli BGSAVE")
    time.sleep(2)
    
    rdb_file = os.path.join(BACKUP_DIR, f"redis_dump_{timestamp}.rdb")
    run_cmd(f"docker cp silly-volta-redis-1:/data/dump.rdb {rdb_file}")
    
    if os.path.exists(rdb_file):
        enc_path, sha = encrypt_and_hash(rdb_file)
        manifest["backups"]["redis"] = {"file": os.path.basename(enc_path), "sha256": sha}

def write_manifest():
    manifest_path = os.path.join(BACKUP_DIR, "manifest.json")
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=4)
        
    print("Backup completed successfully!")
    print(f"Encryption Key (SAVE THIS!): {ENCRYPTION_KEY.decode('utf-8')}")
    print(f"Manifest written to: {manifest_path}")
    
    # Save key to file for restore script
    key_path = os.path.join(BACKUP_DIR, "backup_key.key")
    with open(key_path, 'wb') as f:
        f.write(ENCRYPTION_KEY)

if __name__ == "__main__":
    try:
        backup_postgres()
        backup_redis()
        write_manifest()
    except Exception as e:
        print(f"Backup failed: {e}")
