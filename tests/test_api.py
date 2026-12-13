from fastapi.testclient import TestClient
from documind.main import app

client = TestClient(app)
H = {"x-api-key": "gizli"}


def test_empty_title_rejected():
    r = client.post("/documents", json={"title": "", "text": "x"}, headers=H)
    assert r.status_code == 422


def test_wrong_key_rejected():
    r = client.post("/documents", json={"title": "a", "text": "b"}, headers={"x-api-key": "yanlis"})
    assert r.status_code == 401


def test_create_and_list():
    client.post("/documents", json={"title": "a", "text": "b"}, headers=H)
    assert any(d["title"] == "a" for d in client.get("/documents").json())

def test_create_and_list():
    r_post = client.post("/documents", json={"title": "a", "text": "b"}, headers=H)
    assert r_post.status_code == 201

    r_get = client.get("/documents", headers=H)
    assert r_get.status_code == 200
    assert any(d["title"] == "a" for d in r_get.json())
