# Aşama 5: Sağlayıcı ve Model Karşılaştırma Raporu

Kaynak: `src/documind/llm_router.py` (`resolve_provider`, `ask_llm`) ve `evals/questions.jsonl`.

| Sağlayıcı | Model | Durum (5 örnek) | p50 / p95 | 1.000 İstek |
| --- | --- | --- | --- | --- |
| `cloudflare` | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | `ready` | - | - |
| `anthropic` | `claude-sonnet-4-5` | `skipped_missing_env` | - | - |
| `openai` | `gpt-4o-mini` | `skipped_missing_env` | - | - |
