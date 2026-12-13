import json
import logging
from fastapi.testclient import TestClient
from documind.main import app

client = TestClient(app)


def test_health_and_json_log(caplog):
    with caplog.at_level(logging.INFO, logger="documind"):
        res = client.get("/health")

    assert res.status_code == 200
    assert res.json() == {"ok": True}

    records = [json.loads(r.getMessage()) for r in caplog.records if r.name == "documind"]
    assert any(r["path"] == "/health" and r["status"] == 200 for r in records)
