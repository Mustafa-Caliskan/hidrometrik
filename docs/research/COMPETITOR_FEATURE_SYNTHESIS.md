# AquaGuard — Rakip Özellik Madenciliği & Farklılaşma Sentezi

> **Amaç:** 10+ ürünün resmî sayfalarından/G2/vaka kaynaklarından "alınacak altın özellikleri" çıkarıp, Burdur ölçeğindeki (450 km şebeke, SCADA bekleyen, elinde az sayıda gezici basınç ölçer olan) bir belediyeye uygun sade ürüne indirmek.
> **KAYNAK STATÜSÜ:** `[DOĞRULANDI]` = bu oturumda resmî sayfa doğrudan açıldı. `[İKİNCİL]` = yalnızca arama özeti/haber üzerinden. `[DOĞRULANMADI]` = resmî sayfa açılamadı (captcha/404/engelli) — **özellik/fiyat beyanı yapılmadı, jüride kullanmayın.**
> **Tarih:** 19 Aralık 2026

---

## 1. Ana Karşılaştırma Tablosu (doğrulanmış 10 ürün)

| # | Ürün | En güçlü / alınacak özellik (kaynaklı) | Kime hitap eder? | Küçük/orta Türk belediyesi (Burdur) neden kullanamaz? | Kurulum ön koşulu | Kaynak |
|---|---|---|---|---|---|---|
| 1 | **TaKaDu (Central Event Management)** `[DOĞRULANDI]` | Tek bulut ekranında **olay yaşam döngüsü**: sızıntı, komşu bölgeler arası su kaçağı, basınç sapması, PRV arızası, bulanıklık/klor/pH, bozuk sayaç, seviye sapması, negatif besleme; anomali ~**1 saat içinde "olay"** ilan edilir; **DMA Area View** (ILI, veri kalitesi, gece hattı, su kaybı KPI'ları); IBM Maximo, ABB Symphony Plus SCADA, Aquarius Spectrum, **Gutermann, Syrinix** entegrasyonları; "SCADA olsa da olmasa da" CEM değeri | Büyük/orta su idareleri, kontrol odası olan kurumlar | Kamuya açık fiyat yok (kurumsal teklif); değer için çok kaynaklı veri (debi+basınç+seviye+sayaç+kalite) ve iyi şebeke modeli gerekir; Türkçe/TRY yok; küçük belediyenin verisi seyrek | Çok kaynaklı veri entegrasyonu + temiz DMA/şebeke yapısı; bulut SaaS | https://www.takadu.com/solution/ |
| 2 | **Qatium (AI Water Platform)** `[DOĞRULANDI]` | **Sadeleştirilmiş deneyim:** SCADA+AMI+GIS+varlık verisini tek katmanda toplayan, "**günler içinde, aylar değil**" kurulan platform; **fizik doğrulamalı, açıklanabilir** karar desteği (sızıntı, basınç optimizasyonu, **ana hat kapatma planı**, acil müdahale); **Q dijital asistan**; **ücretsiz hesap + demo ağı veya kendi verini yükle** | Her ölçekte idare; "ücretsiz başla" diyen küçük idareler | Kamuya açık fiyat sayfası yok (demo/teklif); hidrolik zeka için **şebeke modeli** gerekir; Türkçe yok; büyükşehir ölçeğinde değer üretir | Şebeke verisi/modeli (EPANET tarzı), bulut hesap | https://help.qatium.com/en_US/Get-to-know-Qatium/what-s-qatium ; https://qatium.com/ [İKİNCİL: 250+ idare] |
| 3 | **Syrinix / Badger Meter PIPEMINDER + RADAR** `[DOĞRULANDI: ürün ailesi]` | **Hidrant-üstü yüksek frekanslı basınç + transient izleme**: **PIPEMINDER-ONE Hydrant / Standard / External / Acoustic**, **HPR-32iA Hydrant Pressure & Impulse Monitor**, PR-32A basınç kaydedici; **RADAR** basınç yönetimi yazılımı; RTU'lar (Ru-35, RS-45, Ru-32mA) | Büyük idareler, donanım bütçesi olanlar | **Donanım+kilitli ekosistem**; sensör takılan yerde değer üretir; kamuya açık fiyat yok; döviz; Burdur'un "az sayıda gezici ölçer" modeline uymaz | Sensör + RTU + RADAR platformu; basınç verisi sürekliliği | https://www.badgermeter.com/products/pressure-and-leak-monitoring/pipeminder/ |
| 4 | **FIDO AI (FIDO Tech)** `[DOĞRULANDI]` | **Akustik veriden 5 özellik:** leak/no-leak tahmini, **leak sizing** (önceliklendirme), **optimized deployment** (kör nokta bırakmayan sensör yerleşimi), **data clustering** (aynı sonucu tekrar ziyaret etmeme), **cloud correlation**; **FIDOSmart app** (sahada anlık sonuç) + **FIDO Portal** + **Ask FIDO** asistanı; model doğrulamada **%92+ doğruluk** beyanı; NB-IoT/LTE-M relay | Su idareleri + kurumsal su yönetimi | **Akustik sensör + relay donanımı** gerekir (pahalı); SaaS; Türkçe yok; kayıp tespiti için boruya temaslı sensör gerekir | Kendi akustik sensörleri + IoT relay + bulut SaaS | https://fido.tech/platform/fido-ai/ |
| 5 | **Xylem / Idrica — Xylem Vue (GoAigua)** `[DOĞRULANDI]` | **Satıcıdan bağımsız, modüler** su platformu: içme suyu, atık su, tarım, su kaynakları; **NRW azaltma, varlık ömrü, maliyet, dayanıklılık**; tüm veri kaynaklarını işler; Xylem'ın Idrica'da **çoğunluk hissesi**; **400+ su sistemi**; Valencia vakası: **650K akıllı sayaç, 1900 DMA** | Büyük su idareleri, dijital dönüşüm programları | Kurumsal platform + danışmanlık; kamuya açık fiyat yok; entegrasyon projesi aylar sürer; küçük belediye için fazla kapsamlı | Kurumsal veri entegrasyonu, SCADA/AMI, proje yönetimi | https://www.idrica.com/platform/ ; https://www.idrica.com/ |
| 6 | **Autodesk Info360 Insight** `[DOĞRULANDI]` | **Uygun fiyat + operasyonel analitik:** bulut; **su kaybı, enerji, kimyasal, uyum KPI'ları**; **olay yönetimi** (zaman çizelgesi, etkilenen müşteri, kesinti senaryosu); **SCADA/IoT/lab entegrasyonu**; **InfoWater Pro ile otomatik model kalibrasyonu**; 24/7 anomali alarmı; **yıllık 100 $ / aylık 10 $** (ABD SRP, resmî SSS), 30 gün ücretsiz deneme | Orta-büyük idareler, mühendislik ekipleri | Fiyat cazip ama **şebeke modeli + sensör verisi + GeoJSON/ArcGIS Online ağı** ve **veri bağlayıcı kurulumu** gerekir; Türkçe/yerel mevzuat raporu yok; lisans Autodesk hesabına bağlı | SCADA/IoT verisi, GeoJSON/ArcGIS ağı, veri bağlayıcı, (kalibrasyon için InfoWater Pro) | https://www.autodesk.com/products/info360-insight/overview |
| 7 | **VODA.ai** `[DOĞRULANDI]` | **Sensörsüz boru riski + logger yerleşimi:** Pipe Risk Management, **Logger Placement** (ekip/sensör konuşlandırmadan önce sistemi daraltma), Capital Planning, Condition Assessment, Lead Management, **VODA.ai Advisor** (doğal dille soru-cevap), **VODA.ai Meters**; "**kusursuz veri gerekmez**, mevcut GIS + boru özellikleri + arıza geçmişi + iş emirleriyle başlar"; değer **0–3 ay**, risk skorları **3–6 ay**; ISO 27001; ABD'de barındırma; 1M mil boru, 2M servis hattı | ABD/İngilizce çalışan idareler; orta-büyük | **Fiyat özelleştirilmiş teklif** (kamuya açık değil); İngilizce/ABD barındırma; Türkiye mevzuatı (2028) yok; küçük belediye için veri hazırlama danışmanlığı gerekir | Mevcut GIS + boru özellikleri + arıza/iş emri geçmişi; bulut | https://voda.ai/ |
| 8 | **Envest — Koru1000** `[DOĞRULANDI]` | **Sadece su için** web tabanlı yönetim (klasik SCADA'nın ötesi): pompa verim analizi, yeraltı su seviyesi kontrolü, maliyet analizi, **otonom çalışma**, üretim/tüketim kapasite analizi, gerçek zamanlı veri, uzaktan kontrol; **modüler PLC/RTU + GSM router**; kuyu, terfi, depo, klorlama, atık su, **basınç kontrol odası** | Türk belediyeleri ve tesisleri | **Donanım kontrolörü + saha otomasyonu** gerektirir (SCADA benzeri kurulum); **sızıntı ML tespiti / 2028 uyum raporu** odaklı değil; daha çok tesis/istasyon yönetimi | Envest kontrol cihazları + GSM router + saha ekipmanı | https://www.envest.com.tr/ |
| 9 | **Siemens Spectrum Power 5 (İSKİ SCADA'sı)** `[İKİNCİL]` | Büyükşehir içme suyu **SCADA/kontrol merkezi**; İSKİ "İçme Suyu SCADA Sistemi (Spectrum Power 5) İşletme Teknik Destek Hizmet Alımı" açık ihale (4734 m.19, Kasım 2026) | Büyükşehirler | **İzleme/kontrol** yapar; **sızıntı tespiti ve 2028 uyum raporu ayrı analitik katman** ister; yabancı lisans + teknik destek sözleşmesi; Burdur'un SCADA'sı yok/bekliyor | SCADA altyapısı + lisans + destek sözleşmesi | https://www.nefes.com.tr/istanbul-su-ve-kanalizasyon-idaresi-genel-mudurlugu-iski-162081 ; https://ihaletahmin.com/ihale/2026-1912658 ; https://www.siemens.com/tr-tr/products/spectrum-power/spectrum-power-5/ |
| 10 | **EcoLeaks (Vodafone Vakfı + Habitat, 2024 1.si)** `[DOĞRULANDI]` | **IoT cihazlarından su akışı, basınç, sıcaklık ve ses** verisini AI ile işleyip **su patlaması tespiti**; erken uyarı, su kaybı azaltma, bakım optimizasyonu | Hackathon prototipi; genç takım | **Yayımlanmış ürün, metrik, fiyat veya belediye sözleşmesi yok**; donanım/IoT eksenli; Türkiye mevzuat katmanı yok | IoT sensör donanımı (prototip) | https://www.aa.com.tr/tr/isdunyasi/bilisim/yapay-zeka-ile-yarinin-sehirleri-hackathonu-sonuclandi/691879 ; https://www.turkiyevodafonevakfi.org.tr/haberler/vodafone-vakfinin-global-hackathonunda-cocuk-ve-gencler-yarinin-sehirleri-icin-fikir-uretti |

### 1.1 Doğrulanamayanlar (jüride kullanmayın, önce resmî sayfadan teyit edin)
| Ürün | Durum | Not |
|---|---|---|
| **Siemens SIWA Leak Finder** | `[DOĞRULANMADI]` | Siemens SIWA portföyünde sızıntı tespiti modülü olduğu bilinir; bu oturumda denenen tüm siemens.com URL'leri 404 döndü. Özellik/fiyat yazılmadı. |
| **Gutermann ZONESCAN** | `[DOĞRULANMADI]` | gutermann-water.com captcha ile kapalı. Yalnızca TaKaDu'nun doğrulanmış entegrasyon listesinde adı geçiyor (akustik sızıntı tespiti tedarikçisi). Özellik/fiyat yazılmadı. |
| **Fracta** | `[DOĞRULANMADI]` | fracta.com alan adı artık bir kart koleksiyonu platformuna ait; su analitiği sayfası bu oturumda doğrulanamadı. Sensörsüz risk kanıtı için **VODA.ai** (doğrulandı) kullanılabilir. |
| **GASKİ NPM-AI** | `[DOĞRULANMADI]` | Resmî GASKİ/Gaziantep kaynağı bu oturumda açılamadı (arama motorları captcha). Jüride iddia etmeyin. |
| **ENELSAN / Baylan ekosistemi** | `[DOĞRULANMADI]` | enelsan.com.tr ve baylan.com.tr erişilemedi (422). Türk sayaç/otomasyon ekosistemi olduğu biliniyor; özellik/fiyat yazılmadı. |

> **Not:** TaKaDu sayfası doğrulanmış entegrasyon listesinde **Gutermann** ve **Syrinix**'i birlikte anıyor — bu iki markanın akustik/basınç sensörü tedarikçisi olduğunun dolaylı doğrulamasıdır, ürün özellikleri değil. (https://www.takadu.com/solution/)

---

## 2. "Burdur" Gözlüğü: Neden hiçbiri bugün kullanılamıyor?
Burdur profili (senaryo): ~450 km şebeke, SCADA projesi henüz yok/bekliyor, elinde **az sayıda gezici basınç ölçer** var, bütçe doğrudan temin ölçeğinde.

| Ürün | En büyük engel | AquaGuard'ın cevabı |
|---|---|---|
| TaKaDu, Qatium, Idrica/Xylem Vue, Info360 | **Sürekli veri + şebeke modeli + kurumsal entegrasyon** ister; fiyat teklifle | Sensörsüz/az veriyle başla; sadece 2 ekran |
| Syrinix, FIDO, Envest | **Donanım** (sensör/RTU/kontrolör) şart | Faz 1'de donanım yok; gezici ölçer rotası öner |
| VODA.ai | Portal/İngilizce/ABD barındırma; 2028 yok | Türkçe, İZSU/İBB formatı, 2028 uyum + Sayıştay mantığı |
| Autodesk Info360 | Ucuz ($100/yıl) ama **SCADA/IoT + GeoJSON ağ + model** ön koşulu | Önce risk raporu (Faz 1), sonra SaaS (Faz 2) |
| EcoLeaks | Ürünleşmemiş prototip; donanım | Yayınlanmış veri + mevzuat katmanı |

---

## 3. "Hepsinin En İyisi + Bizim Üstüne Koyduğumuz" Sentez

### 3.1 Alınacak 5 altın özellik (sadeleştirilmiş hâliyle)
| # | Kimden | Alınacak özellik | Bizde nasıl sadeleşir? |
|---|---|---|---|
| 1 | **Qatium** | Sade harita + açıklanabilir karar (fizik doğrulamalı, "günler içinde" hissi) + sohbet asistanı | İki ekran, tek harita; "bu ilçe neden riskli?" için 3 satır gerekçe; LLM sadece rapor/sohbet katmanı |
| 2 | **Autodesk Info360 Insight** | **Su kaybı KPI + uyum raporu + olay zaman çizelgesi**; 100 $/yıl gibi erişilebilir fiyat açıklığı | İlçe su dengesi (IWA: Giren = Kayıp + Gelir Getiren + Faturalanmayan İzinli) + **2028 %25 uyum skoru** + TL/kWh/CO₂ |
| 3 | **FIDO AI** | **Optimized deployment** (sensör nereye → kör nokta yok) + **saha app'i ile anlık geri bildirim** + saha ekibini tekrar ziyaretten kurtaran **data clustering** | **Gezici basınç ölçerler için rota/durak önerisi** (hidrant/vanа odası); saha ekibi "bu noktaya ölçer koy / bu hatta bak" listesi |
| 4 | **VODA.ai** | **Sensörsüz boru arıza riski** + **Logger Placement** + "**kusursuz veri gerekmez**, mevcut arıza/iş emri geçmişiyle başla" | İBB 1,1 M arıza + İZSU ilçe kayıp verisiyle **mahalle/ilçe risk skoru**; veri yoksa "su dengesi şablonu" |
| 5 | **TaKaDu** | **DMA görünümü** (ILI/gece hattı/veri kalitesi KPI'ları) + **olay yaşam döngüsü** (tespit→öncelik→iş emri→kapanış) | Basit DMA kartı: gece hattı, kayıp oranı, veri kalitesi uyarısı; olay yoksa bile "riskli hat" iş emri |

### 3.2 Bizim 3 ana farkımız (hiçbirinde yok / Türkiye'de zayıf)
1. **2028 %25 Uyum & Şeffaf Denetim Katmanı:** Hiçbir global ürün Türkiye'nin *İçme Suyu Temin ve Dağıtım Sistemlerindeki Su Kayıplarının Kontrolü Yönetmeliği* (RG 08.05.2014/28994) hedeflerini, **ilçe su dengesi kimliğini** ve Sayıştay'ın aradığı belge tutarlılığını tek panelde vermiyor. (İZSU örneği: Sayıştay, bildirilen oranı kendi ilçe raporundan ~9 puan düşük buldu — Cumhuriyet 16.12.2026.)
2. **Gezici Basınç Ölçer + Sensörsüz Giriş:** VODA.ai'de "logger placement" var ama ABD/İngilizce ve sürekli model varsayımıyla; FIDO/Syrinix kendi donanımını satar. **Az sayıda taşınabilir basınç ölçeri olan Türk ilçe belediyesi için "hangi hidranta bu hafta koy" + "hangi mahalleye ekip git"** rotası bizde.
3. **"Ceza" Değil "Teşvik + Hibe Doğrulama" Katmanı:** İLBANK (AA 17.03.2026: su kaybı yatırımlarına ağırlık) ve Bakanlık (iş termin planları) için **performans kanıtı** üreten üst ölçek; belediyeye "denetimde belgen hazır, kredin hızlanır" diye satılır. Global ürünlerin hiçbirinde Türkiye hibe/denetim entegrasyonu yok. (Detay: `AQUAGUARD_BUSINESS_MODEL.md` Faz 4.)

---

## 4. Bu Gece MVP'ye Girecekler (Must-Have) vs Yıl 2–3 (Next)

### Must-Have (bu gece — kapsam şişmesin)
| Özellik | Kaynak esin | Neden MVP'de? |
|---|---|---|
| **Ekran 1:** İlçe/mahalle risk haritası + **2028 %25 açığı** (İZSU 2023: 21 ilçenin 11'i hedef üstü; Kınık %55,7) | VODA.ai risk + Info360 uyum KPI + TaKaDu DMA görünümü | Tek bakışta "sorun nerede, yasal açık kaç puan" |
| **Ekran 2:** L-Town 2019 oynatma: **eşik kuralı vs ML** (F1 + tespit gecikmesi saat) + kırmızı segment + iş emri | TaKaDu olay yaşam döngüsü + FIDO saha geri bildirimi (sadeleşmiş) | "Veri → Model" kanıtı; jürinin gördüğü tek ML anı |
| **Su dengesi doğrulama satırı** (Giren = Kayıp + Gelir Getiren + Faturalanmayan İzinli) + veri kalitesi uyarısı | Info360/IWA + TaKaDu veri kalitesi | 2019–2020 kopya satır / eksik veri gerçek sorunu; jüriye "veri temizliği" kanıtı |
| **Etki sayacı:** kurtarılan m³, TL (26,9 TL/m³ KASKİ; 56,35 TL/m³ İSKİ), kWh, ton CO₂e, kişi eşdeğeri | Info360 KPI + `AQUAGUARD_RESEARCH.md` formülleri | "Toplumsal değer" ve "sürdürülebilirlik" kriterine sayı |
| **1 cümlelik sohbet/rapor kutusu** (LLM sadece açıklama) | Qatium "Q" + VODA Advisor + FIDO Ask FIDO | Etkileşimli arayüz kriteri; modelde değil rapor katmanında LLM |

### Next (Yıl 2–3 — MVP'ye sokma)
- **Gezici basınç ölçer rotası** (hidrant/vanа odası önceliklendirme) — FIDO optimized deployment'ın taşınabilir sensör versiyonu.
- **Canlı SCADA/DMA bağlayıcı** (Spectrum Power 5, RTU, LoRaWAN/NB-IoT) + LoRaWAN hidrant sensörü (OEM).
- **PRV / gece basınç yönetimi önerisi** (Syrinix RADAR + TaKaDu PRV arıza tespiti esini).
- **DMA kartı:** gece hattı, ILI benzeri kayıp göstergesi, veri kalitesi skoru (TaKaDu).
- **Saha mobil uygulaması** (iş emri, foto, geri bildirim döngüsü) — FIDO FIDOSmart esini.
- **Bakanlık/İLBANK doğrulama portalı** (Faz 4).
- **Akustik/iğne ile lokalizasyon** — FIDO/Syrinix seviyesine girmeden, yalnızca "şu 3 hat" önceliği.

### Bilinçli olarak YAPMAYACAKLARIMIZ
- Dijital ikiz / tam hidrolik simülasyon (Qatium/Info360 ligi) — model ve veri yok.
- Akustik korelasyon / sensör donanımı iddiası (FIDO/Syrinix ligi) — bu gece donanım yok.
- "SCADA yerine geçeriz" — TaKaDu bile "SCADA tamamlayıcısı" diyor; biz **SCADA üstü analitik** olarak konumlanırız.

---

## 5. Kaynakça (bu dosyada doğrudan açılanlar)
1. TaKaDu CEM: https://www.takadu.com/solution/
2. Qatium: https://help.qatium.com/en_US/Get-to-know-Qatium/what-s-qatium
3. Badger Meter PIPEMINDER: https://www.badgermeter.com/products/pressure-and-leak-monitoring/pipeminder/
4. FIDO AI: https://fido.tech/platform/fido-ai/
5. Idrica / Xylem Vue (GoAigua): https://www.idrica.com/platform/ ve https://www.idrica.com/
6. Autodesk Info360 Insight: https://www.autodesk.com/products/info360-insight/overview
7. VODA.ai: https://voda.ai/
8. Envest Koru1000: https://www.envest.com.tr/
9. EcoLeaks (AA): https://www.aa.com.tr/tr/isdunyasi/bilisim/yapay-zeka-ile-yarinin-sehirleri-hackathonu-sonuclandi/691879 ; Vodafone Vakfı: https://www.turkiyevodafonevakfi.org.tr/haberler/vodafone-vakfinin-global-hackathonunda-cocuk-ve-gencler-yarinin-sehirleri-icin-fikir-uretti
10. Siemens Spectrum Power 5 (ürün sayfası): https://www.siemens.com/tr-tr/products/spectrum-power/spectrum-power-5/ ; İSKİ ihalesi: https://www.nefes.com.tr/istanbul-su-ve-kanalizasyon-idaresi-genel-mudurlugu-iski-162081
11. İZSU Sayıştay haberi: https://www.cumhuriyet.com.tr/turkiye/izsu-nun-sayistay-a-bildirdigi-oran-kendi-2025-ilce-raporundan-yaklasik-dokuz-puan-dusuk-kayip-suya-ayri-hesap-2565292
12. İLBANK açıklaması (AA, 17.03.2026): https://www.aa.com.tr/tr/gundem/ilbank-kayip-ve-kacaklarin-onlenmesinde-belediyelerin-su-ve-atik-altyapi-yatirimlarina-agirlik-verecek/3867610
13. Kendi analizlerimiz: `AQUAGUARD_RESEARCH.md`, `battledim_report.json`, `data_cache/`
