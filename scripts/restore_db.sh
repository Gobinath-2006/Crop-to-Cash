#!/usr/bin/env bash
set -euo pipefail

# Restore PostgreSQL database from a pg_dump custom-format archive
if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <path-to-backup.dump>"
  exit 1
fi

BACKUP_FILE="$1"
if [ ! -f "$BACKUP_FILE" ]; then
  echo "[restore] Error: Backup file not found: $BACKUP_FILE"
  exit 1
fi

PGHOST="${PGHOST:-localhost}"
PGPORT="${PGPORT:-5432}"
PGUSER="${PGUSER:-crop_user}"
PGDATABASE="${PGDATABASE:-crop_to_cash}"

echo "[restore] Verifying archive integrity..."
pg_restore --list "$BACKUP_FILE" >/dev/null

echo "[restore] Restoring into ${PGDATABASE} on ${PGHOST}:${PGPORT}..."
pg_restore \
  --host="$PGHOST" \
  --port="$PGPORT" \
  --username="$PGUSER" \
  --dbname="$PGDATABASE" \
  --clean \
  --if-exists \
  --no-owner \
  --no-privileges \
  "$BACKUP_FILE"

echo "[restore] Restore complete. Run verification queries against users/raw_material_listings/customer_orders."
