# Aşama 6: 1M Ölçekleme ve Veri Seti Kontrolü

- **Mimari referansı:** `docs/stage6-architecture-design.md`
- **pgvector HNSW:** 1M chunk hedefinde `m` / `ef_construction` ve bellek/RAM bütçesi `infra/` worker manifestiyle eşleştirilmeli.
- **Veri seti kontrolü:** `scripts/gpu_prep/validate_datasets.py` ile SFT/DPO ve eval satırları doğrulanmalı.
- **İzolasyon:** `DOCUMIND_SKIP_DB_CONNECT` ve test şeması yalnızca CI/test adımlarında aktif olmalı.
