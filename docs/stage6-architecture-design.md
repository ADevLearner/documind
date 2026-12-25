# DocuMind — Aşama 6 Nihai Mimari Tasarım Dokümanı

## 1. Genel Mimari Özeti
- **API & Orkestrasyon:** FastAPI + `llm_router.py` (`cloudflare`, `anthropic`, `openai`).
- **Arama ve Veri:** PostgreSQL 16 + `pgvector` (HNSW + `tsvector` hibrit arama, yeniden sıralama).
- **Asenkron İş Hattı:** `scale_sim.py` bölümleme ve `jobs` tablosu (`attempts < 3`, `FOR UPDATE SKIP LOCKED`).
- **Güvenlik ve İzleme:** `X-API-Key`, `<belge>` veri ayrımı, rol izinleri, `slowapi`, JSON loglama.

## 2. Yük Testi Sonuçları (Doldurulacak)
| Senaryo / Metrik | Hedef | Ölçülen Değer | Notlar |
| --- | --- | --- | --- |
| Vektör arama p95 | < 200 ms | | `hnsw.ef_search`: |
| HNSW bellek/disk | Bütçe içinde | | Parça sayısı: |
| Kuyruk hızı (iş/dk) | Kesintisiz | | `batch_size`, işçi sayısı: |
| 1.000 istek maliyeti | Bütçe içinde | | Sağlayıcı / GPU: |

## 3. Temel Mimari Kararlar ve Gerekçeleri
1. **Vektör arama:** `pgvector` ve yönetilen servis karşılaştırması (`recall@5`, gecikme, maliyet).
2. **Model ve niceleme:** varsayılan sağlayıcı / GPU modeli kararının kalite-maliyet gerekçesi.
3. **Altyapı:** Terraform ve Kubernetes yapılandırmalarının üretim/test kapsamı.
