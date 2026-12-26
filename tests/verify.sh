#!/usr/bin/env bash
# From repository root, with Python dependencies and Playwright installed.
set -euo pipefail
npm ci
npx tsc --noEmit
npm run build
python -m pytest -q
python evaluate.py
node tests/signatures.cjs
export MODE=demo PROVIDER=local DEMO_AI=0 LOCAL_EXTRACT=0 S3_ENDPOINT=""
export DATA_DIR="$(mktemp -d)"
export DATABASE_URL="sqlite:///$DATA_DIR/test.db"
python manage.py migrate
python manage.py check
# Bind our own port before launching so reset cannot reach another server.
python tests/smoke.py
git diff --check
