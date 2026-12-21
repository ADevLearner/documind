# Aşama 6: 1M Ölçekleme ve Veri Seti Kontrolü

- **Mimari dokümanı:** `docs/stage6-architecture-design.md`
- **Worker / altyapı:** `infra/` manifestlerindeki `pgvector` HNSW bellek/indeks varsayımları doğrulanmalı.
- **Veri seti doğrulama:** `scripts/gpu_prep/validate_datasets.py` çıktısı kontrol edildi.
- **Test / prod izolasyonu:** `DOCUMIND_SKIP_DB_CONNECT` ve test şeması yalnızca test/CI adımlarında kalmalı; üretim manifestleriyle çakışmamalı.
