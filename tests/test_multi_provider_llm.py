import pytest
from documind import llm_router
from documind.llm_router import ask_llm, resolve_provider


def test_resolve_provider_priority(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert resolve_provider() == "cloudflare"

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    assert resolve_provider() == "openai"

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    assert resolve_provider() == "anthropic"

    assert resolve_provider("openai") == "openai"


def test_ask_llm_routes_to_selected_provider(monkeypatch):
    monkeypatch.setitem(
        llm_router.PROVIDER_HANDLERS,
        "cloudflare",
        lambda p, s, m: f"cf:{p}",
    )
    monkeypatch.setitem(
        llm_router.PROVIDER_HANDLERS,
        "anthropic",
        lambda p, s, m: f"claude:{p}",
    )
    monkeypatch.setitem(
        llm_router.PROVIDER_HANDLERS,
        "openai",
        lambda p, s, m: f"openai:{p}",
    )

    assert ask_llm("merhaba", provider="cloudflare") == "cf:merhaba"
    assert ask_llm("merhaba", provider="anthropic") == "claude:merhaba"
    assert ask_llm("merhaba", provider="openai") == "openai:merhaba"


def test_invalid_provider_raises():
    with pytest.raises(ValueError):
        resolve_provider("bilinmeyen-saglayici")
