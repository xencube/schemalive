#!/usr/bin/env bash
# SchemaLive end-to-end demo workflow
set -euo pipefail

cd "$(dirname "$0")/.."

export DATABASE_URL="${DATABASE_URL:-postgresql://demo:demo@localhost:5433/bookstore}"

echo "==> Starting demo Postgres (port 5433)..."
docker compose up demo-db -d

echo "==> Waiting for Postgres..."
for i in $(seq 1 30); do
  if psql "$DATABASE_URL" -c "SELECT 1" &>/dev/null; then
    break
  fi
  sleep 1
done

echo "==> Generating ERD..."
schemalive inspect -o docs/examples/schema-live.html

echo "==> Saving snapshot v1..."
schemalive snapshot save v1

echo "==> Running migration v2..."
psql "$DATABASE_URL" -f demo/migration_v2.sql

echo "==> Saving snapshot v2..."
schemalive snapshot save v2

echo "==> Generating diff report..."
schemalive snapshot diff v1 v2 -o docs/examples/changes-live.html
schemalive snapshot diff v1 v2 --format text

echo ""
echo "Done! Open:"
echo "  docs/examples/schema-live.html"
echo "  docs/examples/changes-live.html"
