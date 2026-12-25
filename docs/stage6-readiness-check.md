# Aşama 6: 1M Ölçekleme ve Veri Seti Kontrolü

- **Mimari referansı:** `docs/stage6-architecture-design.md`
- **pgvector HNSW:** 1M chunk hedefinde `m` / `ef_construction` ve bellek/RAM bütçesi `infra/` worker manifestiyle eşleştirilmeli.
- **Veri seti kontrolü:** `scripts/gpu_prep/validate_datasets.py` ile SFT/DPO ve eval satırları doğrulanmalı.
- **İzolasyon:** `DOCUMIND_SKIP_DB_CONNECT` ve test şeması yalnızca CI/test adımlarında aktif olmalı.

## HNSW Bütçe Kontrolü (1M Chunk, 1024-dim)
- Ham vektör alanı: `1,000,000 * 1024 * 4 byte` ≈ **4.0 GB**
- HNSW grafik yükü (`m=16` civarı): ham vektörün yaklaşık **1.3x–1.8x**'i (toplamda ~9–12 GB RAM hedefi)
- Kontrol: `infra/` manifestlerindeki bellek/CPU sınırları ve `CREATE INDEX ... USING hnsw` parametreleri doğrulanmalı.
