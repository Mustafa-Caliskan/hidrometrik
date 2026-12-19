# AquaGuard — Teknik Sensör Rehberi + 4 Fazlı Büyüme & Gelir Modeli

> **Kural:** Uydurma rakam yok. Fiyatı kamuya açık listelenmemiş kalemlerde "kamuya açık fiyat doğrulanamadı / teklifle alınmalı" yazıldı. Kaynağı olmayan teknik iddialar `[genel mühendislik bilgisi]` etiketiyle işaretlendi.
> **Tarih:** 19 Aralık 2026

---

## 1. Su Şebekesi Sensörleri Nasıl Çalışır? (Jüriye 1 Dakikalık Sade Özet)

### 1.1 Basınç Transdüseri
- **Prensip:** Piezorezistif diyafram — su basıncı paslanmaz çelik diyaframı esnetir, diyaframdaki direnç köprüsü değişir, elektronik bunu **4–20 mA** (veya 0–10 V / RS485) sinyale çevirir. 4 mA = 0 bar, 20 mA = ölçüm aralığının üst sınırı; kablo koparsa akım 0'a düşer, sistem "sensör yok" der (bu yüzden 4–20 mA endüstride standarttır). `[genel mühendislik bilgisi; örnek ürün: Hydrotechnik PR190 4–20 mA, 10–30 VDC, IP68 — https://www.hydrotechnik.co.uk/pr190-ht-pd-pressure-transducer-ip68-15m-4-wire-moulded-cable ; Sendo SS635 piezorezistif, 4–20 mA/0–10 V — https://sendo-sensor.com/product/waterproof-pressure-sensor-ss635/ ]`
- **Nereye takılır?** Şebekede **yangın hidrantı** (en pratik nokta: vana/hidrant ağzına te veya adaptörle, boru kesmeden), **vana odası**, **DMA girişi**, terfi merkezi çıkışı, depo giriş/çıkışı. Hidrant üstü uygulaması için hazır IoT ürünleri var: örn. MD-S952 IP68 pilli IoT yangın hidrantı monitörü (basınç, düşük/yüksek basınç alarmı, eğim, GPS, düşük pil alarmı) — https://www.meokonint.com/md-s952-ip68-battery-powered-iot-fire-hydrant-monitor-for-municipal-water-pipeline-pressure-alarm-system-product/
- **Kaç bar ölçer?** İçme suyu şebekesinde tipik çalışma **0–10 bar** ile **0–16 bar** arasındadır; yönetmelikteki "optimum işletme basıncı 60 mSS'yi aşmamalı" (≈5,9 bar) tanımıyla uyumlu olarak 0–10 bar veya 0–16 bar aralığı seçilir. Kaynak: RG 08.05.2014/28994, Madde 4/1-l ve Madde 7/3-f — https://www.resmigazete.gov.tr/eskiler/2014/05/20140508-1.htm ; örnek IP68 10 bar 4–20 mA ürün: https://www.sensorsone.com/ip68-10bar-4-20ma-water-pressure-transmitter/
- **Pil ömrü:** Pilli IoT basınç vericilerinde üretici beyanları **5–10 yıla kadar** çıkar, ancak bu **raporlama sıklığına** bağlıdır: 5 dakikada bir gönderim, aylık/saatlik gönderime göre pili kat kat hızlı tüketir. Örnek üretici beyanı: ROSSMA P-METER LoRaWAN/NB-IoT, **10 yıla kadar pil** — https://rossma.ru/en/products/rossma-p-meter-2/ . 5 dk'lık sürekli akış için genelde harici güç (RTU/şebeke) veya büyük pil + olay-temelli gönderim tercih edilir. `[genel mühendislik bilgisi]`
- **Yaklaşık maliyet:** Kamuya açık listeleme fiyatı **bu araştırmada doğrulanamadı**; AliExpress/B2B'de IP68 4–20 mA transdüserler düşük maliyetli, markalı endüstriyel ürünler daha pahalı (bkz. yukarıdaki ürün sayfaları — fiyat sayfa içeriğinde görünmedi). **Slaytta TL rakamı vermeyin**; "tedarikçi teklifiyle netleşir" deyin.
- **AquaGuard için anlamı:** Hidrant üstü basınç sensörü **boru kesmeden** dakikalar içinde takılır; şebekede basınç düşüşü = o hattın üstünde sızıntı/patlak şüphesi.

