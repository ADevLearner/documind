# DocuMind — Aşama 6 Nihai Mimari Tasarım Dokümanı

## 1. Genel Mimari Özeti
- **API & Orkestrasyon:** FastAPI + `llm_router.py` (`cloudflare`, `anthropic`, `openai`).
- **Arama ve Veri:** PostgreSQL 16 + `pgvector` (HNSW + `tsvector` hibrit arama, yeniden sıralama).
- **Asenkron İş Hattı:** `scale_sim.py` bölümleme ve `jobs` tablosu (`attempts < 3`, `FOR UPDATE SKIP LOCKED`).
- **Güvenlik ve İzleme:** `X-API-Key`, `<belge>` veri ayrımı, rol izinleri, `slowapi`, JSON loglama.

## 2. Yük Testi Sonuçları (Hedefler ve Ölçüm Planı)
| Senaryo / Metrik | Hedef | Ölçülen Değer | Notlar |
| --- | --- | --- | --- |
| Vektör arama p95 | < 200 ms | ölçülecek (canlı küme) | `hnsw.ef_search`: ortamda ayarlanacak |
| HNSW bellek/disk | ~9–12 GB RAM (1M, 1024-dim) | ~4.0 GiB ham vektör (`scale_plan.py`) | Parça sayısı: ~1M–5M; `m=16` |
| Kuyruk hızı (iş/dk) | Kesintisiz (`attempts < 3`) | ölçülecek (canlı worker) | `batch_size`, işçi sayısı: `infra/k8s/` |
| 1.000 istek maliyeti | Bütçe içinde | ölçülecek (sağlayıcı bazlı) | Sağlayıcı / GPU: `cloudflare` birincil |

## 3. Temel Mimari Kararlar ve Gerekçeleri
1. **Vektör arama:** `pgvector` HNSW + `tsvector` RRF hibrit arama; tek veritabanı üzerinde `recall@5`, gecikme ve operasyonel sadelik dengesi.
2. **Model ve niceleme:** Varsayılan sağlayıcı olarak `cloudflare` (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`), ihtiyaç halinde `anthropic` ve `openai` yönlendirmesi.
3. **Altyapı:** `infra/terraform/` ve `infra/k8s/` taslakları; `DOCUMIND_SKIP_DB_CONNECT` ve test şeması yalnızca CI/test adımlarında aktif.
