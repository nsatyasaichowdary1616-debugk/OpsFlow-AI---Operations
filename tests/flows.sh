#!/usr/bin/env bash
set -euo pipefail
export WEBHOOK_SECRET=$(openssl rand -hex 32)
export MODE=demo DATA_DIR=$(mktemp -d) PROVIDER=local S3_ENDPOINT=""
export DATABASE_URL="sqlite:///$DATA_DIR/db.sqlite"
export PYTHONPATH=.:tests
mkdir "$DATA_DIR/imports" "$DATA_DIR/home"
python - <<'PY'
import json,os,pathlib
for i,path in enumerate(pathlib.Path("workflows").glob("opsflow-*.json")):
    w=json.loads(path.read_text())
    w.update(id="OpsFlowTest0000"+str(i))
    pathlib.Path(os.environ["DATA_DIR"],"imports",path.name).write_text(json.dumps(w))
PY
python -m uvicorn flow_server:app --port 8091 --no-access-log &
srv=$!
name="opsflow-check-$srv"
trap 'kill "$srv" || true; docker stop "$name" >/dev/null 2>&1 || true' EXIT
image=${N8N_IMAGE:-n8nio/n8n:2}
docker pull "$image"
args=(--rm --network host --add-host api:127.0.0.1 --user "$(id -u):$(id -g)" -e HOME=/tmp -e N8N_USER_FOLDER=/tmp/flows -e N8N_DIAGNOSTICS_ENABLED=false -e N8N_VERSION_NOTIFICATIONS_ENABLED=false -e N8N_TEMPLATES_ENABLED=false -e N8N_LISTEN_ADDRESS=127.0.0.1 -v "$DATA_DIR/home:/tmp/flows" -v "$DATA_DIR/imports:/imports:ro")
docker run "${args[@]}" "$image" import:workflow --separate --input=/imports/
for id in OpsFlowTest00000 OpsFlowTest00001; do docker run "${args[@]}" "$image" publish:workflow --id="$id"; done
docker run -d --name "$name" "${args[@]}" -e WEBHOOK_SECRET -e N8N_BLOCK_ENV_ACCESS_IN_NODE=false -e NODE_FUNCTION_ALLOW_BUILTIN=crypto "$image" start
python tests/flows.py || { docker logs "$name" 2>&1 | grep -Ei "error|registered|failed|blocked|denied|ready|invalid|active" | cut -c1-160; exit 1; }
