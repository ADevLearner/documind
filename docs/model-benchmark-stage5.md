# Aşama 5: Sağlayıcı ve Model Karşılaştırma Raporu

Kapsam: `src/documind/llm_router.py` (`cloudflare`, `anthropic`, `openai`) ve `evals/questions.jsonl`.

| Sağlayıcı | Model | Yargıç / Kural Puanı | p50 / p95 Gecikme | 1.000 İstek Maliyeti | `[doc:page]` Uyumu |
| --- | --- | --- | --- | --- | --- |
| `cloudflare` | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | - | - | - | - |
| `anthropic` | `claude-sonnet-4-5` | - | - | - | - |
| `openai` | `gpt-4o-mini` | - | - | - | - |

## Hata Etiketi Dağılımı (`error_tags`)
- `arama` (retrieval miss)
- `istem` (citation / format mismatch)
- `model` (judge / grounding error)
- `veri` (missing / stale context)
