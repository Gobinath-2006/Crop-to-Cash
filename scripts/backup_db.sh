#!/usr/bin/env bash
set -euo pipefail

# Daily PostgreSQL backup script for Crop to Cash (no secrets logged)
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
PGHOST="${PGHOST:-localhost}"
PGPORT="${PGPORT:-5432}"
PGUSER="${PGUSER:-crop_user}"
PGDATABASE="${PGDATABASE:-crop_to_cash}"

mkdir -p "$BACKUP_DIR"

TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP_FILE="${BACKUP_DIR}/crop_to_cash_${TIMESTAMP}.dump"

echo "[backup] Starting pg_dump to ${BACKUP_FILE}..."
pg_dump \
  --host="$PGHOST" \
  --port="$PGPORT" \
  --username="$PGUSER" \
  --dbname="$PGDATABASE" \
  --format=custom \
  --compress=9 \
  --no-owner \
  --no-privileges \
  --file="$BACKUP_FILE"

chmod 600 "$BACKUP_FILE"
echo "[backup] Backup complete: ${BACKUP_FILE} ($(du -h "$BACKUP_FILE" | cut -f1))"

# Prune backups older than RETENTION_DAYS
find "$BACKUP_DIR" -name "crop_to_cash_*.dump" -type f -mtime +"$RETENTION_DAYS" -delete
echo "[backup] Retention policy applied (${RETENTION_DAYS} days)."
