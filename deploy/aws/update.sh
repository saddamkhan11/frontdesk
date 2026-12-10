#!/usr/bin/env bash
# Deploy a new version after you push code changes:  bash deploy/aws/update.sh
set -euo pipefail
cd "$(dirname "$0")"
git pull
docker compose up -d --build   # rebuilds only what changed, restarts those containers
docker image prune -f          # remove old images so the disk doesn't fill up
docker compose ps
