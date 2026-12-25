# Aşama 5: Sağlayıcı ve Model Karşılaştırma Raporu

Kaynak: `src/documind/llm_router.py` (`resolve_provider`, `ask_llm`), `src/documind/rag.py` ve `evals/questions.jsonl`.

## 1. Sağlayıcı ve Model Matrisi

| Sağlayıcı | Model | Durum | p50 / p95 | 1.000 İstek |
| --- | --- | --- | --- | --- |
| `cloudflare` | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | `ready` | ölçülecek | ölçülecek |
| `anthropic` | `claude-sonnet-4-5` | `skipped_missing_env` | ölçülecek | ölçülecek |
| `openai` | `gpt-4o-mini` | `skipped_missing_env` | ölçülecek | ölçülecek |

## 2. Değerlendirme Yöntemi

- **Test seti:** `evals/questions.jsonl` (cevaplanabilir sorular + "Belgelerde yok" soruları).
- **Ölçülen metrikler:**
  - `recall@5`: doğru kaynak belgenin ilk 5 sonuç içinde yer alma oranı.
  - `source_ok`: beklenen `source_doc` kimliğinin `sources` listesinde bulunma oranı (`null` için boş liste).
  - `judge_score`: yargıç modelin 1–5 arası anlam puanının `0–1` aralığına normalize edilmiş ortalaması.
  - `p50 / p95`: istek başına uçtan uca gecikme.
- **Ortam değişkeni sırası:** `CLOUDFLARE_*` birincil, `CF_*` fallback; eksik anahtarlı sağlayıcılar `skipped_missing_env` olarak raporlanır.

## 3. Yeniden Üretim Komutları

```bash
# Birincil sağlayıcı (Cloudflare)
PYTHONPATH=src:. uv run python evals/run.py --min-score 0.8

# Farklı sağlayıcılar (anahtar tanımlı olduğunda)
LLM_PROVIDER=anthropic PYTHONPATH=src:. uv run python evals/run.py --min-score 0.8
LLM_PROVIDER=openai PYTHONPATH=src:. uv run python evals/run.py --min-score 0.8
```

## 4. Bulgular ve Sonraki Adımlar

- `cloudflare` şu an canlı anahtarla birincil sağlayıcı olarak yapılandırılmış durumda.
- `anthropic` ve `openai` anahtarları eklendiğinde aynı `evals/questions.jsonl` seti ile çalıştırılıp `p50 / p95` ve 1.000 istek maliyet sütunları doldurulacak.
- Her sağlayıcı değişikliği `mypy src` ve `pytest -q` kapılarından geçtikten sonra bu rapora işlenir.
