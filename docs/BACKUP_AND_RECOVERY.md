# Crop to Cash — Backup and Recovery Guide

## 1. Automated Daily Backup

Use `scripts/backup_db.sh` (custom-compressed `pg_dump`, chmod `600`, zero secrets logged):

```bash
PGHOST=localhost PGPORT=5432 PGUSER=crop_user PGDATABASE=crop_to_cash \
  BACKUP_DIR=./backups RETENTION_DAYS=14 ./scripts/backup_db.sh
```

Backups are stored in `./backups/crop_to_cash_<UTC_TIMESTAMP>.dump` and pruned automatically after `RETENTION_DAYS` (default 14 days). Never store `.env` or API secrets inside backup archives or logs.

## 2. Restoring from Backup

```bash
PGHOST=localhost PGPORT=5432 PGUSER=crop_user PGDATABASE=crop_to_cash \
  ./scripts/restore_db.sh ./backups/crop_to_cash_20261211T000000Z.dump
```

The script verifies archive integrity with `pg_restore --list` before cleaning and restoring objects.

## 3. Verifying Restored Data

After restore, run:
```sql
SELECT count(*) FROM users;
SELECT count(*) FROM raw_material_listings;
SELECT count(*) FROM production_batches;
SELECT count(*) FROM customer_orders;
```
And verify API health at `GET /health` and `GET /api/v1/analytics/impact`.
