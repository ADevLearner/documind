# DocuMind — Aşama 5 Karşılaştırma Raporu (İleri AI/ML)

- **Tarih:** 2026-12-25
- **Dal:** `master` (push yapılmadı, yerel kayıt)
- **Ölçüm betiği:** `scripts/benchmark_providers.py` (`src/documind/llm_router.py` üzerinden)

## 1. Sağlayıcı Gecikme ve Hata Karşılaştırması

| Sağlayıcı | Durum | Örnek | Hata | p50 (sn) | p95 (sn) | Notlar |
| --- | --- | --- | --- | --- | --- | --- |
| `cloudflare` (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`) | `ok` | 5 | 0 | 1.124 | 2.879 | `CLOUDFLARE_ACCOUNT_ID` fallback aktif |
| `anthropic` | `skipped_missing_env` | 0 | - | - | - | Anahtar gelmedi; bu aşamada Cloudflare ile devam edildi |
| `openai` | `skipped_missing_env` | 0 | - | - | - | Anahtar gelmedi; bu aşamada Cloudflare ile devam edildi |

## 2. 1.000 İstek Maliyet ve Karar Özeti
- **Aktif varsayılan:** `cloudflare` (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`) — düşük gecikme ve sıfır ek anahtar bağımlılığıyla doğrulandı.
- **1.000 istek tahmini maliyet:** Sağlayıcı birim tarifesi/kota planına göre değişir; anahtarlar eklendiğinde `scripts/benchmark_providers.py` çıktısıyla güncellenecek (şimdilik `Cloudflare Workers AI (plan/kota bazlı - ölçülecek)`).
- **İnce ayar kararı:** İlk aşamada ince ayar yerine RAG + `prompts/answer.md` (few-shot) ve `eval_local.py` kullanıldı.
