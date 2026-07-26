# Backup & Restore Manual

This guide describes how to backup and restore the PostgreSQL database and storage assets of **My School Education OS**.

## 1. Creating Backups Manually

### PostgreSQL Database Backup
To trigger an immediate backup of the production database:
```bash
docker exec -t silly-volta-postgres-1 pg_dump -U core -F c -b -v -f /var/lib/postgresql/data/backups/core_db_manual.dump core_db
```

### Storage Assets Backup
To archive all white-label logos, school documents, and uploaded assets:
```bash
tar -czvf backups/storage_backup_$(date +%F).tar.gz ./storage_data/
```

## 2. Restoring from a Backup

### PostgreSQL Database Restore
To restore the database from a dump:
1.  **Drop and Recreate Target DB**:
    ```bash
    docker exec -it silly-volta-postgres-1 psql -U core -d postgres -c "DROP DATABASE core_db;"
    docker exec -it silly-volta-postgres-1 psql -U core -d postgres -c "CREATE DATABASE core_db;"
    ```
2.  **Execute pg_restore**:
    ```bash
    docker exec -it silly-volta-postgres-1 pg_restore -U core -d core_db -v "/var/lib/postgresql/data/backups/core_db_manual.dump"
    ```
3.  **Run Alembic to Align Schema**:
    ```bash
    alembic upgrade head
    ```

## 3. Disaster Recovery Scenario
If the local server goes down completely, copy the remote S3 backup to a fresh server instance and run the restore playbook.
