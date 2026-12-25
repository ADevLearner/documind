from __future__ import annotations

import os
from typing import Any, Callable, cast

import requests

SUPPORTED_PROVIDERS = ("cloudflare", "anthropic", "openai")


def resolve_provider(explicit_provider: str | None = None) -> str:
    """Kullanılacak LLM sağlayıcısını belirler."""
    if explicit_provider:
        provider = explicit_provider.strip().lower()
    else:
        env_provider = os.environ.get("LLM_PROVIDER", "").strip().lower()
        if env_provider:
            provider = env_provider
        elif os.environ.get("ANTHROPIC_API_KEY"):
            provider = "anthropic"
        elif os.environ.get("OPENAI_API_KEY"):
            provider = "openai"
        else:
            provider = "cloudflare"

    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError(
            f"Desteklenmeyen sağlayıcı: '{provider}'. Geçerli seçenekler: {SUPPORTED_PROVIDERS}"
        )
    return provider


def _call_cloudflare(prompt: str, system: str, model: str | None) -> str:
    account_id = (
        os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
        or os.environ.get("CF_ACCOUNT_ID", "").strip()
    )
    api_token = (
        os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
        or os.environ.get("CF_API_TOKEN", "").strip()
    )
    selected_model = (
        model
        or os.environ.get("CLOUDFLARE_AI_MODEL", "").strip()
        or os.environ.get("CF_AI_MODEL", "").strip()
        or "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    )
    if not account_id or not api_token:
        raise RuntimeError(
            "Cloudflare Workers AI için CLOUDFLARE_ACCOUNT_ID ve CLOUDFLARE_API_TOKEN gerekli."
        )

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{selected_model}"
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    resp = requests.post(
        url,
        headers={"Authorization": f"Bearer {api_token}", "Content-Type": "application/json"},
        json={"messages": messages},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    result = data.get("result", {})
    if isinstance(result, dict) and "response" in result:
        return str(result["response"])
    return str(result)


def _call_anthropic(prompt: str, system: str, model: str | None) -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Anthropic için ANTHROPIC_API_KEY tanımlı olmalı.")
    selected_model = (
        model
        or os.environ.get("ANTHROPIC_MODEL", "").strip()
        or "claude-sonnet-4-5"
    )

    try:
        import anthropic  # type: ignore
    except ImportError as exc:
        raise RuntimeError("Anthropic kullanmak için 'anthropic' paketini kurun.") from exc

    client = anthropic.Anthropic(api_key=api_key)
    kwargs: dict = {
        "model": selected_model,
        "max_tokens": 800,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system
    msg = client.messages.create(**kwargs)
    return "".join(getattr(b, "text", "") for b in getattr(msg, "content", []) if getattr(b, "text", ""))


def _call_openai(prompt: str, system: str, model: str | None) -> str:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OpenAI için OPENAI_API_KEY tanımlı olmalı.")
    selected_model = (
        model
        or os.environ.get("OPENAI_MODEL", "").strip()
        or "gpt-4o-mini"
    )

    try:
        from openai import OpenAI  # type: ignore
    except ImportError as exc:
        raise RuntimeError("OpenAI kullanmak için 'openai' paketini kurun.") from exc

    client = OpenAI(api_key=api_key)
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    resp = client.chat.completions.create(model=selected_model, messages=cast(Any, messages))
    choice = resp.choices[0].message
    return str(getattr(choice, "content", "") or "")


PROVIDER_HANDLERS: dict[str, Callable[[str, str, str | None], str]] = {
    "cloudflare": _call_cloudflare,
    "anthropic": _call_anthropic,
    "openai": _call_openai,
}


def ask_llm(
    prompt: str,
    system: str = "",
    provider: str | None = None,
    model: str | None = None,
) -> str:
    """Seçilen veya yapılandırılan sağlayıcı üzerinden ortak metin yanıtı üretir."""
    active_provider = resolve_provider(provider)
    handler = PROVIDER_HANDLERS[active_provider]
    return handler(prompt, system, model)
