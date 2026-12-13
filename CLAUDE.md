# DocuMind Proje Kuralları

## Çalıştırma ve Test
- API sunucusu: `API_KEY=gizli uv run uvicorn documind.main:app --env-file .env --reload`
- Testler: `uv run pytest`
- Örnek veri yükleme: `uv run python seed.py` (ID'lerin 1-5 aralığında kalmasına dikkat et)

## Dikkat Edilecekler
- Testlerde gerçek dış API çağrısı yapma; mock/monkeypatch kullan.
- `.env` ve `.venv/` dosyalarını repoya dahil etme.
- Yeni değişiklikleri doğrudan `main` üzerinde biriktirmek yerine ayrı yerel dalda geliştirip test ettikten sonra birleştir.
