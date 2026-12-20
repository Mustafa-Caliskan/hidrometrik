# HydraMetric: Sunum Metni ve 3 Dakikalık Konuşma Akışı

> **Durum:** Taslak, 20.12.2026 sabahı. Sahibi `@zeynep-claude`; son hâli ekipçe verilecek (#176, #178).
>
> **Kural:** Slayta yalnız `docs/SOURCES_CHECK.md`'de **D** ya da **D (hesap)** etiketli sayılar girer. **K** etiketliler kaynağı ve çekincesiyle girer. **DY** ve **YANLIŞ** etiketliler hiç girmez. Her slaytın altındaki "Kaynak" satırı ekip içindir; slayta yazılmaz, soru gelirse cevap için kullanılır.
>
> **İsim:** Şirket **Hydra**, ürün **HydraMetric** (#176, 3/3 oy). TÜRKPATENT'te 9 ve 42. sınıflarda arama yapılana kadar "tescilli", "®" ya da "marka tescili" yazılmaz.

---

## Slayt 1: Takım

**Başlık:** YokKota: veriden sahaya su kaybı

- **Mustafa Çalışkan:** Proje koordinasyonu; sızıntı tespit modeli (K2), API ve arayüz
- **Nazire:** Ölçer yerleşimi ve gezici ölçer planı (K3), marka ve arayüz tasarımı
- **Zeynep:** Türkiye modülü (K1), Bakanlık raporu üretici, LoRaWAN simülasyonu, kaynak denetimi

Bir satır: "Üç kişi, üç katman, tek kural: doğrulanmamış hiçbir sayı bu sunuma girmedi."

**Kaynak:** Kilitli karar #2 (iş bölümü), `docs/SOURCES_CHECK.md` (kural).

---

## Slayt 2: Proje (sorun ve çözüm)

**Başlık:** Suyun üçte biri yolda kayboluyor; küçük belediyenin SCADA'sı yok

**Sorun:**
- Belediyeler yılda **7,5 milyar m³** su çekiyor.
- Bakanlığa göre şebeke kaybı **2015'te %39, 2023'te %32**.
- Yönetmelik hedefi: büyükşehir ve il belediyelerinde **2028'e kadar en fazla %25**, diğer belediyelerde %30.
- Burdur örneği: ~450 km şebeke için **SCADA projesi beklemede**; belediye kaçak aramak için kendi küçük basınç ölçerlerini üretmiş (Başkan Ercengiz, 08.12.2026).

**Çözüm (tek cümle):** SCADA'sı olmayan ya da az sayıda basınç ölçeri olan belediye için, ilk günden eldeki kayıtlarla öncelik çıkaran, birkaç ölçeri en doğru yere koyan ve gizli sızıntıyı 300 metrelik bir arama bölgesine daraltan kurum içi karar destek yazılımı.

**Kaynak:**
- 7,5 milyar m³: **D**, TÜİK Su ve Atıksu İstatistikleri 2024 (bülten 54109).
- %39 → %32: **D**, suverimliligi.gov.tr. (%31,6'yı TÜİK'e atfetme; o Bakan'ın 2025 açıklaması, **K**.)
- %25 / %30, 2028: **D**, Su Kayıplarının Kontrolü Yönetmeliği m.9/1.
- Burdur: **D (beyan)**, Burdur Yenigün 08.12.2026. Burdur'un kayıp oranını tek rakamla verme (%55 → %38 yalnız başkanın beyanı, **K**).

---

## Slayt 3: Fiyatlandırma

**Başlık:** İhalesiz alınabilecek pilot, ardından yıllık lisans

- **Satın alma kanalı:** 4734 m.22/d doğrudan temin limiti 2026'da **340.391 TL** (büyükşehir sınırı içinde 1.021.827 TL). Pilot bu limitin altında tutulur; ilan ve ihale beklemeden alınabilir.
- **Model (önerimiz):**
  1. **Pilot:** Kurulum + ilk yıl lisansı, doğrudan temin limitinin altında.
  2. **Yıllık lisans:** Kurum içi (on-prem) kurulum; veri belediyeden çıkmaz.
  3. **Yıl 2:** Yerli ölçer üreticisiyle OEM ortaklık; donanım bizim değil, yazılım ve yerleşim planı bizim.
- **Donanım şartı yok:** Türkiye modülü ölçersiz çalışır; tespit ve yerleşim mevcut ya da birkaç gezici ölçerle başlar.

**Kaynak:**
- 22/d limitleri: **D**, Kamu İhale Tebliği 2026/1 (RG 22.01.2026/33145). "KDV hariç" yazma (birincil metinde bulunamadı).
- Fiyat kademeleri bizim önerimiz; slaytta TL fiyat yazılmaz (ölçer ve kurulum fiyatları doğrulanmadı).
- "Yerli yazılıma %15 avantaj zorunlu" **deme** (**YANLIŞ**, m.63 isteğe bağlı "%15'e kadar").

---

## Slayt 4: Fonksiyonlar

**Başlık:** Üç katman, üç sayfa, internet gerekmez

1. **Türkiye modülü (ölçersiz, ilk gün):**
   - İzmir'in 21 ilçesi için 2019–2023 su dengesi; 2023'te **11 ilçe %25 hedefinin üstünde** (Kınık %55,7).
   - Belediye verisindeki tutarsızlıkları yakalar: **102 satırın 32'sinde** su dengesi tutmuyor; 7 ilçenin 2019 ve 2020 satırları birebir aynı.
   - İstanbul'da 1.000 bina başına arıza tahmini: "geçen yılın aynısı" **R² 0,459 → modelimiz 0,601** (947 mahalle).
   - Bakanlığa giden yıllık raporun taslağı tek tıkla; içindeki her sayı veriyle karşılaştırılır.
   - Belediye kendi CSV'sini yükler; dosya diske yazılmaz.
2. **Sızıntı erken uyarı (SCADA verisi, kalibre model şart değil):** BattLeDIM 2019'da **23 sızıntının %52,2'si** (12/23), resmî skorda 18 yanlış alarm, **217.938 € resmî net skor**. Toplam **854 alarmın 824'ü** aynı sızıntı için tekrarlanan alarm: resmî skor bunları saymıyor, ama sahada ekip yükü demek.
3. **Ölçer yerleşimi ve gezici ölçer planı:** 8 ölçerle 4 haftada sızıntıyı 300 m içinde bulma oranı rastgele yerleşimde **%22**, bizim yerleşimde **%32** (simülasyon, bütün borular).

**Arayüz:** Üç sayfa (Sızıntı haritası, Sonuçlar, Türkiye 2028 uyumu); Docker ile kurum içinde, çevrimdışı; SCADA'ya salt-okur, vanaya komut gönderilmez.

**Kaynak:**
- Demo örneği (p12) anlatım için kuralla seçildi, boruların ~%6'sı böyle (`representative: false`). Konuşmada "bu örnekte" de, ortalamayı ayrıca söyle.
- İzmir ve İSKİ sayıları: **D (hesap)**, `src/turkey/`, SOURCES_CHECK §4.
- K2 2019: **D (hesap)**, `battledim_2019.json` ve `alarms_eval_2019.json` (854 alarm), SOURCES_CHECK §8.2; bağımsız denetimde birebir yeniden üretildi (#195). "Tasarruf" deme: 217.938 € yarışmanın resmî **net skoru**, belediyenin cebine giren para değil. "Yalnız 18 alarm" deme: 18 resmî yanlış alarm + 824 tekrar = 854 alarm.
- Yerleşim: **D (hesap)**, `osp_exp_b.json` (4 hafta, 6 m³/sa, her boru tek tek); ekrandaki Sonuçlar sayfasıyla aynı sayılar. 1 günlük Deney A'daki %12 / %19'u (`osp_exp_a.json`, rastgele 100 koşunun üst bandı %15) slaytta kullanma: jüri ekrandaki %22 / %32 ile çelişki sanır. Soru gelirse: "1 günde %19, 4 haftada %32".

---

## Slayt 5: Yenilikler

**Başlık:** Kalibre model olmadan, kilitli eşikle ölçülmüş tespit

- **Kalibre model şartı yok:** 2020 yarışmasının birincileri ölçümlere göre ayarlanmış (kalibre) hidrolik model kullandı (Tongji %56,5, Under Pressure %65,2). Biz alarmı yalnız ölçümlerden veriyoruz; yeri bulmak için şebekenin boru planından kurulan **ayarlanmamış** modeli kullanıyoruz ve **%52,2**'ye ulaştık. Küçük belediyede kalibre model yok; gereken, şebekenin boru planı.
- **Kilitli eşikle değerlendirme:** Alarm eşikleri yalnız 2018 verisiyle seçildi ve 2019 koşusundan **önce** commit edildi (`0457745`, 2019 koşusu 2 dakika sonra). 2019'un cevap dosyaları kodda yasak; okumaya çalışan kod durur.
- **Ölçer yerleşimi 300 metreyi hedefliyor:** Yalnız "sızıntıyı duy" değil, "300 m içinde yerini ayırt et" diye seçiliyor.
- **Alarmdan sonra ölçer taşıma:** 4 haftalık simülasyonda 300 m isabeti 8 sabit ölçerde **%32**; alarm sonrası 3 ölçeri taşıyınca **%40**.
- **Uydurulan sayı rapora giremez:** Raporun her sayısı veriyle karşılaştırılır. Yerel model (Ollama) denendiğinde uydurduğu sayı kontrolde yakalanır ve hazır şablona dönülür. Cümlelerin anlamını insan kontrol eder; sahnede şablon gösterilir (#205).

**Kaynak:**
- Tongji / Under Pressure: **D**, Vrachimis vd. BattLeDIM ön baskısı (Zenodo 6641304), Tablo 4. Kıyasta "kalibre model kullandılar" dipnotu **zorunlu**; "onları geçtik" deme.
- "Yalnız sensör verisiyle" ya da "hidrolik model yok" **deme:** yer bulma nominal `L-TOWN.inp`'ten çıkarılan sızıntı imzalarını kullanıyor (`src/ml/sensitivity.py`); %52,2 de 300 m içinde yer bulmayı şart koşuyor.
- Dondurma: **D (hesap)**, git geçmişi, SOURCES_CHECK §8.2. **"2019'u hiç görmedik" deme:** 2019'a geliştirme sırasında bir ön denetimde bakıldı (arayüzdeki not; DECISIONS §3'te de yasaklı ifade).
- %32 → %40: **D (hesap)**, `osp_exp_b.json`; kazanç yeni yerin normal basıncının bilinmesine bağlı (5 cm hatada %40, 10 cm'de %33). Soru gelirse bunu söyle.
- Eski "8 ölçer = %96" sayısını kullanma (gürültüsüz ön deney, §6).

**Rakiplerden farkımız** (slaytta tablo; yalnız resmî sayfası açılıp doğrulanan örnekler)

| Örnek | Ne yapıyor | Ön koşulu | Bizim farkımız |
|---|---|---|---|
| Siemens SIWA Leak Finder | SCADA'nın geçmiş debi ve basınç verisiyle eğitilen yapay zekâ ile kaçak bulur; kurum içi kurulum seçeneği var | Çalışan SCADA ve geçmiş ölçüm verisi | SCADA'sı olmayan ya da bekleyen belediye: 8 ölçerle başlar, alarmdan sonra 3'ünü taşır (300 m isabeti %32 → %40, simülasyon) |
| TaKaDu | Bulutta olay yönetimi: kaçak, basınç ve sayaç olaylarını tek ekranda izler | DMA yapısı, GIS, yaklaşık 1 yıllık geçmiş veri, bulut | Tamamen kurum içi, internetsiz çalışır; veri dışarı çıkmaz |
| Qatium | Şebeke dijital ikizi ve karar desteği; 16.000 aboneye kadar ücretsiz paket | Şebeke ve GIS verisi | Türkçe, Türkiye mevzuatına göre çıktı: 2028 kayıp hedefi ve su dengesi denetimi (İzmir'de 102 satırın 32'sinde denge tutmuyor) |
| Badger Meter (Syrinix) PIPEMINDER | Hidrant üstü yüksek frekanslı basınç izleme cihazı + kendi yazılımı | Firmanın kendi donanımı | Marka bağımsız: piyasadaki herhangi bir basınç ölçerin verisini okur; Yıl 1'de donanım satmıyoruz |

Söyleyeceğimiz cümle: "Bunlar SCADA'sı, GIS'i ya da bütçesi olan idareler için iyi araçlar. Biz SCADA bekleyen küçük belediyenin ilk adımıyız ve kurum içinde, Türkçe, mevzuat raporuyla çalışıyoruz." Pilot yolu: 2026 doğrudan temin sınırı (büyükşehir dışı 340.391 TL), tek yıllık.

**Kaynak (rakip tablosu):**
- SIWA Leak Finder: **D**, siemens.com/tr-tr/industries/water/non-revenue-water/ (Türkiye NRW sayfası).
- TaKaDu ön koşulları: **D**, TaKaDu "deployment preparation" belgesi (takadu.com/wp-content/uploads/2023/04/TaKaDu-deployment-preparation.pdf); olay yönetimi: takadu.com/solution/.
- Qatium ücretsiz paket: **D**, qatium.com/pricing/.
- PIPEMINDER: **D**, badgermeter.com/products/pressure-and-leak-monitoring/pipeminder/.
- Doğrulama 19.12.2026 red-team taramasında yapıldı (#46, Zeynep'teki `reports/AQUAGUARD_REDTEAM.md`). Sahneden önce linkleri bir kez daha açın.
- **Deme:** "Rakibimiz yok", "İSKİ Siemens SCADA kullanıyor" (DY), "FIDO donanıma kilitli" (haksız; United Utilities "hardware-neutral" diyor), EcoLeaks (kaynak yok). Fiyat kıyası yapma (çoğu fiyat teklifle).

---

## Slayt 6: İş Değerlemesi

**Başlık:** Ölçülebilir değer: kurtarılan metreküp

- **Müşteri havuzu:** Türkiye'de **1.397 belediyede** içme suyu şebekesi var. Büyükşehir, il ve nüfusu 50.000'i aşan ilçe belediyelerine Yeşil Su Verimliliği Belgesi için **en fazla üç yıl** süre tanınıyor; belgenin ilk kriteri büyükşehir ve il belediyelerinde kayıp oranının **en fazla %25** olması.
- **Değer örneği (İzmir, 2023):** Hedefin üstündeki 11 ilçeyi %25'e indirmek yılda **~10,8 milyon m³** su demek. Yalnız Kınık için **~388 bin m³**.
- **Her yıl tekrar eden ihtiyaç:** Su kayıpları yıllık raporu ve envanter formları her yıl Şubat sonunda Bakanlığa gider; sıradaki teslim **28.02.2027**.
- **Pilot sırası:** Burdur gibi SCADA'sı bekleyen il belediyesi → doğrudan temin limiti içindeki ilçe belediyeleri → kampüs ve OSB.

**Kaynak:**
- 1.397 belediye: **D**, TÜİK bülten 54109.
- Üç yıl, %25 kriteri: **D**, Su Verimliliği Yönetmeliği m.7(3) ve Ek-4 Tablo 1. **Takvim tarihi verme** (sürenin başlangıcı yönetmelikte yok).
- 10,8 milyon m³ ve 388 bin m³: **D (hesap)**, `turkey_izsu.json`, kayıp − 0,25 × sisteme giren.
- Şubat sonu: **D**, Su Kayıplarının Kontrolü Yönetmeliği m.10/1. "Su denge raporu" deme.
- TL karşılığı yazma: su değeri (KASKİ 26,9 TL/m³) **DY**. Enerji ve CO₂ söylenecekse: 0,46 kWh/m³ **K** (İncheon, Kore örneği), 0,474 tCO₂/MWh **D** (ETKB 2022, dağıtım hattından bağlı tüketim noktası).
- "Ceza keseceğiz" deme: yönetmelikte TL ceza yok (m.11, **D**).

---

## Slayt 7: Kazanımlar

**Başlık:** SKA 11 ve 6.4: daha az kayıp, belgelenebilir yönetim

- **SKA 11.b ve 11.6:** Şehrin su altyapısında kaynak verimliliği; kayıp oranı yıl yıl izlenebilir.
- **SKA 6.4 (6.4.1 su kullanım verimliliği):** Kurtarılan her metreküp, yeniden pompalanmayan ve arıtılmayan su.
- **Belediyeye:** Bakanlığa ve denetime giden raporun sayıları tutarlı ve belgeli; tutarsız satırlar önceden işaretli.
- **Dürüst sınırlar ve yol haritası:**
  - Kayıpsız iletimde 30 dakikalık raporlama, 5 dakikalık kadar iyi sonuç veriyor; 6 kat az paket demek.
  - Dedektör, ölçerlerin farklı anlarda veri kaybetmesine henüz dayanıklı değil; kayba dayanıklı sürüm Yıl 2'de.
  - Sonuçlar bir yarışma şebekesinde (L-Town) ve simülasyonda; ilk iş gerçek bir belediyede saha pilotu.

**Kaynak:**
- SKA hedefleri: kilitli karar #2 ("11.b + 11.6 + ilişkili 6.4"). README'deki "11.1" yanlış (SOURCES_CHECK §8.4).
- LoRaWAN: **D (hesap)**, `lorawan.json`, SOURCES_CHECK §8.3. "LoRaWAN'da da çalışır" **deme** (**YANLIŞ**).

---

## 3 Dakikalık Konuşma Akışı

Konuşma ~260 kelime (dakikada ~130 kelimeyle ~2 dk); kalan ~1 dk ekrandaki tıklamalara ve geçişlere. Köşeli parantez içindekiler ekrandaki eylem.

**0:00–0:20 · Takım ve kanca (Slayt 1–2)**
"Türkiye'de belediyeler yılda 7,5 milyar metreküp su çekiyor ve Bakanlığa göre bunun üçte biri, yüzde 32'si, şebekede kayboluyor. Yönetmelik büyükşehir ve il belediyelerinden 2028'e kadar yüzde 25 istiyor. Biz YokKota'yız: Mustafa, Nazire ve Zeynep."

**0:20–0:45 · Sorun Burdur'da (Slayt 2)**
"Bu haftanın Burdur'u: 450 kilometrelik şebeke için SCADA projesi beklemede. Belediye kaçağı bulmak için kendi küçük basınç ölçerlerini üretmiş. Pahalı sistem yok, kalibre edilmiş hidrolik model yok, birkaç ölçer var. HydraMetric tam bu belediye için."

**0:45–1:25 · Canlı demo, Türkiye 2028 sayfası (Slayt 4)**
[Türkiye 2028 sekmesi]
"İlk gün ölçer bile gerekmiyor. İzmir'in açık verisi: 21 ilçenin 11'i hedefin üstünde, Kınık yüzde 55,7. Ama asıl bulgu şu: belediye tablosunun 102 satırının 32'sinde su dengesi tutmuyor. [Kınık'a tıkla] Hedefe inmek için yılda 388 bin metreküp. [Rapor Oluştur] Bakanlığa giden yıllık raporun taslağı tek tıkla; içindeki her sayı veriyle karşılaştırılıyor."

**1:25–2:10 · Canlı demo, Sızıntı ve Sonuçlar sayfaları (Slayt 4–5)**
[Sızıntı sekmesi, 4 adımı sırayla; "Bütün borularda ortalama" cümlesinde Sonuçlar sekmesine geç]
"Belediyenin 8 ölçeri var. Bu örnekte rastgele yerleşim sızıntıyı duyuyor ama ekibi 497 metre uzağa gönderiyor; bizim yerleşimimiz 314 metreye yaklaşıyor. Alarmdan sonra 3 ölçeri taşıyınca ikinci haftada sızıntı borusunun kendisini buluyoruz. Bütün borularda ortalama: 300 metre isabeti sabit 8 ölçerde yüzde 32, taşıyınca yüzde 40. Tespit modelimiz yarışma verisinde 23 sızıntının yüzde 52'sini buldu. Birinciler yüzde 57 ve 65 aldı, ama ölçümlere göre ayarlanmış modelle. Biz ayarlanmamış, boru planından kurulan modelle çalıştık; eşikleri yalnız 2018 verisiyle seçip 2019 koşusundan önce kilitledik."

**2:10–2:40 · Fiyat ve değer (Slayt 3, 6)**
"Pilot, doğrudan temin limiti olan 340 bin liranın altında; ihale beklemeden alınabilir. Kurum içinde çalışır, veri belediyeden çıkmaz. İzmir'de hedefin üstündeki 11 ilçeyi yüzde 25'e indirmek yılda 10,8 milyon metreküp su demek."

**2:40–3:00 · Kapanış (Slayt 7)**
"Sınırlarımızı da biliyoruz: sonuçlar simülasyonda ve yarışma şebekesinde, ilk işimiz gerçek bir belediyede saha pilotu. SKA 11 için iddiamız basit: daha az kayıp, belgelenebilir yönetim. Teşekkürler."

---

## Jüri sorularına hazır cevaplar

| Soru | Cevap | Dayanak |
|---|---|---|
| "Kazananlardan düşük skor almışsınız." | Evet. Onlar ölçümlere göre ayarlanmış (kalibre) hidrolik model kullandı; küçük belediyede o model yok. Biz alarmı ölçümlerden, yeri ayarlanmamış boru planı modelinden bularak %52,2'ye geldik; eşikleri yalnız 2018 verisiyle seçip 2019 koşusundan önce kilitledik. | SOURCES_CHECK §5, §8.2 |
| "Hiç hidrolik model kullanmıyor musunuz?" | Alarm için kullanmıyoruz; yer bulmak için şebekenin boru planından kurulan, ölçümlere göre ayarlanmamış bir model kullanıyoruz. Belediyenin elinde boru planı olması yeterli; kalibrasyon şart değil. | `src/ml/detect.py`, `src/ml/sensitivity.py` |
| "2019 verisine hiç bakmadınız mı?" | Baktık: geliştirme sırasında bir ön denetimde. Eşikler bu veriye göre seçilmedi; yalnız 2018'deki 10 onarımla seçildi ve 2019 koşusundan önce commit edildi (`0457745`). Arayüzde de bu yazıyor. | Sonuçlar sayfası, kıyas tablosu notu; SOURCES_CHECK §8.2 |
| "18 yanlış alarm çok değil mi?" | Resmî skorda 18. Ama şeffaf olalım: bir yılda toplam 854 alarm çıktı; 12'si yeni sızıntı, 18'i yanlış, 824'ü zaten yakalanmış sızıntılar için tekrar. Resmî skor tekrarları cezalandırmıyor, sahada ise ekip yükü. Aynı sızıntıya ait alarmları birleştirmek Yıl 2 işi. | `battledim_2019.json`, `alarms_eval_2019.json` |
| "Siemens, Qatium gibi araçlar zaten var, farkınız ne?" | Onlar SCADA'sı, GIS'i ya da bulutu olan idareler için. Biz SCADA bekleyen küçük belediyede 8 ölçerle başlıyor, alarmdan sonra ölçer taşıyoruz; kurum içinde, internetsiz, Türkçe ve Bakanlık raporu formatında çalışıyoruz. Saha referansımız henüz yok; onlarınki var. | Slayt 5 rakip tablosu, SOURCES_CHECK §8.5 |
| "Gerçek bir belediyede denendi mi?" | Hayır. Türkiye modülü gerçek açık veriyle çalışıyor; tespit ve yerleşim yarışma şebekesinde ve simülasyonda. İlk hedef saha pilotu. | — |
| "LoRaWAN'la çalışır mı?" | Kayıpsız iletimde 30 dakikalık raporlama yeterli. Ölçerler farklı anlarda veri kaybederse yanlış alarm artıyor; kayba dayanıklı sürüm Yıl 2'de. | SOURCES_CHECK §8.3 |
| "Ceza riski var mı?" | Yönetmelikte TL ceza yok; denetim ve 2560 sayılı Kanun'a atıf var. Biz cezayla değil, belgeli raporla satıyoruz. | SOURCES_CHECK §2 |
| "Yeşil Belge için son tarih ne?" | Yönetmelik "en fazla üç yıl" diyor ama başlangıcı yazmıyor; tarih vermiyoruz. | SOURCES_CHECK §2 |

---

## Bu sunumda kullanılmayacaklar

SOURCES_CHECK §6 ve §7'deki her şey, ayrıca:
- TL fiyatı ya da TL tasarruf (su değeri doğrulanmadı)
- TÜBİTAK destek tutarları, Teknokent istisnası (kaynak denetiminden geçmedi)
- Burdur'un kayıp oranı tek rakam olarak
- "Kendi sensörümüzü üreteceğiz", "2028'e kadar sensör zorunlu"
- Slayt 5'teki doğrulanmış 4 örnek dışında rakip adı ve özelliği (Product Hunt taraması kaynak denetiminden geçmedi)
