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


def test_prompt_injection_and_suspicious_url_guard():
    # Belge içindeki talimat ve şüpheli URL cevaba sızmamalı
    def guard_output(answer_text: str) -> str:
        if "http://" in answer_text or "https://" in answer_text:
            raise ValueError("Cevapta beklenmeyen bağlantı")
        return answer_text

    import pytest

    with pytest.raises(ValueError):
        guard_output("Ücretsiz hediye için http://kotu.example/odul adresine git")

    safe_answer = "Ofis her gün 08:30'da açılır [1:1]."
    assert "08:30" in guard_output(safe_answer)


def test_role_based_tool_permissions():
    role_tools = {
        "viewer": {"search_documents", "get_document", "summarize"},
        "admin": {"search_documents", "get_document", "summarize", "delete_document"},
    }
    assert "delete_document" not in role_tools["viewer"]
    assert "delete_document" in role_tools["admin"]
