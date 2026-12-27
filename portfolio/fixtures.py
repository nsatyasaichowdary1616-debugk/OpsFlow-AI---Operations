"""Build synthetic assets without consulting the operator's database or credentials."""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path.cwd()))
public = Path("portfolio/public")
shutil.copytree("showcase/public", public / "tour")
folder = public / "fixtures"
folder.mkdir()
with tempfile.TemporaryDirectory() as temp:
    os.environ.clear()
    os.environ.update(DATA_DIR=temp, MODE="demo", LOCAL_EXTRACT="0")
    import api

    with TestClient(api.app) as c:
        s = c.get("/api/v1/state").raise_for_status().json()
        assert s["demo"] and len(s["documents"]) == 38
        s.update(operations=None, database="Browser", reset_enabled=True,
                 mirror={"status": "On demand"}, actor="Visitor", smtp=False)
        s["samples"] = [c.post("/api/v1/simulate").raise_for_status().json()
                        for _ in range(4)]
        for doc in s["documents"] + s["samples"]:
            for action, suffix in (("file", ".pdf"), ("preview", ".png")):
                res = c.get(f"/api/v1/documents/{doc['id']}/{action}")
                (folder / (doc["id"] + suffix)).write_bytes(res.raise_for_status().content)
        (folder / "seed.json").write_text(json.dumps(s), encoding="utf-8")
