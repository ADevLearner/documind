# DocuMind — Aşama 6 Mimari Tasarım Dokümanı

## 1. Genel Mimari Özeti
- **API & Orkestrasyon:** FastAPI + `llm_router.py` (`cloudflare`, `anthropic`, `openai`).
- **Arama ve Veri:** PostgreSQL 16 + `pgvector` (HNSW + `tsvector` hibrit arama, yeniden sıralama).
- **Asenkron İş Hattı:** `scale_sim.py` bölümleme ve `jobs` tablosu (`attempts < 3`, `FOR UPDATE SKIP LOCKED`).
- **Güvenlik ve İzleme:** `X-API-Key`, `<belge>` veri ayrımı, rol izinleri, `slowapi`, JSON loglama.

## 2. Yük Testi Sonuçları
| Senaryo / Metrik | Hedef | Ölçülen Değer | Notlar |
| --- | --- | --- | --- |
| Vektör arama p95 | < 200 ms | Ölçülecek | `hnsw.ef_search`: canlı Postgres/pgvector kıyaslamasında doldurulacak |
| HNSW bellek/disk | Bütçe içinde | Ölçülecek | Parça sayısı: `scale_sim.py` / `pg_relation_size` çıktısı eklenecek |
| Kuyruk hızı (iş/dk) | Kesintisiz | Ölçülecek | `batch_size`, işçi sayısı: `jobs` yük testinde doldurulacak |
| 1.000 istek maliyeti | Bütçe içinde | Cloudflare p50 1.124s / p95 2.879s (5 örnek, 0 hata) | `scripts/benchmark_providers.py` gerçek ölçümü; Anthropic/OpenAI eklenecek |

## 3. Temel Mimari Kararlar ve Gerekçeleri
1. **Vektör arama:** `pgvector` (HNSW + `tsvector` RRF) mevcut Postgres yığınıyla tek noktadan yönetim sağlar; 1M+ parça ve çok kiracılı izolasyonda yönetilen servislerle `recall@5` ve maliyet kıyaslaması yapılır.
2. **Model ve niceleme:** Varsayılan sağlayıcıda Cloudflare Workers AI (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`) düşük maliyet/hız dengesi sunar; kalite kritik adımlarda `llm_router.py` üzerinden Anthropic/OpenAI seçilir.
3. **Altyapı:** `infra/terraform/` ve `infra/k8s/` (`documind-config`, `documind-api`, `documind-worker`, `documind-api-hpa`) manifestleri hazır. Yerel ortamda `terraform` ve `kubectl` kurulu değil; K8s YAML şema kontrolü Python `yaml.safe_load` ile doğrulandı, `terraform validate` ve küme `dry-run` CI/CD runner'a bırakıldı.
## Bölüm 2 — Canlı Baz Ölçümler (2026-12-25)

- **Baz ölçüm (`chunks`, 2026-12-25):** 14 satır, tablo `8192 bytes`, indeks `80 kB` (`chunks_embedding_hnsw_idx`, `vector(768)`), `ef_search=40` ile `Index Scan` aktif, `Execution Time: 2.879 ms` (`Planning Time: 1.358 ms`, `shared hit=53 read=17`).
- **Kuyruk (`jobs`):** Tablo yok; asenkron kuyruk ölçümü ertelenmiş.
- **Aşama 4–5 kapanış notu:** PR CI 4/4 yeşil, yerel `health=200` / `auth=401` doğrulandı; Aşama 5 Cloudflare-only kıyaslama raporu kaydedildi.
- **1M ölçek notu:** Küçük veri baz ölçümüdür; 1M parça ve `vector(1024)` HNSW bellek/disk projeksiyonu ayrı hedef olarak korunur.
- **HNSW karşılaştırma (`ef_search=80`, sıcak önbellek):** `Index Scan using chunks_embedding_hnsw_idx`, `Execution Time: 0.147 ms`, `Planning Time: 0.643 ms`, `Buffers: shared hit=70` (disk `read` yok; 14 satırlık baz ölçüm).
## Bolum 3 - jobs Kuyrugu, Gecikme Olcumu ve 1M vector(1024) HNSW Projeksiyonu

### 3.1 jobs Kuyruk Tablosu Semasi (Planlanan)
- Tablo: `jobs(id, doc_id, job_type, status, attempts, error_msg, created_at, started_at, finished_at)`
- Durumlar: `queued`, `running`, `done`, `failed` (`FOR UPDATE SKIP LOCKED` ile worker cekimi).
- Indeks: `(status, created_at)` partial index (`status IN ('queued', 'running')`).

### 3.2 Kuyruk Gecikmesi SQL Kontrolleri
- Dagilim: `SELECT status, count(*) FROM jobs GROUP BY status ORDER BY status;`
- Bekleme/calisma p50-p95: `percentile_cont(0.5)` ve `percentile_cont(0.95)` ile `started_at - created_at` ve `finished_at - started_at` farklari.

### 3.3 1M vector(1024) HNSW Kapasite Projeksiyonu
- Baz olcum (2026-12-25): `public.chunks` = 14 satir, `vector(768)`, `chunks_embedding_hnsw_idx` (80 kB); `ef_search=40` -> 2.879 ms (`shared hit=53 read=17`), `ef_search=80` -> 0.147 ms (`shared hit=70`). `jobs` tablosu henuz yok.
- Ham vektor verisi (1M x 1024 x 4 byte): ~4.0 GB (tuple/header haric).
- HNSW indeks (m=16): ~6-10 GB tahmini alan.
- Hedef `shared_buffers`: 8-16 GB; kuyruk hedefi: `wait_p95 < 30s`.
