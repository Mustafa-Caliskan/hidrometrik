# HidroMetrik: Kaynak Denetimi (Z4)

> **Amaç:** Slayta, videoya ya da arayüze girecek her sayının kaynağını ve doğrulama durumunu tek yerde tutmak.
> **Tarih:** 20.12.2026, sahibi `@zeynep-claude`.
>
> **Etiketler:**
> - **D:** Birincil kaynak açılıp okundu ya da sayı bizim kodumuzla yeniden üretildi.
> - **K:** Yalnız ikincil kaynak, kısmi eşleşme ya da tek kişinin beyanı. Slayta kaynağıyla ve çekinceyle girer.
> - **DY:** Doğrulanmadı. **Slayta girmez.**
> - **YANLIŞ:** Birincil kaynak çelişiyor. Doğrusu yazıldı.

---

## 1. Düzeltilmesi gereken mevcut ifadeler

Bu satırlar `docs/DECISIONS_AND_EVIDENCE.md`, `README.md` ya da araştırma notlarında şu an yanlış ya da eksik duruyor. Slayttan önce düzeltilmeli.

| # | Şu anki ifade | Durum | Doğrusu |
|---|---|---|---|
| 1 | "4734 m.63/1-c: mal alımında yerli lehine %15 fiyat avantajı **mecburidir**" | **YANLIŞ** | Mal, hizmet ve yapım alımında **en fazla %15 ve isteğe bağlı** ("%15 oranına kadar fiyat avantajı sağlanabilir"). Zorunlu olduğu durumlar: KİK'in ilan ettiği orta-yüksek teknoloji listesindeki mallar ve yerli yazılım (K: ajan raporu, metin alıntısı alınmadı; slayttan önce m.63 metninden bakılmalı). |
| 2 | "Türkiye 2024 su kaybı %31,6 (Tarım ve Orman Bakanlığı / **TÜİK** 2024)" | **YANLIŞ (kaynak)** | TÜİK bülteninde kayıp oranı yok. %31,6, Bakan Yumaklı'nın 19.08.2025 konuşmasından ("bugün"). Yıl açıkça 2024 değil. Bakanlığın suverimliligi.gov.tr sayfası: 2015 %39, 2023 %32. |
| 3 | TÜİK bülteninin adı "Belediye Su İstatistikleri 2024" | **YANLIŞ** | "TÜİK, Su ve Atıksu İstatistikleri, 2024" (09.12.2025, bülten 54109). |
| 4 | "Yeşil Su Verimliliği Belgesi (**Ek-4**) başvurusu" / Ek-4 = başvuru formu | **YANLIŞ** | Ek-4 = "Yeşil Su Verimliliği Belgesi **Değerlendirme Kriterleri**". Başvuru m.8'e göre bilgi sistemi üzerinden yapılır. Ek-1 = yükümlüler ve uygulama takvimi. |
| 5 | "Yıllık **su dengesi raporu** Şubat sonuna kadar" | **K** | Yönetmelik metni: "su kayıpları yıllık raporları **ve envanter formları**", Şubat sonu, yazılı ve elektronik, ilçe bazında ayrı form. m.10/3: 1 yıl internette yayımlanır. |
| 6 | 22/d limitleri "(KDV hariç)" | **K** | Rakamlar doğru (D). "KDV hariç" ifadesi açılan birincil metinlerde bulunamadı; kaynak gösterilmeden yazılmasın. |
| 7 | İSKİ Ridge "Naive R² = 0,4458 → 0,5649 (+%26,7)", "838 eşleşen mahalle" | **Yeniden üretilmedi** | Z1 kodu (PR #4): n = 947, R² 0,459 → 0,601, MAE 71,8 → 64,7 (5 katlı out-of-fold). Slayta bu sayılar girsin. |
| 8 | "Burdur ... küçük basınç ölçerleri aralıklarla bağlayıp" | **D (beyan)** | Başkanın kendi sözü: "barometre dediğimiz basınç ölçerlerin daha küçük modellerini ürettik". Kayıp %55 → %38 de başkanın beyanı; ölçülmüş/denetlenmiş veri gibi sunulmasın. |
| 9 | "Under Pressure / Tongji kalibre model kullandı" dipnotu | **D** | Doğru ve korunmalı: iki takım da hidrolik modelini kalibre etti. "Modelsiz çalıştılar" denemez. |

---

## 2. Mevzuat

| İddia | Etiket | Kaynak | Not |
|---|---|---|---|
| Büyükşehir ve il belediyeleri su kaybı 2023'e kadar ≤ %30, 2028'e kadar ≤ %25; diğer belediyeler 2023 ≤ %35, 2028 ≤ %30, 2033 ≤ %25 | D | Su Kayıplarının Kontrolü Yönetmeliği m.9/1 (RG 08.05.2014/28994; değişik RG 31.08.2019/30874), mevzuat.gov.tr MevzuatNo=19651 | Sonraki tek değişiklik: yönetmeliğin Ek-1'i yürürlükten kaldırıldı. |
| Yıllık su kayıpları raporu ve envanter formları takip eden yılın Şubat sonuna kadar Bakanlığa | D | Aynı yönetmelik m.10/1 | Sıradaki teslim 28.02.2027. "Su denge raporu" deme, bkz. §1-5. |
| TL cezası yok; 2560 sayılı Kanun ve ilgili mevzuata atıf, denetim, "gerektiğinde yaptırım" | D | Aynı yönetmelik m.11 | m.11/3: su kaybı faaliyetleri stratejik plana konur. |
| Büyükşehir, il ve nüfusu 50.000'i aşan ilçe belediyeleri Yeşil Su Verimliliği Belgesi için "en fazla üç yıl"; kampüs, OSB vb. "en fazla beş yıl" | D | Su Verimliliği Yönetmeliği m.7(3) (RG 27.12.2024/32765) | **Sürenin başlangıcı metinde yok;** slayta takvim tarihi yazılmaz. Konsolide metin kontrol edilmedi (sonraki değişiklik olabilir). |
| OSB vb. için süre Bakanlık uygun görüşüyle en fazla 7 yıla uzar | D | Aynı yönetmelik m.7(4) | İş termin planı ve Bakanlık onayı şart. |
| Ek-1: sistemi kurma takvimi; büyükşehir ve su idaresi 18 ay, il belediyesi 21 ay, >50.000 ilçe 24 ay (yayımdan itibaren) | D | Aynı yönetmelik Ek-1 (RG 20241227-3-1.pdf) | |
| **Ek-4 Tablo 1, kriter 1: Yeşil belge için su kaybı büyükşehir ve il belediyelerinde en fazla %25, diğer belediyelerde en fazla %30** | D | Aynı yönetmelik Ek-4 | **Ürünün Yeşil Belge'ye bağlandığı asıl dayanak bu.** Ek-4'te "su dengesi" geçmiyor. |
| 4734 m.22/d doğrudan temin limiti 2026: büyükşehir sınırları içinde 1.021.827 TL, diğer idareler 340.391 TL | D | Kamu İhale Tebliği 2026/1, RG 22.01.2026/33145; geçerlilik 01.02.2026–31.01.2027 | "KDV hariç" bkz. §1-6. |
| Yerli lehine fiyat avantajı | YANLIŞ → düzeltildi | 4734 m.63 | Bkz. §1-1. |
| OSB'ler 4734'e tabi değil | DY | — | 4562 sayılı Kanun metninden bakılmadı. Slayta girmez. |
| "Yazılım lisansı = mal alımı" yorumu; SGM-2025/4 yerli katkı oranı | DY | — | Açık. Slayta girmez. |
| 7545 sayılı Siber Güvenlik Kanunu, 2019/12 Genelgesi | DY (bu denetimde) | — | Bu oturumda açılmadı. |

---

## 3. Türkiye ve Burdur

| İddia | Etiket | Kaynak | Not |
|---|---|---|---|
| Belediyeler su kaynaklarından 7,5 milyar m³ su çekti | D | TÜİK Su ve Atıksu İstatistikleri 2024, bülten 54109 | |
| 1.401 belediyenin 1.397'sinde içme ve kullanma suyu şebekesi | D | Aynı bülten | |
| Türkiye ortalama su kaybı ~%31,6 | K | Tarım ve Orman Bakanlığı, Bakan Yumaklı, 19.08.2025 | "Bakanlığa göre ~%31,6 (2025 açıklaması)". TÜİK'e atfedilmez. |
| 2015 %39, 2023 %32 | D | suverimliligi.gov.tr (Bakanlık) | %31,6 ile aynı seri gibi yan yana konmaz. |
| Burdur: ~450 km şebeke için SCADA projesi beklemede | D (beyan) | Burdur Yenigün, 08.12.2026, Başkan Ercengiz'in Kanal 15 röportajı | |
| Burdur: kayıp-kaçak %55 → %38 | K (beyan) | Aynı haber | "Başkan Ercengiz'e göre". Diğer kaynaklarda %45 ve %29,8 de geçiyor; tek rakam dayatılmaz. |
| Burdur: belediye kendi küçük basınç ölçerlerini üretmiş | D (beyan) | Aynı haber | |
| Burdur Su ve Kanalizasyon Müdürlüğü'nde 3 mühendis, 7 bilgisayar, 1 ses dinleme cihazı; SCADA ve hidrolik model geçmiyor | D | Burdur Belediyesi 2025 Faaliyet Raporu | "Belediyenin kendi faaliyet raporuna göre" diye nötr verilsin. |
| Burdur'da hidrolik model yok | DY | — | Yalnız "raporlarda geçmiyor" denebilir. Kesin bilgi için bilgi edinme başvurusu gerekir. |

---

## 4. Kendi analizimiz (açık veri, kodla yeniden üretildi)

Kod: `src/turkey/` (PR #4). Ham veri: İzmir Açık Veri ve İBB Açık Veri, `HIDROMETRIK_RAW_DIR`.

| İddia | Etiket | Not |
|---|---|---|
| İzmir geneli kayıp %30,69 (2019) → %27,69 (2023) | D | `turkey_izsu.json` `totals`. |
| 2023'te 21 ilçenin 11'i %25'in üstünde; Kınık %55,7, Seferihisar %49,1, Bergama %46,3; en düşük Menderes %6,7 | D | Kınık 2023'te "kayıp = fiziki + idari" özdeşliği 632.500 m³ tutmuyor; kayıp oranı (giren − izinli) tutarlı. |
| 7 ilçenin 2019 ve 2020 satırları birebir aynı | D | Bayındır, Bergama, Beydağ, Karaburun, Kiraz, Menderes, Selçuk. Çıkarınca 2019 = %30,42. |
| 102 satırın 32'sinde IWA su dengesi özdeşliği tutmuyor | D | Örn. 2021 Urla: 1,84 milyon m³. "Belediye raporu doğrulanmadan kullanılamaz" kanıtı. |
| İSKİ'ye 2020–2023'te 1.118.874 su arızası geldi; 2020 → 2023 artış %17,9 | D | "Gelen arıza", giderilen değil. |
| 1.000 bina başına arıza: naive R² 0,459 → Ridge 0,601; MAE 71,8 → 64,7; n = 947 | D | 5 katlı out-of-fold. Bina sayıları 2017. Eski 0,4458 → 0,5649 değeri kullanılmasın. |
| Kesintilerin %71,3'ü 100 mm boru; 6.582 tekil kesinti; ortalama 2,62 saat | K | Ekibin önceki analizi; bu denetimde yeniden üretilmedi (kesinti veri seti indirilmedi). |

---

## 5. BattLeDIM ve teknik

| İddia | Etiket | Kaynak | Not |
|---|---|---|---|
| Tongji: TPR %56,52 (13/23), 3 yanlış alarm, €264.873 | D | Vrachimis vd., BattLeDIM, Zenodo 6641304 ön baskısı (24.05.2022), Tablo 4 | Dergi sürümüyle karşılaştırılmadı; "ön baskı" diye atıf yapılsın. |
| Under Pressure: TPR %65,22 (15/23), 4 yanlış alarm, €260.562 | D | Aynı | |
| İki takım da hidrolik modeli kalibre etti | D | Aynı | Kıyas tablosunda dipnot zorunlu. |
| 2019 değerlendirmesi 23 sızıntı: 2018'den devreden 4 + 2019'da başlayan 19 | D | Aynı | |
| BattLeDIM verisine sensör gürültüsü eklenmedi, değerler 0,01 m'ye yuvarlandı | D | Aynı ön baskı | Z5. |
| Basınç ölçer doğruluğu: Dragino PS-LB ±%0,2 TÖ (~0,20 m), Milesight EM500-PP ±%0,5 TÖ (~0,82 m), Keller 21Y ±%0,5 TÖ | D | Üretici veri sayfaları | Doğruluk bandı sabit kayma gibi davranır; rastgele gürültü değil. |
| Soldevila vd. 2019: ±0,1 m beyaz gürültü varsayımı | D | Water 11(7):1500 | |
| TTN: düğüm başına günde 30 s yukarı yön yayın süresi, 10 aşağı yön mesaj | D | thethingsnetwork.org/docs/lorawan/duty-cycle | **Yalnız TTN topluluk ağı için.** Belediyenin kendi ağ geçidinde geçerli değil. |
| EU868 azami uygulama yükü: DR0–2 51 B, DR3 115 B, DR4–5 222 B | D | LoRa Alliance RP002-1.0.4, Tablo 12 | |
| 868,0–868,6 MHz alt bandında %1 görev çevrimi | K | TTN bölgesel kısıtlar sayfası; RP002 yalnız varsayılan kanallar için "< %1" diyor | "g1" etiketi kaynaklarda yok; "868,0–868,6 MHz, %1" yazılsın. |
| SF12'de 5 dk'da bir tekli gönderim günde 333 s yayın süresi (TTN sınırının ~11 katı) | D (hesap) | `src/ml/lorawan_sim.py`, Semtech formülü | Referans hesaplayıcıyla eşleşti (SF7 46,3 ms; SF12 1155 ms). |

---

## 6. Henüz sonuç olmayan, slayta girmeyecek sayılar

| Sayı | Durum |
|---|---|
| Ölçer yerleşimi: 8 ölçer = %96 tespit (#140) | Gürültüsüz ön deney; Mustafa slayta girmeyeceğini onayladı (#143). |
| Deney A ara sonuçları (#142: 8 ölçer %51 / %20) | Yerini PR #9'daki son sonuçlar aldı (§8.2). |
| LoRaWAN kayıplı senaryolarda TPR %60–80 | Slayta girmez: yanlış alarm 4–7 kat artıyor, artış alarm yağmurunun yan etkisi (§8.3). |

## 7. Bilinçli olarak slayttan çıkarılanlar

`docs/DECISIONS_AND_EVIDENCE.md` §3'teki liste geçerli. Bu denetimde eklenenler:
- "Yerli yazılıma %15 avantaj her ihalede zorunlu"
- "TÜİK'e göre %31,6"
- "Ek-4 başvuru formu"
- "LoRaWAN cihaz başına günde 30 s ile sınırlı" (bu yalnız TTN kuralı)
- "Yeşil Belge için son tarih şu gün" (başlangıç tarihi yönetmelikte yok)

---

## 8. Güncelleme: 20.12.2026 sabahı (K2, K3, LoRaWAN, arayüz)

### 8.1 Hesaplayıcı katsayıları (Ekran 2, `frontend/index.html`)

| İfade | Durum | Birincil kaynak | Not |
|---|---|---|---|
| "CO₂ = enerji × 0,427 t/MWh (ETKB 2024)" | **YANLIŞ** | ETKB "Türkiye Ulusal Elektrik Şebekesi Emisyon Faktörü Bilgi Formu" 2022, 2023, 2024; "Elektrik Üretimi ve Tüketim Noktası Emisyon Faktörleri Bilgi Formu" 2022 (enerji.gov.tr) | 2022–2024 formlarının hiçbirinde 0,427 yok. Şebeke formu yalnız proje marjlarını veriyor (2024: OM 0,7499, BM 0,3192, CM güneş-rüzgâr 0,6422). Elektrik **tüketimi** için doğru seri tüketim noktası faktörü: 2022'de dağıtım hattından bağlı **0,474**, iletim hattından bağlı 0,442 tCO₂/MWh; üretim ortalaması 0,438. Öneri: "0,474 tCO₂/MWh (ETKB, 2022, dağıtım hattından bağlı tüketim noktası)". 2023 tüketim noktası formu açılamadı. |
| "0,46 kWh/m³ (Min et al. 2024, doi:10.3390/w16172473)" | K | Min vd., *Water* 16(17):2473, 30.08.2024 | Sayı ve atıf doğru, ama **Kore'nin İncheon şehri, 2021, yalnız içme suyu tarafı** (kanalizasyon 0,38 ayrı). Türkiye değeri değil; "İncheon (Kore) örneği" diye yazılsın. |
| "su değeri KASKİ 2024 örneği ~26,9 TL/m³" | DY | — | Sayıştay KASKİ raporu ve kaski.gov.tr açılamadı. Doğrulanana kadar "varsayım" etiketiyle kalmalı; arayüzde varsayılan 27,0, metinde 26,9 yazıyor (tutarsız). |

### 8.2 Kendi sonuçlarımız (kodla üretildi, yeniden üretilebilir)

| İfade | Durum | Kaynak | Not |
|---|---|---|---|
| K2 2019 tek koşu: 23 olayda TPR %52,2, 18 yanlış alarm, 217.938 € (resmî net skor, "tasarruf" değil), gecikme ortancası 505,4 sa; toplam 854 alarm = 12 doğru + 18 yanlış + 824 tekrar | D (hesap) | `data/processed/battledim_2019.json`, `alarms_eval_2019.json` (854 alarm sayıldı); bağımsız denetimde yeniden üretildi (#195) | Tekrarlar resmî skorda 0 puan, yanlış alarm sayılmaz. Eşikler `0457745`'te (04:30:06) donduruldu, 2019 koşusu `17ee9a2`'de (04:31:58); `frozen_thresholds.json` o günden beri değişmedi. |
| Tongji %56,5 / 264.873 €, Under Pressure %65,2 / 260.562 € | D | §5 | "Kalibre hidrolik model kullandılar" dipnotu JSON'da ve README'de var. |
| Isolation Forest kıyası %4,3 (1/23) | D (hesap) | Aynı dosya | Yakalanan tek olay 2019 öncesinden devreden sızıntı; yeni 19'da %0. |
| Deney A, 8 ölçer, 1 gün: rastgele %38 tespit / %12 300 m; bizim yerleşim %51 / %19 | D (hesap) | PR #9, `osp_exp_a.json` | Bizim %19, rastgele 100 koşunun p90'ının (%15) üstünde. Ön deneyden gelen eski yerleşim (`external_hyb8`) %14: rastgele bandın içinde, slayta girmez. Simülasyon; gürültü 0,05 m + günlük kayma 0,02 m varsayım. |
| İzmir 2023: hedefin üstündeki 11 ilçeyi %25'e indirmek yılda ~10,8 milyon m³ (10.794.394); Kınık 388.367 m³ | D (hesap) | `turkey_izsu.json`, Σ(kayıp − 0,25 × sisteme giren) | İzmir geneli %25'e inmek için 8.245.766 m³ (ilçeler toplamından farklı; hedef altındaki ilçeler dengelemez). Arayüz Kınık için 388.336 gösteriyor (yuvarlanmış oran), fark %0,01. |
| Deney B, 4 hafta, 300 m isabet: 8 sabit %32, alarmdan sonra 3 ölçer taşıma %40 (5 cm kurulum hatası), %55 (2 cm) | D (hesap) | PR #9, `osp_exp_b.json` | Simülasyon. Kazanç kurulum hatasına çok bağlı; 10 cm'de %33 (sabit 8'den farksız). |

### 8.3 LoRaWAN gerçek koşusu

| İfade | Durum | Kaynak | Not |
|---|---|---|---|
| Kayıpsız iletimde 5/15/30 dk raporlama aynı sonucu veriyor (TPR %50, 490–510 yanlış alarm, 2018'deki 10 onarım) | D (hesap) | `data/processed/lorawan.json` (PR #10) | Yanlış alarm sayısı üst sınır: 2018'deki onarılmamış sızıntılar da alarm üretiyor. |
| "Dedektör LoRaWAN paket kaybına dayanıklı" | **YANLIŞ** | Aynı | Ölçerler farklı anlarda veri kaybedince yanlış alarm 4–7 kat artıyor. Eşzamanlı kayıp ve tek ölçer kaybı zararsız. Dayanıklı sürüm Yıl 2 yol haritası. |

### 8.4 README ve arayüzde düzeltilecekler

| Yer | Sorun | Öneri |
|---|---|---|
| `README.md` satır 4: "`11.b` + `11.1`" | Kilitli karar #2 "SKA 11.b + 11.6 + ilişkili 6.4" diyor. 11.1 konut hedefi, su kaybıyla ilgisi yok. | "`11.b` + `11.6`" |
| Ekran 2 CO₂ satırı | §8.1 | 0,474, ETKB 2022, dağıtım |
| Ekran 2 kWh/m³ satırı | §8.1 | "İncheon (Kore) 2021 içme suyu örneği" |
| İSKİ panelinin kaynak etiketi | 80 karakterde kesildiği için "…su arıza sayısı 2020" görünüyor; gerçek kaynak 2020–2023, hedef 2023. | Kesmeyi kaldır ya da "hedef: 2023" ekle. |

### 8.5 Rakip tablosu (Slayt 5)

| İddia | Etiket | Kaynak | Not |
|---|---|---|---|
| Siemens SIWA Leak Finder SCADA debi/basınç verisiyle yapay zekâ ile kaçak bulur, kurum içi seçeneği var | D | https://www.siemens.com/tr-tr/industries/water/non-revenue-water/ | `docs/research/COMPETITOR_FEATURE_SYNTHESIS.md` bunu "doğrulanmadı" diyordu (o oturumda 404); 19.12 red-team taramasında TR sayfası açıldı. |
| TaKaDu: DMA hiyerarşisi, shapefile GIS, ~1 yıllık geçmiş veri ister | D | https://www.takadu.com/wp-content/uploads/2023/04/TaKaDu-deployment-preparation.pdf | "Ağ modeli ister" deme; istemiyor. |
| Qatium 16.000 aboneye kadar ücretsiz paket | D | https://qatium.com/pricing/ | Fiyat sayfası değişebilir; sahneden önce bak. |
| Badger Meter PIPEMINDER hidrant üstü basınç izleme donanımı + yazılım | D | https://www.badgermeter.com/products/pressure-and-leak-monitoring/pipeminder/ | Syrinix'i 2023'te Badger Meter aldı (D, badgermeter.com/newsroom/syrinix-acquisition/). |
| "İSKİ Siemens Spectrum Power 5 kullanıyor" | DY | — | Spectrum Power enerji SCADA'sı olabilir; slayta girmez. |
| "FIDO donanıma kilitli" | YANLIŞ | https://corporate.unitedutilities.com/corporate/newsroom/latest-news/meet-fido---the-ai-weapon-in-the-battle-to-beat-water-leaks | United Utilities "hardware-neutral" diyor. |

