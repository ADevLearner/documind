# DocuMind — Aşama 5 Karşılaştırma Raporu (İleri AI/ML)

- **Tarih:** 2026-12-25
- **Dal:** `master`
- **Ölçüm betiği:** `scripts/benchmark_providers.py` (`llm_router.py` üzerinden)

## 1. Sağlayıcı Gecikme ve Hata Karşılaştırması

| Sağlayıcı | Durum | Örnek | Hata | p50 (sn) | p95 (sn) | Notlar |
| --- | --- | --- | --- | --- | --- | --- |
| `cloudflare` (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`) | `ok` | 5 | 0 | **1.124** | **2.879** | `.env` `CLOUDFLARE_ACCOUNT_ID` fallback eklendi |
| `anthropic` | `skipped_missing_env` | 0 | - | - | - | Anahtar tanımlandığında ölçülecek |
| `openai` | `skipped_missing_env` | 0 | - | - | - | Anahtar tanımlandığında ölçülecek |

## 2. İnce Ayar (Fine-Tuning) Değerlendirmesi
- **Durum:** İlk aşamada ince ayar yerine **RAG + few-shot istem şablonu (`prompts/answer.md`)** ve yerel değerlendirme (`src/documind/eval_local.py`) tercih edildi.
- **Gerekçe:** 20/50 soruluk mevcut değerlendirme setinde ana hata riski model üslubundan çok kaynak getirme (`recall@5`) ve alıntı doğrulamadır.

## 3. Çoklu Agent ve Güvenlik Akışı
- **Araç izinleri:** `viewer` / `admin` rol ayrımı (`ROLE_TOOLS`) ve `delete_document` için onay kapısı korunuyor.
- **Hız sınırı ve anahtar:** `/ask` uç noktasında `X-API-Key` + `slowapi` (`20/minute`) aktif.

## 4. Açık Kalanlar (Sonraki Tur)
- `ANTHROPIC_API_KEY` ve `OPENAI_API_KEY` tanımlanıp aynı 5+ örneklik kıyaslama tekrarlanacak.
- 1.000 istek tahmini maliyeti canlı token kullanımına göre tabloya eklenecek.
