#!/usr/bin/env bash
set -euo pipefail
export MINIO_ROOT_USER=$(openssl rand -hex 12) MINIO_ROOT_PASSWORD=$(openssl rand -hex 32)
export AWS_ACCESS_KEY_ID="$MINIO_ROOT_USER" AWS_SECRET_ACCESS_KEY="$MINIO_ROOT_PASSWORD"
export S3_ENDPOINT=http://127.0.0.1:19000 DATA_DIR=$(mktemp -d)
export DATABASE_URL="sqlite:///$DATA_DIR/obj.db" PYTHONPATH=.
name="ops-test-$$"
docker run -d --rm --name "$name" -e MINIO_ROOT_USER -e MINIO_ROOT_PASSWORD -p 127.0.0.1:19000:9000 quay.io/minio/minio:RELEASE.2025-09-07T16-13-09Z server /data
trap 'docker stop "$name" >/dev/null' EXIT
curl -fsS --retry 10 --retry-connrefused --retry-delay 2 "$S3_ENDPOINT/minio/health/ready"
python tests/objects.py
