#!/usr/bin/env bash
# Nightly backup of all persistent state (run on the VM via cron):
#   crontab -e  ->  17 3 * * * bash /opt/ai-learning-copilot/scripts/backup.sh
set -euo pipefail

cd /opt/ai-learning-copilot
BACKUP_DIR="/var/backups/ai-learning-copilot"
STAMP="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"

docker compose -f docker-compose.prod.yml exec -T api python -c "
import shutil; shutil.copy('data/app.db', 'data/app.db.bak')" || true

tar -czf "$BACKUP_DIR/state-$STAMP.tar.gz" \
    -C /var/lib/docker/volumes ai-learning-copilot_copilot-data \
    ai-learning-copilot_copilot-chroma ai-learning-copilot_open-corpus 2>/dev/null || \
tar -czf "$BACKUP_DIR/state-$STAMP.tar.gz" data chroma_db

# keep the last 14 backups
ls -1t "$BACKUP_DIR"/state-*.tar.gz | tail -n +15 | xargs -r rm -f
echo "Backup written: $BACKUP_DIR/state-$STAMP.tar.gz"
