# Aşama 6 Tasarım Dokümanı: DocuMind Ölçekleme ve İleri Mimari

## 1. Hedef ve Temel İlkeler
- **Amaç:** Kendi PDF ve notları üzerinde kaynaklı soru-cevap yapan DocuMind sistemini yüksek belge ve sorgu hacmine hazırlamak.
- **Temel kurallar:** Kaynak göstermeden cevap üretmeme (`Belgelerde yok`), dış çağrılarda zaman aşımı/yeniden deneme sınırları ve maliyet görünürlüğü.

## 2. Veri ve Arama Ölçekleme
- Yüksek parça (`chunk`) sayılarında `HNSW` indeks bellek tüketimi ve yazma maliyeti izlenmelidir.
- Gömme modeli veya boyutu değiştiğinde eski vektörlerle yeni vektörlerin karışmaması için model/boyut sürümü ayrı yönetilmelidir.
- Hibrit arama (`pgvector` + `tsvector` / `RRF`) ve yeniden sıralama (`rerank`) yalnızca ilk aday kümesine uygulanmalıdır.

## 3. Asenkron İş Kuyruğu ve Kaldığı Yerden Devam
- Uzun süren belge işleme, parçalama ve özetleme işleri senkron isteği bloklamamalıdır.
- İşler `pending` / `done` / `failed` durumu ve `attempts` sayacıyla izlenmeli; 3 denemede başarısız işler insan incelemesine (`needs_human` / `failed`) devredilmelidir.

## 4. Güvenlik, İzleme ve Maliyet Kontrolü
- İstem enjeksiyonuna karşı belge içerikleri veri olarak ayrılmalı, kritik işlemlerde onay ve rol bazlı izin (`viewer` / `admin`) uygulanmalıdır.
- Yapılandırılmış loglar, hata oranı/`p95` gecikme alarmları ve bütçe uyarıları aktif olmalıdır.