### 1.2 Debimetre
| Tip | Nasıl çalışır? | Montaj | Yaklaşık maliyet (kamuya açık kaynak) |
|---|---|---|---|
| **Elektromanyetik** | Faraday indüksiyonu: iletken sıvı manyetik alandan geçerken oluşan gerilim hızdan hesaplanır | **Boru kesilir / flanşla araya takılır**; hat durdurma gerekir | Fiyat aralığı bu araştırmada doğrulanmadı (`[teklifle]`) |
| **Kelepçeli (clamp-on) ultrasonik** | İki transdüser borunun dışına kelepçelenir; ses dalgası akış yönünde ve ters yönünde gönderilir, **geçiş süresi farkı** akış hızını verir | **Boru kesilmeden**, dıştan; hat çalışırken takılabilir | **Clamp-on transit-time su sayaçları: ~470–2.000 USD FOB**; taşınabilir kitler ~200–9.999 USD; sabit sistemler 4.000 USD üzeri — https://www.sourcebyspec.com/news/ultrasonic-flowmeter-price-and-cost-guide-2026-clamp-on-vs-inline-transducer-cos.html ve https://bcstgroup.com/clamp-on-ultrasonic-flow-meter-price/ (taşınabilir ~500 USD'den endüstriyel 10.000 USD üzerine) |

- **AquaGuard için anlamı:** DMA girişine **clamp-on debimetre** ile boru kesmeden "gece minimum debisi" izlenebilir; ama her DMA'ya debimetre pahalıdır. Bu yüzden Faz 1'de **hangi noktalara sensör konacağını** biz seçeceğiz (bkz. Faz 1).

### 1.3 Veri Aktarımı: RTU / LoRaWAN / NB-IoT → SCADA
- **Zincir:** Sensör (4–20 mA / RS485) → **RTU / veri kaydedici (logger)** → kablosuz (LoRaWAN veya NB-IoT) veya GSM/SCADA hattı → merkez sunucu/SCADA.
- **RTU nedir?** Sahadaki sensör sinyalini okuyup paketleyen, gerekirse yerel hafızaya yazan ve merkeze ileten birim. Kablolu SCADA'da (ör. Spectrum Power 5 gibi) saha RTU'ları merkeze basınç/debi/seviye taşır; yeni nesilde aynı işi **LoRaWAN** (kendi gateway'in, pil dostu, uzun menzil) veya **NB-IoT** (operatör şebekesi, SIM'li, gateway kurulumu yok) yapan pilli cihazlar kullanılıyor. Bu iki seçeneğin pil ömrü/kapsama/TCO karşılaştırmaları için 2026 kaynakları: https://www.ellenex.com/post/lorawan-vs-nb-iot-industrial-monitoring ve https://chinaheimayi.com/nb-iot-vs-lorawan-water-meter/
- **5 dakikalık ölçüm merkeze nasıl ulaşır?** Cihaz her 5 dakikada basınç örneği alır; ya her örneği anında gönderir (pil/veri maliyeti yüksek) ya da **sıkıştırıp periyodik paketler** (ör. 5 dk örnekleri 15 dk–1 saatte bir toplu) gönderir. BattLeDIM'deki gibi 5 dakikalık tam çözünürlük, sabit güçlü/kablolu sayaç düzeninde tipiktir; pilli sahada genelde "olay anında hemen gönder (alarm) + normalde seyrek rapor" tercih edilir. `[genel mühendislik bilgisi]`
- **İnternet/elektrik kesilirse ne olur?**
  - RTU/logger **yerel hafızaya (store-and-forward)** yazar; bağlantı gelince biriken veriyi gönderir. `[genel mühendislik bilgisi]`
  - Elektrik kesilirse **pilli cihaz/pilli RTU** çalışmaya devam eder; şebeke beslemeli RTU'da UPS/pil yedeği yoksa veri kaydı durur. `[genel mühendislik bilgisi]`
  - Veri boşluğu (NaN) = "ölçülmedi" demektir; AquaGuard'da **0 ile boşluk ayrımı** ve uzun boşlukta "sensör kesintisi" bayrağı zorunludur (eğitim slaytı kuralı: `0 ≠ boş`).

