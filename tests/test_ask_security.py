from fastapi.testclient import TestClient

import documind.main as main_mod
from documind.main import Answer

client = TestClient(main_mod.app)


def test_ask_requires_valid_api_key():
    r_missing = client.post("/ask", json={"question": "Merhaba"})
    assert r_missing.status_code == 422

    r_wrong = client.post(
        "/ask",
        json={"question": "Merhaba"},
        headers={"x-api-key": "yanlis-anahtar"},
    )
    assert r_wrong.status_code == 401


def test_ask_rate_limit_returns_429(monkeypatch):
    main_mod.limiter.reset()
    # Gerçek DB/LLM çağrısına gitmeden anında yanıt döndür
    monkeypatch.setattr(
        main_mod,
        "ask",
        lambda question, session_id=None: Answer(answer="Belgelerde yok", sources=[]),
    )

    headers = {"x-api-key": "gizli"}
    statuses = [
        client.post("/ask", json={"question": f"Soru {i}"}, headers=headers).status_code
        for i in range(21)
    ]
    assert 429 in statuses
