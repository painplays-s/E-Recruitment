#!/bin/sh
# Daily backup of database + uploads. Cron:  0 2 * * * /opt/recruitment/deploy/backup.sh
DATA=${DATA_DIR:-/var/lib/recruitment}; OUT=${BACKUP_DIR:-/var/backups/recruitment}; D=$(date +%F)
mkdir -p "$OUT/$D"
python3 -c "import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d)" "$DATA/portal.db" "$OUT/$D/portal.db"
tar -czf "$OUT/$D/uploads.tar.gz" -C "$DATA" uploads
find "$OUT" -mindepth 1 -maxdepth 1 -type d -mtime +14 -exec rm -rf {} +
