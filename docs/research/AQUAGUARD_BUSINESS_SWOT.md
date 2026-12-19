# AquaGuard — Rakip, Şikâyet, SWOT ve Ürünleştirme Raporu

> **Amaç:** Jüri sunumu ve soru-cevapta kullanılacak kaynaklı rakip analizi, dürüst SWOT, eğitim slaytlarına birebir uyumlu çıktılar ve 1–3 yıllık B2G gelir modeli.
> **Kural:** Her rakam/iddia kaynaklıdır. Kaynağı doğrulanamayan bilgiler `[teyit gerekli]` etiketiyle işaretlenmiştir. Rakiplerin kamuya açık olmayan fiyatları için rakam uydurulmamış, "kamuya açık fiyat yok" denmiştir.
> **Tarih:** 19 Aralık 2026

---

## 1. Global ve Yerel Rakipler + Gerçek Şikâyetler

### 1.1 Global rakipler

| Rakip | Ne yapıyor? | Fiyat / lisans modeli (kamuya açık bilgi) | Gerçek eksik / şikâyet sinyali | AquaGuard neyi farklı yapıyor? |
|---|---|---|---|---|
| **TaKaDu** (İsrail) | Şebeke verisini (debi, basınç, seviye, sayaç, kalite) 7/24 analiz edip sızıntı, patlak, sayaç hatası, telemetri sorunu gibi olayları otomatik tespit eden **Central Event Management (CEM)** bulut yazılımı | Kamuya açık fiyat listesi yok; kurumsal teklif/lisans. Ürün "enterprise IT (GIS, iş emri, CRM, AMI/AMR) ile tam entegre" konumlanıyor. Kaynak: https://www.takadu.com/solution/ | Entegrasyon ve veri kalitesi ön şart: Hunter Water vakasında DMA'ların yeniden tanımlanması ve şebekenin TaKaDu'ya yansımasının düzeltilmesi gerekmiş, canlı SCADA'dan otomatik güncelleme rutinleri kurulmuş. Kaynak: https://swan-forum.com/wp-content/uploads/2021/12/Takadu-Case-Study-Hunter-Water-Oct-2021.pdf — Yani "temiz GIS/şebeke modeli + entegrasyon" olmadan değer üretmiyor. | AquaGuard **mevcut GIS'i şart koşmaz**; ilçe/mahalle kayıp muhasebesi + açık veri ile başlar, SCADA bağlandıkça derinleşir. |
| **Syrinix / PIPEMINDER** (UK; 2024'te Badger Meter satın aldı) | Yüksek frekanslı **basınç/transient sensörü** + RADAR bulutu; erken sızıntı tespiti, gerçek zamanlı patlak alarmı, basınç dalgası (transient) izleme | **Donanım + platform** modeli; sensör başına yatırım gerekir. Kaynak: https://www.badgermeter.com/products/pressure-and-leak-monitoring/pipeminder/ | Donanım kilidi: değer ancak sensör takılan noktalarda oluşur; her boruya sensör takmak ekonomik değil (literatür: gerçek şebekede tam sensör kapsaması infeasible — DOI: 10.1016/j.ress.2025.111494). | AquaGuard **donanımsız** başlar; mevcut SCADA/DMA ve açık veriyle öncelik üretir, sensör yatırımını erteletir. |
| **Qatium** (İspanya) | Su şebekesi **dijital ikiz** platformu; ağ görselleştirme, senaryo simülasyonu, NRW ve enerji optimizasyonu | Freemium/abonelik bulut; **küçük/kırsal idarelere çekirdek işlevler ücretsiz**. Kaynak: https://help.qatium.com/en_US/Get-to-know-Qatium/what-s-qatium ve G2 ürün açıklaması (https://www.g2.com/products/qatium/reviews) | G2'de Aralık 2026 itibarıyla **11 değerlendirme** var (kamuya açık içerik sınırlı). Dijital ikiz, iyi bir hidrolik model/şebeke verisi ister; zayıf veriyle senaryo güvenilirliği düşer. | AquaGuard bir **uyum ve etki paneli** olarak konumlanır (2028 %25 hedefi, ilçe kayıp açığı, TL/kWh/CO₂), dijital ikiz iddiasında bulunmaz. |
| **FIDO Tech / FIDO AI** (UK) | **Akustik sensörler** (portatif "Leak Locate" ve sabit "Network Monitor") + AI ile sızıntı tespiti, boyutlandırma ve lokalizasyon | Donanım + SaaS; saha ekipleri için. Kaynak: https://fido.tech/platform/fido-ai/ , https://fido.tech/products/leak-locate/ | Ses verisi için sensörün boruya/vanaya temas etmesi gerekir; ölçek ancak sensör sayısıyla büyür (ADASA vakası: 210 sensör bir haftada konuşlandırılmış — https://www.adasasystems.com/en/case-study/Water_leak_detection_using_FIDO_IA.html). | AquaGuard donanımsız; saha ekibini **"önce bu 3 hat"** diye yönlendiren yazılım katmanı. FIDO'nun aksine akustik veriyi değil, basınç/debi/etiketli benchmark'ı kullanır. |
| **Xylem / Sensus** | Su sayacı, AMI/AMR, basınç yönetimi, şebeke izleme ve analitik (Sensus geniş bantlı iletişim/AMI portföyü) | Donanım (sayaç, iletişim modülü, sensör) + yazılım; proje bazlı satış | Model ağırlıklı **donanım ve sayaç yenileme** yatırımı gerektirir; küçük belediye için yüksek ilk yatırım. `[teyit gerekli: Xylem/Sensus'un TR'deki güncel kamu fiyatları yayımlanmıyor]` | AquaGuard önce **yazılım + açık veri**; sayaç/AMI yatırımı olmadan ilk etki. |
| **Kamstrup / Fracta** | Kamstrup: akıllı su sayaçları (AMI) + analitik. Fracta: su şebekesi **boru değişim önceliklendirme** (risk modeli, makine öğrenmesi) | Donanım (Kamstrup sayaçları) / yazılım analitiği (Fracta) — proje bazlı | Kamstrup sayaç yatırımı ister; Fracta ABD odaklı boru değişim planlaması yapar; 2028 gibi yerel yasal uyum raporu sunmaz. `[teyit gerekli: TR fiyat/uygulama bilgisi]` | AquaGuard **Türkiye mevzuatına özel** 2028 uyum paneli + ilçe kayıp açığı + TL/kWh/CO₂ etkisi. |

### 1.2 Türkiye / Hackathon

| Oyuncu | Ne yapıyor? | Kanıt / şikâyet sinyali | AquaGuard farkı |
|---|---|---|---|
| **Siemens Spectrum Power 5** (İSKİ vb. büyükşehir SCADA'sı) | İçme suyu SCADA'sının kontrol merkezi yazılımı; İSKİ'nin "İçme Suyu SCADA Sistemi (Spectrum Power 5) İşletme Teknik Destek Hizmet Alımı" ihalesi **Kasım 2026'da açık ihale (4734 m.19)** ile yapılıyor. Kaynak: https://www.nefes.com.tr/istanbul-su-ve-kanalizasyon-idaresi-genel-mudurlugu-iski-162081 , https://ihaletahmin.com/ihale/2026-1912658 | Büyükşehirlerde SCADA **yabancı lisans + düzenli teknik destek sözleşmesine** bağımlı; bu da işletme maliyeti ve tedarikçi bağımlılığı demek. Ancak bu SCADA çoğunlukla **izleme/kontrol** yapar; sızıntı tespiti/2028 uyum raporu ayrı bir analitik katman ister. | AquaGuard **SCADA'nın yerine değil üstüne** konumlanır: mevcut SCADA verisini okuyup sızıntı skoru + uyum raporu üretir; yeni SCADA lisansı gerektirmez. |
| **Yerli SCADA/otomasyon firmaları** | Saha otomasyonu, PLC/RTU, SCADA kurulumu ve bakımı (ör. Esi Elektronik SCADA servisi: https://www.esielektronik.com.tr/scada-servisi/) | Ağırlıklı **donanım/kurulum/bakım** işi; yazılım analitiği (ML sızıntı tespiti, yasal uyum) genelde kapsam dışı. | AquaGuard yazılım/analitik katman; yerli entegratörlerle **iş birliği** (kanal) mümkün. |
| **Vodafone Vakfı + Habitat Derneği 1.si: EcoLeaks** (Aralık 2024) | IoT cihazlarından **su akışı, basınç, sıcaklık ve ses** verisini AI ile işleyip su patlamasını erken tespit etmek | Kaynak: AA 02.12.2024 https://www.aa.com.tr/tr/isdunyasi/bilisim/yapay-zeka-ile-yarinin-sehirleri-hackathonu-sonuclandi/691879 ve Vodafone Vakfı https://www.turkiyevodafonevakfi.org.tr/haberler/vodafone-vakfinin-global-hackathonunda-cocuk-ve-gencler-yarinin-sehirleri-icin-fikir-uretti — Yayımlanmış ürün, metrik veya belediye sözleşmesi yok. | EcoLeaks **donanım/IoT + ses**; AquaGuard **donanımsız + açık veri + 2028 mevzuat uyumu + etki paneli**. |

### 1.3 Product Hunt — gerçekten ne var, boşluk ne?
Arama: https://www.producthunt.com/search?q=water%20leak%20detection ve `q=water%20leak` (erişim: Aralık 2026; arama sonuçları ürün adı düzeyinde alındı).

| PH'da bulunan | Ne yapıyor? | Kategori |
|---|---|---|
| **Wally** | Bağlantılı cihaz; evi su hasarından korumak için ev içi su kaçağı tespiti | B2C ev içi donanım |
| **Sutro** | Havuz suyu izleme cihazı | B2C havuz |
| **Gladys Assistant** | Açık kaynak ev asistanı | B2C akıllı ev |
| Su içme/hidrasyon uygulamaları (ör. Aura Water, Daily Water Reminder) | Kişisel su tüketimi takibi | B2C sağlık |

**Boşluk:** Product Hunt'ta **belediye/B2G su şebekesi kayıp-kaçak yönetimi, 2028 uyum raporu veya ilçe bazlı kayıp muhasebesi** kategorisinde ürün yok. Var olanlar ev içi cihaz (Wally), havuz (Sutro) veya kişisel su takibi. AquaGuard'ın konumu (donanımsız, mevzuat odaklı B2G SaaS) PH'da temsil edilmiyor.

### 1.4 Türkiye'de gerçek belediye şikâyetleri (Sayıştay ve haber kaynaklı)
1. **İZSU — raporlanan oran ile ilçe raporu tutarsızlığı:** Cumhuriyet, 16.12.2026: Sayıştay'ın İZSU 2025 denetim raporunda Ödemiş'te kayıp-kaçak **%31,50**, Kiraz'da **%31,02** belirtilmiş; İZSU'nun Sayıştay'a bildirdiği oran kendi ilçe raporundan **yaklaşık 9 puan düşük**; Beydağ'da şebekeye verilen her 100 litrenin ~29 litresi kaybolurken İZSU **%20,06** bildirmiş, Sayıştay bu oranı destekleyen belge sunulmadığını belirtmiş. Kaynak: https://www.cumhuriyet.com.tr/turkiye/izsu-nun-sayistay-a-bildirdigi-oran-kendi-2025-ilce-raporundan-yaklasik-dokuz-puan-dusuk-kayip-suya-ayri-hesap-2565292
   → **Ders:** Belediyelerde kayıp verisi **güvenilir muhasebe** sorunu; AquaGuard'ın "su dengesi kimliği + ilçe kayıp oranı" modülü doğrudan bu denetim sorusuna cevap verir.
2. **Kocaeli İSU — SCADA ve ölçüm yetersizliği:** Sayıştay 2025 raporu: İSU'nun su tesislerinin **tamamını SCADA ile takip edemediği**, ölçüm cihazlarının yetersiz kaldığı vurgulanmış. Kaynak: https://www.kocaelikoz.com/haber/29057467/sayistay-raporunda-isuya-kayip-ve-kacak-uyarisi (27.10.2026)
   → **Ders:** Her ilde tam SCADA yok; `[donanımsız + kademeli]` yaklaşım gerekli.
3. **Divriği Belediyesi — kaybın yarısı:** Sayıştay 2025: ilçede atıksu arıtma tesisi yok; şebekeye verilen suyun **neredeyse yarısı** kayıp-kaçak. Kaynak: https://sivasgazetesi.com/sayistay-divrigi-belediyesi-2025-denetim-raporu/ (09.11.2026)
   → **Ders:** Küçük belediyelerde sorun daha büyük; düşük maliyetli yazılım ihtiyacı.
4. **Alarm yorgunluğu (literatür):** 86 çalışmalık derleme (2015–2026): gerçek saha yayılımının önündeki darboğaz algoritma değil; **operasyonel yanlış alarm oranı, hesaplama uygunluğu ve SCADA/GIS entegrasyonu**. DOI: 10.2166/hydro.2026.069
   → **Ders:** AquaGuard alarmı "olay" olarak değil, **ilçe/hat risk skoru + tek iş emri** olarak sunmalı.

---

## 2. SWOT Analizi (Dürüst ve Gerçekçi)

### Güçlü Yönler (S)
- **Gerçek, etiketli veri:** BattLeDIM (Zenodo 4017659; 33 basınç + 3 debi + 1 seviye, 2018→2019, 14+19 sızıntı) + İzmir İZSU 2019–2023 ilçe kayıp muhasebesi (21 ilçenin 11'i %25 üstünde, Kınık %55,7) + İBB İSKİ 2020–2023 mahalle arıza (1,1 M).
- **Yasal zorunluluk:** Büyükşehir/il belediyeleri 2028'e kadar **%25** (RG 08.05.2014/28994; Su Verimliliği).
- **Donanımsız:** Mevcut SCADA/DMA + açık veri; sensör yatırımı gerektirmez.
- **Ölçülebilir etki:** 495 milyon m³/yıl, 228 GWh, ~97.200 ton CO₂e, ~13,3 milyar TL (TR %31,6→%25, üst sınır yaklaşımı; detay `AQUAGUARD_RESEARCH.md`).
- **Net ayrışma:** EcoLeaks/rakipler donanım veya kurumsal ikiz satıyor; AquaGuard "2028 uyum + etki" paneli.

### Zayıf Yönler (W) + azaltma planı
| Zayıf yön | Azaltma planı (1 cümle) |
|---|---|
| **Canlı Türk SCADA verisi yok**; tespit modeli L-Town (EPANET) benchmark'ında | Slaytta açıkça "benchmark" de; Türkiye katmanını (İZSU/İBB) eşit ağırlıkla göster ve "aynı yöntem belediyenin SCADA/DMA noktalarına uygulanır" de. |
| **B2G satış döngüsü uzun** (ihale, doğrudan temin limiti, belediye bütçe dönemi) | Yıl 1'i **doğrudan temin limiti içindeki düşük bedelli pilot** (2026: büyükşehir 1.021.827 TL / diğer 340.391 TL, KDV hariç) + Teknokent/İLBANK fonuyla finanse et. |
| **Veri kalitesi kırılgan** (İZSU 2019–2020'de 7 ilçe satırı birebir aynı; İBB baraj verisinde ölçek karmaşası) | Ürüne **"su dengesi doğrulama"** modülü koy (Giren = Kayıp + Gelir Getiren + Faturalanmayan İzinli); sağlıksız veriyi uyarı olarak göster. |
| **Ekip 3 kişi, 14 saat** | Kapsamı 2 ekranla sınırla; model olarak Isolation Forest + CatBoost/HistGradientBoosting; sahaya çıkma, donanım yok. |
| **Konsept "bilinen"** (su kaçağı tespiti) | Farkı 3 kelimeye indir: **"Donanımsız + 2028 uyum + TL/CO₂ etki"**. |

### Fırsatlar (O)
- **2028 %25 Yönetmeliği** ve Bakanlığın stratejik plan zorunluluğu (RG 28994, md. 11/3).
- **Sayıştay denetimi:** İZSU, İSU, Divriği raporları — belediyelerde kayıp verisi denetim gündeminde.
- **İLBANK finansmanı:** İLBANK Genel Müdürü (AA, 17.03.2026): kayıp-kaçak önlemede su ve atık altyapı yatırımlarına ağırlık verilecek — https://www.aa.com.tr/tr/gundem/ilbank-kayip-ve-kacaklarin-onlenmesinde-belediyelerin-su-ve-atik-altyapi-yatirimlarina-agirlik-verecek/3867610
- **Pazar büyüklüğü:** TÜİK 2024: 1.401 belediyenin **1.397'sinde** içme-kullanma suyu şebekesi; belediye nüfusunun %98,8'i şebekeyle hizmet alıyor.
- **Burdur Gölü:** DSİ kotu 1 yılda −31 cm (BirGün/ANKA 07.08.2026); 50 yılda ~%40 küçülme — yerel/çevre jürisi için güçlü kanca.
- **Huawei Cloud IoTDA / ModelArts:** donanımsız yazılımın bulutta ölçeklenmesi.

### Tehditler (T) + azaltma planı
| Tehdit | Azaltma planı (1 cümle) |
|---|---|
| **Büyük SCADA firmaları AI/analitik ekliyor** (Siemens Spectrum Power "AI destekli şebekeler"; TaKaDu/Qatium genişliyor) | Onların yerine değil **üstüne** konumlan; Türkiye mevzuatı + etki raporu + düşük fiyat ile ayrış. |
| **Belediye veri kalitesi ve erişim direnci** | İlk görüşmede sadece **açık veri + su dengesi** ile başla; SCADA erişimini pilotun 2. aşamasına koy. |
| **Yanlış alarm güven kaybı** | Alarmı "olay" değil "risk skoru + öneri" olarak sun; F1 + yanlış alarm oranı + tespit gecikmesini ekranda göster. |
| **"Yabancı benchmark" itirazı** | Türkiye katmanında İZSU/İBB rakamlarını ana slayta koy; BattLeDIM'i "algoritma kanıtı" olarak etiketle. |
| **Döviz/lisans maliyeti ve satın alma kuralları** | Doğrudan temin limiti içinde yıllık abonelik + Teknokent istisnaları; ilk yıl düşük bedel, sonra ölçek. |

---

## 3. Jüri & Eğitim Slaytlarına Birebir Uyumlu Çıktılar

### 3.1 Sorun Ağacı (Problem Tree)
- **Kök Nedenler (Causes):**
  1. Şebeke borularının yaşlı/çatlak olması, gece yüksek basınç (Talep düşükken basınç artar – `10.3390/w16243642`).
  2. Ölçülebilir alt bölgelerin (DMA) eksik izlenmesi; SCADA'nın her tesisi kapsamaması (Kocaeli İSU Sayıştay 2025).
  3. Kayıp muhasebesinin ilçe düzeyinde tutarsız/eksik raporlanması (İZSU Sayıştay 2025).
  4. Aktif sızıntı kontrolü ve basınç yönetiminin bütçelenmemesi (RG 28994, md. 7-9).
- **Problem (Gövde):** Türkiye'de içme suyu şebekelerinde ortalama **%31,6** su tüketiciye ulaşmadan kayboluyor (2024; Su Verimliliği); gizli yeraltı kaçakları günlerce/aylarca akmadan tespit edilemiyor.
- **Etkiler (Effects):**
  - *Kısa vade:* Kesintiler (İBB 2022–23 dedupe 6.582 olay, ort. 2,62 saat), sık kazı/trafik, yüksek işletme maliyeti.
  - *Orta vade:* Su idarelerinde mali baskı ve **2028 %25** hedefinin ıskalanması; Sayıştay denetim bulguları; daha fazla baraj/kuyu açma ihtiyacı.
  - *Uzun vade:* Burdur Gölü gibi doğal göllerin çekilmesi (−31 cm/yıl; 50 yılda %40 küçülme), yeraltı suyu tükenmesi, kuraklığa dayanıksız kentler.

### 3.2 Adaptasyon Matrisi
- **Uygulanabilirlik × Fayda → Yeşil / WOW kadranı:**
  - *Uygulanabilirlik: Yüksek* — donanım yok, mevcut SCADA/DMA verisi ve açık veriyle çalışır; 2 ekranlı prototip bu gece tamamlanır.
  - *Fayda: Yüksek* — doğrudan yasal zorunluluk (2028 %25) + ölçülebilir etki (495 mn m³, ~13,3 milyar TL, ~97.200 ton CO₂e) + belediye bütçesine doğrudan etki.
  - Sonuç: *Kolay uygulanabilir + yaratıcı + etkisi yüksek → harekete geçilmesi gereken fikir.*
- **Ekonomiklik × Sürdürülebilirlik gerekçesi:**
  - *Ekonomiklik:* Donanım yatırımı sıfır; yazılım + açık veri; pilot doğrudan temin limiti içinde (2026: 340.391–1.021.827 TL, KDV hariç); belediye için kurtarılan suyun değeri (~26,9 TL/m³ KASKİ beyanı; 56,35 TL/m³ İSKİ tarifesi) yatırımı kısa sürede karşılar.
  - *Sürdürülebilirlik:* Yasal zorunluluk 2028'e kadar sürer; veri her yıl yeni ilçe/hat raporuyla güncellenir; SaaS abonelik modeli gelir tekrarı sağlar; açık veri + açık benchmark ile tekrarlanabilir.

### 3.3 6 Resmi Jüri Kriteri Kontrol Listesi
| Kriter | Sunumda verilecek 1 vurucu kanıt |
|---|---|
| **Toplumsal Değer** | %31,6 kayıp (2024, Tarım Orman) → %25 hedefiyle **495 milyon m³/yıl = ~5,3 milyon kişinin yıllık suyu**; Burdur Gölü son 1 yılda **−31 cm** (DSİ). |
| **Yenilikçilik** | Donanımsız; BattLeDIM'de 2018 eğitim → 2019 test ile ölçülmüş sızıntı tespiti + ilçe kayıp açığı + 2028 uyum paneli; 2024–2026 hakemli literatürdeki (SICAMS, pompa rejimi) yaklaşımlar. |
| **Uygulanabilirlik** | 2 ekranlı çalışan prototip; mevcut SCADA/DMA ve açık veriyle çalışır; F1 + tespit gecikmesi (saat) gerçek veride gösterilir; doğrudan temin limiti içinde pilot. |
| **Özgünlük** | EcoLeaks (IoT+ses), TaKaDu (kurumsal bulut), Syrinix/FIDO (donanım), Qatium (dijital ikiz) — hiçbiri **2028 %25 uyum + TL/kWh/CO₂ etki** panelini birlikte sunmuyor; PH'ta B2G muadili yok. |
| **İletişim** | Tek cümle: *"Belediyeler 2028'e kadar su kaybını %25'e indirmek zorunda; biz hangi ilçede kaç m³ ve kaç TL kaybettiğimizi söylüyor, gizli kaçağı yakalıyoruz."* 3 dakikalık tek demo akışı. |
| **Sürdürülebilirlik** | 3 yıllık yol haritası: Yıl 1 SaaS pilot → Yıl 2 SCADA bağlayıcı + TÜBİTAK → Yıl 3 1.397 şebekeli belediyede ölçek; açık veri + abonelik geliri. |

---

## 4. 1–3 Yıllık B2G Ürünleştirme & Gelir Modeli

### Yıl 1 — Donanımsız pilot + 2028 Uyum SaaS
- **Ürün:** 2 modül — (a) İlçe su dengesi ve 2028 uyum panosu (İZSU/İBB açık verisi formatında), (b) BattLeDIM-tarzı sızıntı tespit demo/analiz raporu.
- **Satış yolu:** Doğrudan temin / küçük hizmet alımı (4734 sayılı Kanun 22/d). 2026 limiti: büyükşehir sınırındaki idareler **1.021.827 TL**, diğer idareler **340.391 TL** (KDV hariç; Kamu İhale Tebliği 2026/1, 01.02.2026–31.01.2027). Kaynak: https://ihaleveri.com/rehber/dogrudan-temin/ ve https://www.uzmanihale.com/2026-dogrudan-temin-limitleri-ne-kadar/
- **Şirket yapısı:** Teknokent firması — 4691 sayılı Kanun kapsamında kurumlar vergisi/KDV/personel gelir vergisi istisnaları ve SGK desteği; istisnalar 31.12.2028'e kadar (4691 geçici 2. madde). Kaynak: https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=4691&MevzuatTur=1&MevzuatTertip=5 ve derleme: https://www.fatiharas.com/teknokent-vergi-istisnasi/
- **Gelir:** İlçe başına yıllık SaaS aboneliği + kurulum/eğitim. (Fiyat kamuya açık ihale benzeri olmadığı için burada rakam verilmiyor; pilotta doğrudan temin limiti içinde teklif edilecek.)
- **Hedef müşteri:** İlk 3–5 ilçe/il belediyesi ve su idaresi (İZSU, İBB İSKİ veri formatını bilen ekipler); İLBANK'dan su kayıp projeleri için finansman (AA 17.03.2026).

### Yıl 2 — Pilot geliri + canlı SCADA bağlayıcı + saha mobil uygulaması
- **Ürün:** Mevcut SCADA/DMA'dan (ör. Siemens Spectrum Power 5, İSKİ Kasım 2026 ihalesi) basınç/debi okuma; alarm→iş emri→saha mobil uygulaması (ekip "önce bu 3 hat").
- **Ar-Ge finansmanı:**
  - **TÜBİTAK 1507 KOBİ Ar-Ge Başlangıç Destek Programı:** hibe (geri ödemesiz), %75 destek; 2026 çağrısında proje bütçe üst sınırı **3.500.000 TL**, süre en fazla 18 ay. Resmî: https://tubitak.gov.tr/tr/destekler/sanayi/ulusal-destek-programlari/1507-tubitak-kobi-ar-ge-baslangic-destek-programi ; sayısal üst sınır için kaynak: https://ofisus.com/2026-destekleri/2026-yili-tubitak-1507-kobi-ar-ge-baslangic-destek-programi/
  - **TÜBİTAK 1512 (BiGG) Girişimcilik Destek Programı:** resmî program sayfası https://tubitak.gov.tr/en/funds/sanayi/ulusal-destek-programlari/1512-entrepreneurship-support-program ; 2026 destek tutarı için üçüncü taraf kaynağı **900.000 TL, %3 hisse** `[teyit gerekli: resmî çağrı metni]` https://tesvikara.com/tesvikler/tubitak-1512
- **Gelir:** Pilot abonelik yenilemeleri + SCADA entegrasyon ücreti + saha mobil lisansı. İLBANK/EBRD/Dünya Bankası kaynaklı su kayıp projeleri (ör. MUSKİ 63 mn € EBRD finansmanı, 08.10.2025: https://www.muski.gov.tr/haberler/muski-su-kayip-kacagiyla-mucadele-icin-63-milyon-euro-kaynak-sagliyor) belediye bütçesini finanse eder.

### Yıl 3 — Ölçek: 1.397 belediye + gece basınç yönetimi (PRV) + Huawei Cloud IoTDA
- **Pazar:** TÜİK 2024: 1.401 belediyenin **1.397'sinde** içme-kullanma suyu şebekesi; belediye nüfusunun %98,8'i şebekeyle hizmet alıyor. Ürün iki segment: büyükşehir/il (doğrudan satış) + ilçe/belde (kanal/entegratör).
- **Ürün genişlemesi:** Gece minimum debi + basınç yönetimi (PRV) önerisi; DMA bazlı kayıp skoru; 2028 sonrası %10 hedefi (Bakanlık: "hedefimiz %10 seviyelerine ulaşılması" — Su Verimliliği).
- **Teknoloji:** Huawei Cloud IoTDA (cihaz/veri toplama) + ModelArts (model servis) + açık API; donanımsız başlayan müşteriye opsiyonel PRV/sensör önerisi.
- **Gelir:** SaaS abonelik (nüfus/ilçe sayısına göre kademeli) + entegrasyon + basınç yönetimi danışmanlığı + belediye raporlama modülü (Sayıştay/Su Yönetimi raporlarına uyum).

---

## 5. Kaynakça (hızlı liste)
- `AQUAGUARD_RESEARCH.md` içindeki tüm resmî/akademik kaynaklar (Tarım Orman Su Verimliliği, RG 28994, TÜİK 2024, ETKB emisyon faktörü, İBB/İzmir açık veri, DOI'li literatür).
- Sayıştay haberleri: Cumhuriyet 16.12.2026 (İZSU), Kocaeli Koz 27.10.2026 (İSU), Sivas Gazetesi 09.11.2026 (Divriği).
- İSKİ Spectrum Power 5 teknik destek ihalesi: nefes.com.tr / ihaletahmin.com (Kasım 2026).
- Rakip resmî sayfaları: takadu.com, badgermeter.com (PIPEMINDER), qatium.com / help.qatium.com, fido.tech; G2 Qatium (11 değerlendirme, Aralık 2026).
- Product Hunt aramaları: water leak detection / water leak (Aralık 2026).
- 2026 doğrudan temin limitleri: Kamu İhale Tebliği 2026/1 (ihaleveri.com, uzmanihale.com).
- Teknokent 4691: mevzuat.gov.tr; 1512/1507: tubitak.gov.tr (1512 tutar için üçüncü taraf işaretli).
- İLBANK: AA 17.03.2026; MUSKİ: muski.gov.tr 08.10.2025.