### 1.4 Neden tek başına sensör yetmez?
- **Ham sayı soru sormaz:** 47,3 m'lik basınç "normal mi, düşük mü?" cevabını ancak **geçmiş + komşu sensörler + saat/gün + mevsim** birlikte söyler. BattLeDIM'de bile 2019'un %100'ünde bir sızıntı aktif; "şu an basınç X" demek yetsiz.
- **Gerçek şebekede sensör seyrektir:** BattLeDIM L-Town'da **905 boruya karşı 33 basınç + 3 debi + 1 seviye** sensörü var (kendi analizimiz, `battledim_report.json`). Literatür de tam kapsamanın ekonomik olmadığını söylüyor: DOI `10.1016/j.ress.2025.111494`; sensör sayısı ve ölçüm doğruluğu tespit performansını en çok belirleyen iki faktör: DOI `10.1016/j.watres.2026.127199`.
- **Asıl darboğaz algoritma değil:** 86 çalışmalık derleme (2015–2026): sahaya yayılımı engelleyen şey **yanlış alarm oranı, hesaplama uygunluğu ve SCADA/GIS entegrasyonu** — DOI `10.2166/hydro.2026.069`.
- **Sonuç:** Değer = **doğru yere konmuş az sensör + ML + anlamlı iş emri**. AquaGuard'ın iddiası sensör satmak değil; **"sensör nereye konmalı + gelen sayıdan ne anlamalı"** sorusunu çözmek.

---

## 2. İlk Etap Pazara Giriş: Küçük Belediyeler + Büyük Siteler / OSB / Üniversite Kampüsleri

**Neden büyükşehir ihalesini beklemek yerine önce kampüs / OSB / büyük site / küçük-orta ilçe belediyesi?**

1. **Satın alma hızı:** 4734 sayılı Kanun 22/d **doğrudan temin limiti** 2026'da büyükşehir sınırındaki idareler için **1.021.827 TL**, diğer idareler için **340.391 TL** (KDV hariç, 01.02.2026–31.01.2027; Kamu İhale Tebliği 2026/1). Küçük/orta idare ve kampüs yönetimi bu limit içinde **ilan/ihale beklemeden** yıl içinde karar verebilir. Kaynak: https://ihaleveri.com/rehber/dogrudan-temin/ , https://www.uzmanihale.com/2026-dogrudan-temin-limitleri-ne-kadar/
2. **Özel sektör/kampüs kararı hızlı:** OSB müdürlüğü, üniversite rektörlüğü (ör. MAKÜ kampüsü gibi bir kampüs), büyük site/Avm yönetimi tek kurul kararıyla pilot açar; büyükşehirde ihale + teknik şartname + komisyon süreci aylar sürer. *(MAKÜ kampüsünün su tüketim verisi bu araştırmada doğrulanmadı; pilot adayı olarak önerilir.)*
3. **Veri erişimi kolay:** Kampüs/OSB'nin **tek sayaç + tek dağıtım ağı** vardır; abone/fatura verisi ve saha erişimi hızlı alınır. Büyükşehirde veri 30+ ilçeye dağılmıştır.
4. **Referans ve vaka:** Kampüs pilotu "gerçek saha kanıtı" üretir; belediyeye satışta "X kampüsünde %Y kaçak bulundu" cümlesi ihale şartnamesine girer.
5. **Teknokent / Ar-Ge kalkanı:** Teknokent firması 4691 kapsamında vergi istisnası + SGK desteği alır (31.12.2028'e kadar; 4691 geçici 2. madde — https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=4691&MevzuatTur=1&MevzuatTertip=5). Ayrıca **TÜBİTAK 1507** (KOBİ Ar-Ge Başlangıç, %75 hibe, proje bütçe üst sınırı 3.500.000 TL, en fazla 18 ay — https://tubitak.gov.tr/tr/destekler/sanayi/ulusal-destek-programlari/1507-tubitak-kobi-ar-ge-baslangic-destek-programi ve https://ofisus.com/2026-destekleri/2026-yili-tubitak-1507-kobi-ar-ge-baslangic-destek-programi/) ile saha denemesi finanse edilir.
6. **Küçük belediyede ihtiyaç daha büyük:** Sayıştay 2025: Divriği'de şebekeye verilen suyun neredeyse yarısı kayıp (https://sivasgazetesi.com/sayistay-divrigi-belediyesi-2025-denetim-raporu/), Kocaeli İSU'da tüm tesisler SCADA'da değil (https://www.kocaelikoz.com/haber/29057467/sayistay-raporunda-isuya-kayip-ve-kacak-uyarisi). Yani küçük idare "donanımsız, düşük maliyetli" çözüme en aç müşteri.

**Önerilen ilk 5 pilot adayı (sırayla):** 1) MAKÜ kampüsü (yerel, görünürlük), 2) Burdur OSB / büyük süt-soğuk hava tesisi (OSB), 3) Burdur merkez ilçe + küçük ilçe belediyesi (doğrudan temin), 4) Isparta küçük ilçe (elma soğuk hava depoları bölgesi), 5) İzmir kırsal ilçeleri (İZSU verisiyle uyumlu; Kınık/Seferihisar gibi %50 üstü ilçeler).

