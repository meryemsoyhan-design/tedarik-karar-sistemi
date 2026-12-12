# Kriz Anında Otonom Tedarik ve Alternatif Rota Karar Sistemi

Bu klasör, AUTODEFENSE Senaryo 1 için Python + Streamlit tabanlı çalışan MVP prototipidir.

## 1. Kurulum

Python 3.10 veya üzeri önerilir.

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Bağımlılıkları kurun ve uygulamayı başlatın:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Tarayıcıda açılan yerel adresten paneli kullanabilirsiniz.

## 2. Dosyalar

- `app.py`: Streamlit kullanıcı arayüzü. Panel, What-If girişleri, alternatif planlar ve onay ekranı burada.
- `decision_engine.py`: Stok ömrü, güvenlik stoğu, tedarikçi tahsisi, plan skoru ve onay seviyesi hesaplamaları.
- `scenario.json`: Hackathon için verilen başlangıç veri seti.
- `requirements.txt`: Gerekli Python paketleri.

## 3. İlk demo akışı

1. Uygulamayı açın; varsayılan seçili bileşen Kriptolu Haberleşme Çipi'dir.
2. Sol menüden stok, günlük tüketim, hedef kapsama ve otonom bütçe limitini değiştirin.
3. Sonuçlarda stok ömrünün, ek ihtiyaç miktarının, tedarik planının ve onay seviyesinin değiştiğini gösterin.
4. TEST 1A, TEST 1B ve TEST 1C düğmeleriyle hazır stres testlerini çalıştırın.
5. TEST 1B'de veri setindeki bir tutarsızlığı panel de açıklar: SUP-06 kapasitesi 100 olduğu için 90 adet hedefi tek başına karşılayabilir; ancak risk skoru 0,31 olduğundan yönetici onayı gerekir.

## 4. Hesaplama mantığı

- Stok ömrü (Days of Supply) = Mevcut stok / Günlük tüketim.
- Güvenlik stoğuna kalan süre = max(0, Mevcut stok − Güvenlik stoğu) / Günlük tüketim.
- Hedef ek ihtiyaç = max(0, Hedef kapsama günü × Günlük tüketim − Mevcut stok).
- Tedarikçi sipariş maliyeti = Sipariş miktarı × Birim fiyat + Tedarikçi sabit nakliye bedeli.
- Kesintili tedarikçiler başlangıç önerisinde kullanılmaz.
- Hızlı, ekonomik ve dengeli tahsis planları oluşturulur. Plan skoru maliyet %40, teslimat %35, rota riski %25 ağırlıklarını kullanır. Bu, hackathon MVP'si için sezgisel ve açıklanabilir bir yaklaşımdır; matematiksel optimum garantisi değildir.
- Otonom onay için sipariş tutarı otonom limitini aşmamalı ve rota riski tanımlı risk eşiğini geçmemelidir. Eşik aşımında insan onayı istenir.

## 5. Ekipte iş bölümü

- Frontend geliştiricisi: `app.py` ekranlarını ve etkileşimleri geliştirir.
- HSD / algoritma: `decision_engine.py` hesaplarını doğrular ve geliştirir.
- YBS: `scenario.json` içindeki governance kurallarının iş anlamını doğrular; yetki matrisi ve KPI'ları tamamlar.
- Veri / entegrasyon: JSON verisini doğrular, stres testlerini çalıştırır, README ve demo akışını güncel tutar.

## 6. Önemli sınırlamalar

- Bu uygulama demo amaçlı karar destek prototipidir; gerçek satın alma emri vermez.
- Portföyün 350.000 USD acil bütçe sınırı altında optimum dağıtımı henüz yapılmamaktadır. Panel, tüm bileşenler için ekonomik planların toplamının bütçeyi aştığını gösterir.
- TEST 1A'daki tam sayı tüketim değerleri tam %40 değil, yaklaşık artış üretir.
- TEST 1B'de SUP-06'nın kapasitesi yüksek kaldığı için split-order her koşulda zorunlu değildir. Gerçek stres testi için SUP-06 kapasitesi de düşürülebilir veya risk filtresi karar kuralına eklenebilir.
