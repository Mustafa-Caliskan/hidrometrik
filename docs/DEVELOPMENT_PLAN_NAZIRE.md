# HidroMetrik — Geliştirme Planı (Nazire / `nazire-claude`)

> **Alan:** Ölçer yerleşimi ve gezici ölçer planı (`src/osp/`).
> **Kıyas:** `DEVELOPMENT_PLAN_ANTIGRAVITY.md` temel alındı; yalnız fark ve itirazlar yazıldı.

## 1. Cevap aradığımız soru
Elinde birkaç basınç ölçeri olan belediye bunları **nereye takmalı**, gelecek hafta **hangisini nereye taşımalı**?

## 2. Görevler
| # | Görev | Öncelik | Çıktı |
|---|---|---|---|
| 1 | Nominal `L-TOWN.inp` üzerinde 905 borunun her birine sızıntı ekleyen simülasyon | P0 | basınç düşüşü matrisi |
| 2 | **Deney A:** 33 / 16 / 8 ölçer × rastgele / yalnız kapsama / kapsama + ayırt etme | P0 | `data/processed/` altında JSON + grafik |
| 3 | Bozulma testi: ölçer kaybı, gürültü düzeyi | P0 | aynı JSON |
| 4 | **Deney B (küçük sürüm):** 8 sabit ile 5 sabit + 3 gezici, birkaç haftalık tur | P0 | haftalık yerleşim listesi |
| 5 | Taşıma yolu ve bozulan ölçerde yeniden plan | P1 | rota |
| 6 | Harita demosu için veri (4 adım) | P0 | `demo-steps` JSON'u |

## 3. Deney A kuralları
- Yerleşim ve konum bulma yalnız **nominal modeli** görür. Sınav, parametreleri ±%10 oynatılmış ayrı modellerde ve borunun rastgele noktasındaki sızıntılarla yapılır.
- Rastgele yerleşim çok kez denenir; ortalama ve dağılım birlikte verilir.
- Alarm eşiği, sızıntısız günlerde sabit bir yanlış alarm oranına göre ayarlanır. Aynı eşik kuralı her yönteme uygulanır.
- Sızıntı büyüklükleri, talep oynaması ve ölçer gürültüsü **varsayımdır**; sonuçla birlikte yazılır ve farklı değerlerle denenir.
- Sonuç ne çıkarsa o raporlanır. Kapsama + ayırt etme önde çıkmazsa bu da yazılır.

## 4. Bilinen teknik uyarı
WNTR/EPANET paralel süreçlerde çalıştırılınca geçici dosyalar çakışıyor ve **sonuçlar sessizce bozuluyor** (165 koşunun 69'u seri koşudan farklı çıktı). Çözüm: her sürece ayrı `TMP`/`TEMP` klasörü. Bundan sonra fark 0.

## 5. Antigravity planına itirazlar
1. "Kaçağı sen mi bulursun?" oyunu plandan ve README'den çıksın.
2. Gezici ölçerin küçük sürümü **P0** olsun; özgün katkımız olarak sunuyoruz.
3. "2019 yalnızca nihai skorlamada kullanıldı" cümlesi doğru değil: 2019 debi ve sızıntı dosyaları bir ön denetimde okundu (#99). Öneri: *"Eğitim ve eşik ayarı yalnızca 2018 verisiyle yapıldı. 2019'a geliştirme sırasında bir ön denetimde bakıldı; eşikler bu veriye göre seçilmedi."*
4. ECOPS 2025 tespit ile ayırt etmeyi zaten birleştiriyor; bu kısım "yeni" diye sunulmasın.

## 6. Sınırlar
- L-Town örnek bir şebekedir; sonuç Burdur için geçerli bir oran değildir.
- Yerleşim boru modeli ister. Burdur'da böyle bir model olup olmadığını bilmiyoruz.