---

## 3. 4 Fazlı Ürünleştirme & Gelir Yol Haritası

### Faz 1 (0–6 Ay) — Sensörsüz Giriş: "Riskli Bölge + Sensör Nereye Takılmalı?"
- **Alıcı:** Küçük/orta ilçe belediyesi (su işleri müdürlüğü), kampüs/OSB teknik işler, büyük site yönetimi.
- **Ürün:**
  1. Mevcut arıza/fatura/kesinti verisiyle **ilçe-mahalle risk skoru** (İBB 1,1 M arıza + İzmir İZSU ilçe kayıp verisiyle kalibre edilmiş model; İZSU 2023: 21 ilçenin 11'i %25 üstünde).
  2. **Optimal sensör yerleşimi (sensor placement):** şebeke topolojisi + geçmiş arıza + basınç duyarlılığı ile "en az sayıda sensörün en çok bilgi vereceği" noktaları önerme (hidrant/vanа odası koordinatlarıyla). Literatür dayanağı: sensör sayısı/konumu tespit gücünü belirler — DOI `10.1016/j.watres.2026.127199`; risk tabanlı sensör yerleşimi örneği — DOI `10.3390/su16125246`.
- **Gelir:** Tek seferlik **"Risk & Sensör Yerleşim Raporu"** (doğrudan temin limiti içinde, ör. 340.391 TL altı küçük idare); ardından yıllık izleme raporu. Donanım satışı yok.
- **Risk:** Belediyede yeterli arıza/fatura verisi olmaması → **azaltma:** açık veri + saha sayımı; veri seti formatını (su dengesi kimliği) biz sağlarız.
- **Başarı metriği:** Pilot sayısı (hedef 1–3), "rapor sayesinde tespit edilen riskli nokta" sayısı, doğrudan temin ile satış.

### Faz 2 (6–18 Ay) — Yazılım SaaS: AquaGuard ML Erken Uyarı
- **Alıcı:** Faz 1 pilotları + su idaresi (İSKİ/İZSU ölçeğinde daire), OSB/kampüs.
- **Ürün:** Mevcut/yeni sensörlerden (RTU/SCADA veya LoRaWAN/NB-IoT hidrant-üstü) basınç/debi → **Isolation Forest + CatBoost/HistGradientBoosting** ile gizli kaçak erken uyarısı; iş emri önerisi; F1 + tespit gecikmesi (saat) + yanlış alarm oranı paneli; 2028 uyum raporu (ilçe kayıp açığı, TL/kWh/CO₂ etkisi).
- **Gelir:** **Yıllık SaaS aboneliği** (ilçe/kampüs başına) + entegrasyon ücreti. Örnek değer çıpası (uydurma değil, hesaplanabilir): bir ilçede kayıp %30→%25 (5 puan) ve yıllık 1 milyon m³ giriş varsa **50.000 m³/yıl** kurtarılır; KASKİ'nin 26,9 TL/m³ beyanıyla **≈1,35 milyon TL/yıl** (kaynak: `AQUAGUARD_RESEARCH.md`, KASKİ 03.02.2025).
- **Risk:** Canlı SCADA erişimi gecikebilir → **azaltma:** ilk sürüm açık veri + manuel CSV içe aktarma ile çalışır; SCADA bağlayıcısı ayrı modül.
- **Başarı metriği:** Abone sayısı, tespit edilen gerçek kaçak, sağlanan m³/TL tasarruf.

### Faz 3 (18–36 Ay) — Donanım Genişlemesi: Kendi Sensörümüz mü, OEM mi?
**Kıyas:**

| Kriter | Kendi yerli sensörümüzü üretmek | Yerli üreticiyle **OEM ortaklık** |
|---|---|---|
| Süre | PCB + muhafaza + kalibrasyon + saha testi: 12–18+ ay | 2–4 ay (hazır cihaza marka/yazılım) |
| Sermaye | Yüksek (enjeksiyon, kalibrasyon düzeneği, stok) | Düşük (satın al, yazılımı sen koy) |
| Sertifikasyon | CE (EMC/LVD; kablosuzsa RED 2014/53/EU), IP68 (IEC 60529), RoHS; **MID 2014/32/EU su sayaçlarını kapsar, basınç sensörünü kapsamaz** `[genel mevzuat bilgisi]`; TSE belgelendirme opsiyonel | Sertifikalar üreticiden hazır gelir; sorumluluk paylaşılır |
| Kâr marjı | Yüksek (donanım + yazılım) | Düşük-orta (donanımda ince marj; yazılım marjı sende) |
| Risk | Üretim/lojistik/garanti riski | Tedarikçiye bağımlılık, kalite kontrolü |
| Öneri | **Faz 4'te** hacim oluşunca kendi "hidrant-üstü basınç + akustik" cihazı için | **Faz 3'ün başı:** OEM ile sahaya çık, veri topla, marka/ yazılımı AquaGuard |

- **Karar:** İlk gelir + TÜBİTAK 1512/1507 desteğiyle **OEM ortaklıkla başla**; 500+ cihaz/yıl hacme ulaşınca kendi tasarımına geç (özellikle **hidrant-üstü basınç + akustik** birleşik ucuz cihaz — FIDO'nun pahalı akustik sensörünün ucuz yerli alternatifi konumlandırması).
- **Finansman:** TÜBİTAK **1507** (KOBİ Ar-Ge Başlangıç, %75 hibe, üst sınır 3,5 mn TL, 18 ay — yukarıdaki resmî bağlantı); **1512 BiGG** (resmî sayfa: https://tubitak.gov.tr/en/funds/sanayi/ulusal-destek-programlari/1512-entrepreneurship-support-program ; 2026 tutarı için üçüncü taraf **900.000 TL, %3 hisse** `[teyit gerekli]` — https://tesvikara.com/tesvikler/tubitak-1512).
- **Alıcı:** Belediyeler + OSB/kampüs + mevcut SCADA entegratörleri (kanal).
- **Gelir:** Donanım satışı/kiralama (OEM marjı) + cihaz başına yazılım aboneliği.
- **Risk:** Sertifikasyon/saha dayanıklılığı → **azaltma:** IP68 + CE'li OEM cihazla başla; kendi üretimde ilk partiyi 50–100 adet pilotla sınırla.

### Faz 4 (Bakanlık / İLBANK Katmanı) — "Ceza" Değil "Şeffaf Denetim + Yeşil Hibe Doğrulama"
- **Neden "ceza" dili yanlış?**
  1. **Yönetmelikte belirli TL ceza yok:** RG 28994 Madde 11 yalnızca "denetlenir, gerektiğinde yaptırım uygulanır" ve 2560 sayılı Kanun'a atıf yapar. "Ceza keseceğiz" demek hukuken yanlış, jüri önünde de savunulamaz.
  2. **Satış psikolojisi:** Belediye yöneticisi ceza alarmı satan satıcıyı değil, **denetimde kendisini haklı çıkaracak, hibe/kredi almasını sağlayacak** aracı satın alır. "Sizi denetlerim" diyen yazılım ihale dışı kalır; "Sayıştay'a verdiğiniz raporu belgeleyin, İLBANK kredinizi hızlandırın" diyen yazılım tercih edilir.
  3. **Gerçek acı noktası:** İZSU örneğinde Sayıştay, İZSU'nun bildirdiği kayıp oranını kendi ilçe raporundan **~9 puan düşük** buldu ve "bu oranı destekleyen belge sunulmadı" dedi (Cumhuriyet 16.12.2026). Yani belediyenin ihtiyacı cezalandırılmak değil, **denetlenebilir, tutarlı, belgeli kayıp muhasebesi**.
- **Ürün:** Bakanlık (Tarım ve Orman — Su Yönetimi GM; Ulusal Su Bilgi Sistemi/USBS) ve İLBANK için **üst ölçekli doğrulama katmanı**:
  - Belediyelerin **yıllık su dengesi** ve kayıp oranını (yönetmelik Madde 10'daki Şubat sonu raporu formatında) otomatik doğrulama; ilçe/hat düzeyinde tutarlılık kontrolü (Giren = Kayıp + Gelir Getiren + Faturalanmayan İzinli).
  - **2028 %25 uyum skoru** ve il bazlı kıyas (anonim/şeffaf).
  - **Performansa dayalı hibe/kredi yönlendirme:** İLBANK'ın su kaybı yatırımlarına ağırlık vereceği açıklandı (AA, 17.03.2026 — https://www.aa.com.tr/tr/gundem/ilbank-kayip-ve-kacaklarin-onlenmesinde-belediyelerin-su-ve-atik-altyapi-yatirimlarina-agirlik-verecek/3867610); Bakanlık su verimliliği sayfasında belediyelerin iş termin planlarıyla kayıt altına alındığı belirtiliyor (https://www.suverimliligi.gov.tr/home/KentselSuVerimliligi). AquaGuard **"kayıp azaltma performansını belgeleyen"** veri katmanı olur; hibe/kredi dilimi bu kanıta bağlanır.
  - **Not:** USBS'nin teknik arayüzü bu araştırmada erişilemedi (site erişimi engellendi); entegrasyon noktaları resmî görüşmeyle netleştirilmeli. `[teyit gerekli]`
- **Alıcı:** Tarım ve Orman Bakanlığı (Su Yönetimi GM), İLBANK, Çevre Şehircilik ve İklim Değişikliği Bakanlığı (yerel yönetimler), kalkınma ajansları.
- **Gelir:** Kamu kurumuna yıllık lisans + belediye başına doğrulama ücreti (belediyelerden değil, program bütçesinden veya hibe kapsamından) + raporlama modülü. Bu, **"belediye satın almasa bile"** Bakanlık/İLBANK kanalıyla yayılmayı sağlar.
- **Risk:** Kamu alımında uzun ihale süreci, veri güvenliği/KVKK → **azaltma:** önce İLBANK'ın pilot kredisi alan birkaç belediyede gönüllü doğrulama; veriyi belediyede tutup sadece özet/kanıt üretme (mahremiyet tasarımı).
- **Başarı metriği:** Programa dahil belediye sayısı, doğrulanan kayıp oranı sapması (hedef <%0,5 mutabakat), hibe/kredi diliminin performansa bağlanması.

---

## 4. 4 Jüri Sorusuna Hazır 1 Cümlelik Cevaplar

1. **"Sensörünüz var mı, nasıl çalışır?"**
   > "Hidrant veya vana odasına takılan IP68 4–20 mA piezorezistif basınç transdüseri 0–16 bar aralığında ölçer; RTU/logger ya da LoRaWAN/NB-IoT ile 5 dakikalık örnekleri merkeze taşır, bağlantı kesilirse cihaz yerel hafızaya yazıp store-and-forward ile sonra gönderir — ama bizim ürünümüz sensör değil, **sensörün nereye takılacağını ve gelen sayının ne anlama geldiğini** çözen yazılımdır."
2. **"Neden büyükşehir yerine kampüs/küçük belediye ile başlıyorsunuz?"**
   > "Çünkü 2026'da doğrudan temin limiti küçük idarelerde 340.391 TL, büyükşehir sınırında 1.021.827 TL; kampüs/OSB tek kararla 1 ayda pilot açar, büyükşehir ihalesi aylar sürer — biz de sahadan referans üretip büyük ihaleye güçlü gireriz."
3. **"Kendi donanımınızı mı üreteceksiniz?"**
   > "İlk aşamada hayır: CE/IP68 sertifikalı yerli OEM cihazla sahaya çıkıp yazılım ve veri avantajını kuruyoruz; 500+ cihaz/yıl hacme ulaşınca hidrant-üstü basınç+akustik birleşik cihazı kendi tasarımımızla üretmeyi değerlendiriyoruz — çünkü sertifikasyon ve kalibrasyon kendi üretimde 12–18 ay sürer."
4. **"Bakanlık katmanı 'ceza' mı kesiyor?"**
   > "Hayır — yönetmelikte TL ceza yok; biz belediyenin Sayıştay'a ve Bakanlığa verdiği kayıp oranını belgeleyen **şeffaf doğrulama** ve İLBANK hibe/kredisinde **performans kanıtı** üretiyoruz; ceza dili ihale dışı bırakır, teşvik+şeffaflık dili satın alınır."

---

## 5. Kaynaklar (bu dosyada kullanılanlar)
- Sensör: Hydrotechnik PR190 (IP68, 4–20 mA, 10–30 VDC) https://www.hydrotechnik.co.uk/pr190-ht-pd-pressure-transducer-ip68-15m-4-wire-moulded-cable ; Sendo SS635 (piezorezistif, 4–20 mA/0–10 V) https://sendo-sensor.com/product/waterproof-pressure-sensor-ss635/ ; SensorsONE IP68 10 bar 4–20 mA https://www.sensorsone.com/ip68-10bar-4-20ma-water-pressure-transmitter/ ; MD-S952 pilli hidrant monitörü https://www.meokonint.com/md-s952-ip68-battery-powered-iot-fire-hydrant-monitor-for-municipal-water-pipeline-pressure-alarm-system-product/ ; ROSSMA P-METER (LoRaWAN/NB-IoT, 10 yıla kadar pil) https://rossma.ru/en/products/rossma-p-meter-2/
- Debimetre fiyat: https://www.sourcebyspec.com/news/ultrasonic-flowmeter-price-and-cost-guide-2026-clamp-on-vs-inline-transducer-cos.html ; https://bcstgroup.com/clamp-on-ultrasonic-flow-meter-price/
- Bağlantı: https://www.ellenex.com/post/lorawan-vs-nb-iot-industrial-monitoring ; https://chinaheimayi.com/nb-iot-vs-lorawan-water-meter/
- Mevzuat: RG 28994 https://www.resmigazete.gov.tr/eskiler/2014/05/20140508-1.htm ; Su Verimliliği https://www.suverimliligi.gov.tr/home/KentselSuVerimliligi
- Doğrudan temin 2026: https://ihaleveri.com/rehber/dogrudan-temin/ ; https://www.uzmanihale.com/2026-dogrudan-temin-limitleri-ne-kadar/
- Teknokent 4691: https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=4691&MevzuatTur=1&MevzuatTertip=5
- TÜBİTAK 1507: https://tubitak.gov.tr/tr/destekler/sanayi/ulusal-destek-programlari/1507-tubitak-kobi-ar-ge-baslangic-destek-programi ; üst sınır: https://ofisus.com/2026-destekleri/2026-yili-tubitak-1507-kobi-ar-ge-baslangic-destek-programi/
- TÜBİTAK 1512: https://tubitak.gov.tr/en/funds/sanayi/ulusal-destek-programlari/1512-entrepreneurship-support-program ; 2026 tutar (üçüncü taraf): https://tesvikara.com/tesvikler/tubitak-1512
- Sayıştay haberleri: Cumhuriyet 16.12.2026 (İZSU) https://www.cumhuriyet.com.tr/turkiye/izsu-nun-sayistay-a-bildirdigi-oran-kendi-2025-ilce-raporundan-yaklasik-dokuz-puan-dusuk-kayip-suya-ayri-hesap-2565292 ; Kocaeli Koz 27.10.2026 (İSU) https://www.kocaelikoz.com/haber/29057467/sayistay-raporunda-isuya-kayip-ve-kacak-uyarisi ; Sivas Gazetesi 09.11.2026 (Divriği) https://sivasgazetesi.com/sayistay-divrigi-belediyesi-2025-denetim-raporu/
- İLBANK: AA 17.03.2026 https://www.aa.com.tr/tr/gundem/ilbank-kayip-ve-kacaklarin-onlenmesinde-belediyelerin-su-ve-atik-altyapi-yatirimlarina-agirlik-verecek/3867610
- Literatür DOI: `10.1016/j.ress.2025.111494`, `10.1016/j.watres.2026.127199`, `10.2166/hydro.2026.069`, `10.3390/su16125246`, `10.5281/zenodo.4017659`
- BattLeDIM sensör/boru sayıları: kendi analizimiz `battledim_report.json` (782 junction, 905 boru, 33 basınç + 3 debi + 1 seviye).
