# Aşama 6: Hazırlık ve 1M Ölçek Kontrol Listesi

Referanslar: `docs/stage6-architecture-design.md`, `docs/architecture-1m-scale.md`, `infra/k8s/`, `infra/terraform/`.

## 1. pgvector HNSW Bellek Bütçesi (1M Chunk, 1024-dim)

- Ham vektör alanı: `1,000,000 * 1024 * 4 byte` ≈ **4.0 GB**
- HNSW grafik yükü (`m=16` civarı): ham vektörün yaklaşık **1.3x–1.8x**'i
- Hedef bellek bandı: toplamda ~**9–12 GB RAM** (indeks + önbellek + OS payı)
- Kontrol: `CREATE INDEX ... USING hnsw` parametreleri (`m`, `ef_construction`) ve sorgu sırasındaki `hnsw.ef_search` ayarı `infra/` worker/DB manifestleriyle uyumlu olmalı.

## 2. Manifest ve İzolasyon Kontrolleri

- [ ] `infra/k8s/deployment.yaml` ve `infra/k8s/deployment-worker.yaml` içinde `requests` / `limits` (CPU ve RAM) tanımlı ve doğrulanmış.
- [ ] `infra/k8s/hpa.yaml` hedef metrikleri ve `minReplicas` / `maxReplicas` değerleri kontrol edilmiş.
- [ ] `DOCUMIND_SKIP_DB_CONNECT` ve test şeması yalnızca CI/test adımlarında aktif; üretim manifestlerinde kapalı.
- [ ] `scripts/gpu_prep/validate_datasets.py` ile SFT/DPO ve eval satırları hatasız doğrulanmış.

## 3. Yerel Doğrulama Komutları

```bash
PYTHONPATH=src:. uv run --with mypy mypy src
PYTHONPATH=src:. uv run pytest -q
```
