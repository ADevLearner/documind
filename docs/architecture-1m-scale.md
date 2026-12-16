# DocuMind — 1 Milyon Belge Ölçekleme Tasarımı

## 1. Veri Hacmi ve Depolama Varsayımları
- **Belge sayısı:** 1.000.000 belge (belge başına ortalama ~5 parça => ~5.000.000 `chunks` satırı).
- **Vektör boyutu:** 1024 boyut (`float32` => parça başına ~4 KB ham vektör; indeks ek yüküyle birlikte çoklu GB mertebesinde bellek/disk ihtiyacı).
- **Temel ilke:** Tek bir büyük veritabanı yerine okuma/yazma ve vektör/metin aramasını katmanlara ayırmak.

## 2. Katmanlı Mimari
1. **API ve Hız Sınırı Katmanı (FastAPI + slowapi):** Kimlik doğrulama (`X-API-Key`), istek şema doğrulama ve kullanıcı/IP bazlı hız sınırı.
2. **Asenkron İndeksleme Kuyruğu:** Belge yükleme (`POST /documents`) sırasında parçalama (`chunk`), gömme (`embedding`) ve `pgvector` yazma işlemlerini senkron isteği bloklamadan arka plan işçisine (worker) devretme.
3. **Veri ve Arama Katmanı (PostgreSQL + pgvector):**
   - `documents` ve `chunks` tablolarında kiracı/bölüm (`tenant_id` / aralık) ayrımı.
   - HNSW indeksi (`m`, `ef_construction` ve sorgu anında `hnsw.ef_search` ayarı) ile hibrit arama (`vector` + `tsvector` RRF).
4. **Önbellek ve Gözlemlenebilirlik:**
   - Sık sorulan sorular ve tekrarlayan arama/cevap sonuçları için TTL'li önbellek.
   - Her istekte arama süresi, model gecikmesi ve token/maliyet kaydı.

## 3. Kritik Riskler ve Önlemler
- **Vektör indeks bellek taşması:** İndeks boyutu RAM'i aştığında gecikme sıçrar; boyut azaltma/nicemleme veya bölümleme değerlendirilmeli.
- **Gömme modeli değişimi:** Model değiştiğinde eski vektörlerle yenileri karıştırılmamalı; tam yeniden indeksleme sürümü yönetilmeli.
- **İstem enjeksiyonu ve yetki:** Belge içerikleri güvenilmeyen veri olarak `<belge>` sınırında tutulmalı; silme gibi işlemler onaysız çalışmamalı.
