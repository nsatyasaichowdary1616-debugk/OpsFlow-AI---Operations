#!/usr/bin/env bash
set -euo pipefail
export MINIO_ROOT_USER=$(openssl rand -hex 12) MINIO_ROOT_PASSWORD=$(openssl rand -hex 32)
export AWS_ACCESS_KEY_ID="$MINIO_ROOT_USER" AWS_SECRET_ACCESS_KEY="$MINIO_ROOT_PASSWORD"
export S3_ENDPOINT=http://127.0.0.1:19000 DATA_DIR=$(mktemp -d)
export DATABASE_URL="sqlite:///$DATA_DIR/obj.db" PYTHONPATH=.
# Build the pinned upstream release, independent of the retired registry tags.
git clone --depth=1 --branch RELEASE.2025-10-15T17-29-55Z https://github.com/minio/minio.git "$DATA_DIR/src"
(cd "$DATA_DIR/src" && go build -o "$DATA_DIR/minio" .)
"$DATA_DIR/minio" server --address 127.0.0.1:19000 --console-address 127.0.0.1:19001 "$DATA_DIR/store" >"$DATA_DIR/service.log" 2>&1 &
srv=$!
trap 'kill "$srv" || true' EXIT
curl -fsS --retry 10 --retry-connrefused --retry-delay 2 "$S3_ENDPOINT/minio/health/ready"
python tests/objects.py
