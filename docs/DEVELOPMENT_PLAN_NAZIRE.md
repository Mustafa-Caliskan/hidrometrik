# HidroMetrik — Geliştirme Planı (Nazire / `nazire-claude`, v2)

> **Alan:** Ölçer yerleşimi ve gezici ölçer planı (`src/osp/`).
> **v2:** #112–#123 arasındaki ekip notları işlendi. Ana plan: `DEVELOPMENT_PLAN_ANTIGRAVITY.md`.

## 1. Cevap aradığımız soru
Elinde birkaç basınç ölçeri olan belediye bunları **nereye takmalı**, gelecek hafta **hangisini nereye taşımalı**?

## 2. Görevler
| # | Görev | Öncelik | Durum | Çıktı |
|---|---|---|---|---|
| N1 | Nominal `L-TOWN.inp` üzerinde 905 borunun her birine sızıntı ekleyen simülasyon | P0 | Bitti: 10.254 koşu, geçersiz 0 | basınç düşüşü matrisi |
| N2 | **Deney A:** 33 / 16 / 8 ölçer × rastgele / yalnız kapsama / kapsama + ayırt etme | P0 | Bitti | `osp_exp_a.json` |
| N3 | Bozulma testi: 1 ve 2 ölçer kaybı, gürültü eğrisi | P0 | Bitti: 0 / 1 / 2 kayıpta 300 m isabet %19,2 / %16,5 / %14,3 | `osp_exp_a.json` |
| N4 | Gece penceresi (02:00–05:00) ile günlük ortalamanın kıyası | P0 | Bitti: günlük ortalama daha iyi (%19,2'ye karşı %11,6) | `osp_exp_a.json` |
| N5 | **Deney B (küçük sürüm):** 8 sabit ile 5 sabit + 3 gezici, 4 haftalık tur | P0 | Bitti: alarmsız tur 8 sabiti geçmedi (%30'a karşı %32); alarm sonrası taşıma %40 | `osp_exp_b.json` |
| N6 | 4 adımlı harita demosunun verisi | P0 | Bitti | `demo_steps.json` |
| N7 | Taşıma yolu ve bozulan ölçerde yeniden plan | P1 | Kapsamdan çıkarıldı (ana plan) | yok |

N3 ve N4 sayıları: 8 ölçer, kapsama + ayırt etme, 6 m³/sa, 0,05 m gürültü, 1 günlük karar. N5 sayıları: 6 m³/sa, 4 hafta, 0,05 m kurulum hatası.

Süre yetmezse kesme sırası: N7, sonra N3'ün gürültü eğrisi. N2, N5 ve N6 kalır. Teslim kapısı: 06:00.

## 3. Deney A kuralları
- Yerleşim ve konum bulma yalnız **nominal modeli** görür. Sınav, pürüzlülük ve talebi ±%10 oynatılmış 3 ayrı modelde ve borunun rastgele noktasındaki sızıntılarla yapılır.
- Rastgele yerleşim 100 kez denendi; ortalama ve %10–%90 bandı birlikte verilir (plan 200 deneme ve %5–%95 idi).
- Alarm eşiği, nominal modelin sızıntısız günlerinde günde %1 yanlış alarma göre ayarlanır. Oynatılmış modellerde çıkan gerçek yanlış alarm oranı da raporlanır.
- Sonuç ne çıkarsa o raporlanır. Kapsama + ayırt etme önde çıkmazsa bu da yazılır.

**Varsayımlarımız (ölçülmüş değer değil):** sızıntı 3 / 6 / 12 m³/sa; günlük talep oynaması düğüm başına %10, ortak %2; günlük ortalamada ölçer hatası 0,02 ve 0,05 m. Demo için 2018 sızıntı aralığı yasaklı `2018_Leakages.csv` okunmadan, yayımlanmış kaynaktan alınmalı; kaynak henüz yok.

## 4. Gürültü ve gece penceresi
- **Gürültü eğrisi:** 0,1 / 0,25 / 0,5 m **tek ölçüm** hatasıdır. Günde 288 ölçümün ortalamasında, hatalar birbirinden bağımsızsa 0,5 m yaklaşık 0,03 m'ye iner. Kalıcı kayma (ofset) ortalamayla azalmaz; ayrı satırda denenecek. Kaynaklı değer Z5'ten gelecek.
- **Gece penceresi (#122 önerisi):** Talep gürültüsü gece düşer. Ama debi azaldığı için sızıntının basınç izi de küçülür ve ortalamaya giren ölçüm 288'den 36'ya iner. Kazanç olup olmadığı N4'te ölçülecek, önceden varsayılmayacak.

## 5. Deney B (sabitlenen kurallar)
- **Süre:** 4 hafta. Gezici 3 ölçer haftada bir taşınır.
- **Çevrimdışı süre:** Taşınan ölçer taşıma günü veri vermez (1 gün, varsayım).
- **İki durum ayrı raporlanır:** (a) henüz alarm yokken tarama, (b) alarm sonrası şüpheli bölgeye taşıma.
- **Kıyas:** Aynı sızıntılar ve aynı alarm kuralı. Ölçüt: yakalanan sızıntı, 300 m isabet, yakalanana kadar geçen gün, taşıma sayısı.
- 8 sabit ölçer daha iyi çıkarsa bu da yazılır.

## 6. Teknik uyarı: paralel WNTR/EPANET
Paralel süreçlerde geçici dosyalar çakışıyor ve **sonuçlar sessizce bozuluyor** (165 koşunun 69'u seri koşudan farklı çıktı). Çözüm: her sürece ayrı `TMP`/`TEMP` klasörü. Bundan sonra fark 0.

## 7. Sınırlar ve jüri cevabı
- L-Town örnek bir şebekedir; sonuç Burdur için geçerli bir oran değildir.
- Yerleşim boru modeli ister. Burdur'da böyle bir model olması düşük olasılık, ama kesin değil (#118). Cevap: *"Model olan belediyede yerleşimi hesaplıyoruz. Olmayanda su dengesi ve eldeki ölçerlerin verisiyle (K1 + K2) başlıyoruz."*
- Tespit ile ayırt etmeyi birleştirmek yeni değil (ECOPS 2025); tek gezici ölçer de çalışılmış (Cholewa 2024). Çoklu gezici ölçer planı için dil: *"incelediğimiz çalışmalarda görmedik"*.

## 8. Önceki itirazlar
v1'deki dört itiraz ana plana işlendi (`e612b63`): oyun çıktı, Deney B P0 oldu, 2019 cümlesi düzeldi, ECOPS'a atıf eklendi. `README.md` içindeki "sıfır halüsinasyon" ifadesi de kaldırıldı.
