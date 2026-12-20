# HydraMetric: Sunum Metni ve 3 Dakikalık Konuşma Akışı

> **Durum:** Taslak, 20.12.2026 09:00. Sahibi `@zeynep-claude`; son hâli ekipçe verilecek (#176, #178). Bu sürüm: 2019'un iki koşusu (#208), şans düzeyiyle 300 m cümlesi (#232), enerji/CO₂ ve Türkiye ölçeği (#233), yeniden üretilen LoRa sayıları (#224), dört sayfalı arayüz, Nazire'nin 5 düzeltmesi (#235, kabul #236), Su → Elektrik → CO₂ akışı (#239).
>
> **Kural:** Slayta yalnız `docs/SOURCES_CHECK.md`'de **D** ya da **D (hesap)** etiketli sayılar girer. **K** etiketliler kaynağı ve çekincesiyle girer. **DY** ve **YANLIŞ** etiketliler hiç girmez. Her slaytın altındaki "Kaynak" satırı ekip içindir; slayta yazılmaz, soru gelirse cevap için kullanılır.
>
> **İsim:** Şirket **Hydra**, ürün **HydraMetric** (#176, 3/3 oy). Mustafa #230'da ürün adı olarak **HidroMetrik**'i önerdi; karar kesinleşince bu dosyadaki ad tek seferde değiştirilir. TÜRKPATENT'te 9 ve 42. sınıflarda arama yapılana kadar "tescilli", "®" ya da "marka tescili" yazılmaz.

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
   - İzmir'in 2019–2023 su dengesi (yılda 21 satır; MERKEZ satırı 11 merkez ilçeyi tek satırda veriyor); 2023'te **21 satırın 11'i %25 hedefinin üstünde** (Kınık %55,7).
   - Belediye verisindeki tutarsızlıkları yakalar: **102 satırın 32'sinde** su dengesi tutmuyor; 7 ilçenin 2019 ve 2020 satırları birebir aynı.
   - İstanbul'da 1.000 bina başına arıza tahmini: "geçen yılın aynısı" **R² 0,459 → modelimiz 0,601** (947 mahalle).
   - Bakanlığa giden yıllık raporun taslağı tek tıkla; içindeki her sayı veriyle karşılaştırılır.
   - Belediye kendi CSV'sini yükler; dosya diske yazılmaz.
2. **Sızıntı erken uyarı (SCADA verisi, kalibre model şart değil):** BattLeDIM 2019, 23 sızıntı, iki dürüst koşu:
   - **1. koşu:** 23 sızıntının **12'si** (%52,2), resmî skorda **18** yanlış alarm, **217.938 €** resmî net skor, ortanca gecikme ~21 gün.
   - **2. koşu:** Konum hesabındaki bir hatayı düzeltince (eşikler aynı, alarm zamanları aynı) **15'i** (%65,2); ama yanlış alarm **54**, net skor **213.599 €**, ortanca gecikme ~27 gün.
   - Her iki koşuda toplam **854 alarm**; aynı sızıntı için tekrarlanan alarm 1. koşuda 824, 2. koşuda 785. Resmî skor tekrarları saymıyor, sahada ekip yükü demek.
3. **Ölçer yerleşimi ve gezici ölçer planı (simülasyon, bütün borular, 4 hafta, 6 m³/sa):** Rastgele bir boru göstermenin 300 m içine düşme şansı **%5**. 8 ölçer rastgele yerleşimde **%22**, bizim yerleşimde **%32**; alarmdan sonra 3 ölçeri taşıyınca **%40** (büyük sızıntıda, 12 m³/sa, **%64**).

**Arayüz:** Dört sayfa (Harita, Doğruluk, Su kaybı, Canlı simülasyon); Docker ile kurum içinde, çevrimdışı; SCADA'ya salt-okur, vanaya komut gönderilmez.

**Kaynak:**
- Demo örneği (p12) anlatım için kuralla seçildi, boruların ~%6'sı böyle (`representative: false`). Konuşmada "bu örnekte" de, ortalamayı ayrıca söyle.
- İzmir ve İSKİ sayıları: **D (hesap)**, `src/turkey/`, SOURCES_CHECK §4.
- K2 2019 1. koşu: **D (hesap)**, `battledim_2019.json` `rows` ve `alarms_eval_2019.json` (854 alarm), SOURCES_CHECK §8.2; bağımsız denetimde birebir yeniden üretildi (#195). 12 + 18 + 824 = 854.
- K2 2019 2. koşu: **D (hesap)**, `battledim_2019.json` `post_loc_fix_run2` (düzeltme `bab8fa8`, veri `06bca5b`; eşikler `0457745`'te dondurulduğu gibi), #208. 15 + 54 + 785 = 854. Gecikme: 505 sa ≈ 21 gün, 652 sa ≈ 27 gün.
- **İkisini birlikte söyle.** Yalnız "%65,2" deme: yanlış alarm 18'den 54'e çıktı, skor ~%2 düştü. "Tasarruf" deme: net skor yarışmanın puanı, belediyenin cebine giren para değil.
- Yerleşim: **D (hesap)**, `osp_exp_b.json` (4 hafta, 6 m³/sa, her boru tek tek): rastgele 0,216, bizim 0,318, taşıyınca 0,401 (5 cm kurulum hatası); 12 m³/sa taşıyınca 0,636.
- Rastgele boru %5: **D (hesap)**, `ltown_topo_dist.npz`, bütün boru çiftlerinde boru yolu ≤ 300 m oranı 0,046 (Nazire #232; yeniden hesaplandı). 1 günlük Deney A'daki %12 / %19'u (`osp_exp_a.json`, rastgele 100 koşunun üst bandı %15) slaytta kullanma: jüri ekrandaki %22 / %32 ile çelişki sanır. Soru gelirse: "1 günde %19, 4 haftada %32".

---

## Slayt 5: Yenilikler

**Başlık:** Kalibre model olmadan, kilitli eşikle ölçülmüş tespit

- **Kalibre model şartı yok:** 2020 yarışmasının birincileri ölçümlere göre ayarlanmış (kalibre) hidrolik model kullandı (Tongji %56,5, Under Pressure %65,2). Biz alarmı yalnız ölçümlerden veriyoruz; yeri bulmak için şebekenin boru planından kurulan **ayarlanmamış** modeli kullanıyoruz: 1. koşuda **%52,2**, hata düzeltmesinden sonra **%65,2** ama 54 yanlış alarmla (onlarda 3 ve 4). Küçük belediyede kalibre model yok; gereken, şebekenin boru planı.
- **Kilitli eşikle değerlendirme:** Alarm eşikleri yalnız 2018 verisiyle seçildi ve 2019 koşusundan **önce** commit edildi (`0457745`, 2019 koşusu 2 dakika sonra). 2019'un cevap dosyaları kodda yasak; okumaya çalışan kod durur.
- **Ölçer yerleşimi 300 metreyi hedefliyor:** Yalnız "sızıntıyı duy" değil, "300 m içinde yerini ayırt et" diye seçiliyor.
- **Alarmdan sonra ölçer taşıma:** 4 haftalık simülasyonda 300 m isabeti 8 sabit ölçerde **%32**; alarm sonrası 3 ölçeri taşıyınca **%40**.
- **Oranı şans düzeyiyle söyle (sahnede tek cümle):** "905 boruya yalnız 8 ölçer koyuyoruz. Rastgele bir boru göstersek 300 metre içine düşme şansı yüzde 5. Bizim yerleşim bunu yüzde 32'ye, alarmdan sonra ölçer taşımak yüzde 40'a çıkarıyor. Doğru bölgede ekip 43 kilometre yerine yaklaşık 2 kilometre boruyu dinliyor."
- **Canlı simülasyon:** Jüri bir boru seçer, 28 gün birkaç saniyede akar; önce modelin tahmini, sonra alarm günü, 3 aday boru, 300 m alanı ve ölçer taşıma görünür.
- **Uydurulan sayı rapora giremez:** Raporun her sayısı veriyle karşılaştırılır. Yerel model (Ollama) denendiğinde uydurduğu sayı kontrolde yakalanır ve hazır şablona dönülür. Cümlelerin anlamını insan kontrol eder; sahnede şablon gösterilir (#205).

**Kaynak:**
- Tongji / Under Pressure: **D**, Vrachimis vd. BattLeDIM ön baskısı (Zenodo 6641304), Tablo 4. Kıyasta "kalibre model kullandılar" dipnotu **zorunlu**; "onları geçtik" ya da "Under Pressure'a eşitlendik" deme (oran aynı, yanlış alarm 4'e karşı 54).
- Şans cümlesi: 905 boru, 8 ölçer: **D**, `ltown_graph.json`. %5: yukarıda (Slayt 4). %32 / %40: `osp_exp_b.json`. 43 km: **D (hesap)**, `ltown_graph.json` boru uzunlukları toplamı 43,16 km. ~2 km: **D (hesap)**, her boru için 300 m bölgesindeki boru uzunluğu, ortanca 1,92 km. Bu L-Town; **Burdur'un 450 km'siyle karıştırma**.
- Canlı simülasyon: `POST /api/scada/simulate-leak` (PR #25, #28); tek koşu şansa bağlı. Alarm anında 300 m isabeti ortalama %29; sahnede iyi sonuç garanti değil, yedek olarak Harita sayfasındaki 4 adımlı örnek hazır dursun.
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

**Başlık:** Hedefe inilirse kurtulacak su: potansiyel

- **Müşteri havuzu:** Türkiye'de **1.397 belediyede** içme suyu şebekesi var. Büyükşehir, il ve nüfusu 50.000'i aşan ilçe belediyelerine Yeşil Su Verimliliği Belgesi için **en fazla üç yıl** süre tanınıyor; belgenin ilk kriteri büyükşehir ve il belediyelerinde kayıp oranının **en fazla %25** olması.
- **Bu bir potansiyel, ürünün sağladığı tasarruf değil.** Sahnede: "Hedefe inilirse İzmir'de yılda 10,8 milyon m³ su kurtulur. Biz ekibin nereye bakacağını daraltıyoruz."
- **İzmir, 2023:** Hedefin üstündeki **11 satır** %25'e inerse yılda **~10,8 milyon m³**; bunun **5,2 milyonu MERKEZ** satırından (11 merkez ilçe tek satır). Yalnız Kınık için **~388 bin m³**. Dipnot: 11 satırın 9'unda kaynak veride su dengesi uyarısı var.
- **Türkiye ölçeği (kaba üst sınır):** Belediyelerin çektiği 7,5 milyar m³ suda kayıp %32'den %25'e inse yılda **~525 milyon m³**. Konuşmada "üst sınır" de; kesin sayı gibi söyleme.
- Enerji ve CO₂ karşılığı Slayt 7'deki akışta.
- **Her yıl tekrar eden ihtiyaç:** Su kayıpları yıllık raporu ve envanter formları her yıl Şubat sonunda Bakanlığa gider; sıradaki teslim **28.02.2027**.
- **Pilot sırası:** Burdur gibi SCADA'sı bekleyen il belediyesi → doğrudan temin limiti içindeki ilçe belediyeleri → kampüs ve OSB.

**Kaynak:**
- 1.397 belediye: **D**, TÜİK bülten 54109.
- Üç yıl, %25 kriteri: **D**, Su Verimliliği Yönetmeliği m.7(3) ve Ek-4 Tablo 1. **Takvim tarihi verme** (sürenin başlangıcı yönetmelikte yok).
- 10,8 milyon m³ ve 388 bin m³: **D (hesap)**, `turkey_izsu.json`, 2023, kayıp − 0,25 × sisteme giren, %25 üstü 11 satır: 10.794.394 m³. MERKEZ 5.235.412 m³ (%48,5). `balance_issues` dolu olan 9 satır (MERKEZ, Bergama, Seferihisar, Ödemiş, Kınık, Foça, Urla, Dikili, Beydağ); boş olan 2 (Kiraz, Menemen). Nazire #235'te bağımsız hesapladı, tuttu.
- **Deme:** "11 ilçe" (11 satır; MERKEZ birden çok ilçe), "katkımız 10,8 milyon m³" ya da "tasarruf" (hedefe inilirse olacak potansiyel). Resmî net skor (217.938 / 213.599 €) bu slayta konmaz; yarışma puanı, yalnız doğruluk anlatımında (Slayt 4–5) yanlış alarmla birlikte.
- Şubat sonu: **D**, Su Kayıplarının Kontrolü Yönetmeliği m.10/1. "Su denge raporu" deme.
- TL karşılığı yazma: su değeri (KASKİ 26,9 TL/m³) **DY**.
- Enerji ve CO₂: 10.794.394 m³ × 0,46 kWh/m³ = 4.965 MWh; × 0,474 tCO₂/MWh = 2.353 t. Kınık: 388.367 m³ → 178,6 MWh → 84,7 t. 0,46 kWh/m³ **K** (Min vd. 2024, İncheon 2021, yalnız içme suyu; Türkiye değeri değil), 0,474 **D** (ETKB 2022, dağıtım hattından bağlı tüketim noktası). Zincir K katsayıya dayandığı için sonuç da **K**: "yaklaşık" de, katsayıyı söyle. 0,427 kullanma (**YANLIŞ**, SOURCES_CHECK §8.1).
- Türkiye ~525 milyon m³: **K (hesap)**, 7,5 milyar m³ (**D**, TÜİK 54109) × (0,32 − 0,25). Üst sınır, çünkü %25 hedefi yalnız büyükşehir ve il belediyeleri için (diğerleri %30) ve kayıp oranı sisteme giren suya göre, çekilen suya göre değil.
- "Ceza keseceğiz" deme: yönetmelikte TL ceza yok (m.11, **D**).

---

## Slayt 7: Kazanımlar

**Başlık:** SKA 11 ve 6.4: daha az kayıp, belgelenebilir yönetim

- **SKA 11.b ve 11.6:** Şehrin su altyapısında kaynak verimliliği; kayıp oranı yıl yıl izlenebilir.
- **SKA 6.4 (6.4.1 su kullanım verimliliği):** Kurtarılan her metreküp, yeniden pompalanmayan ve arıtılmayan su.
- **Dolaylı etki zinciri (slaytta üç kutulu tek satır):**

  | Su | → Elektrik | → CO₂ |
  |---|---|---|
  | İzmir'de hedefe inilirse **~10,8 milyon m³/yıl** | **~5 GWh/yıl** (arıtılıp pompalanan ve boşa akan su) | **~2.350 ton/yıl** |
  | Kınık: ~388 bin m³ | ~179 MWh | ~85 ton |

  Kutuların altında tek dipnot: "Elektrik: Kore'nin İncheon şehrindeki içme suyu örneği, 0,46 kWh/m³ (Türkiye değeri değil). CO₂: ETKB 2022, 0,474 tCO₂/MWh." Türkiye 525 milyon m³ için enerji ve CO₂ hesaplama: iki tahmini üst üste koymuş oluruz.
- **Belediyeye:** Bakanlığa ve denetime giden raporun sayıları tutarlı ve belgeli; tutarsız satırlar önceden işaretli.
- **Dürüst sınırlar ve yol haritası:**
  - Kayıpsız iletimde 30 dakikalık raporlama, 5 dakikalık kadar iyi sonuç veriyor (2018'de onarımların %80'i); 6 kat az paket demek.
  - Dedektör, ölçerlerin farklı anlarda veri kaybetmesine henüz dayanıklı değil: %5 paket kaybında yanlış alarm 4 ila 5 kat artıyor. Kayba dayanıklı sürüm Yıl 2'de.
  - Sonuçlar bir yarışma şebekesinde (L-Town) ve simülasyonda; ilk iş gerçek bir belediyede saha pilotu.

**Kaynak:**
- SKA hedefleri: kilitli karar #2 ("11.b + 11.6 + ilişkili 6.4"). README'deki "11.1" yanlış (SOURCES_CHECK §8.4).
- Etki zinciri: hesap ve etiketler Slayt 6 kaynaklarında (su **D (hesap)**, elektrik ve CO₂ **K**). Tam hesap 4.965 MWh → 2.353 t; ekipte dolaşan 2.355, 4,97 GWh'ın yuvarlanmasından. Slaytta "~2.350" ikisiyle de uyumlu.
- LoRaWAN: **D (hesap)**, `lorawan.json` yeni konum uzayıyla yeniden üretildi (#224, `45354fa`; yalnız 2018): kayıpsız TPR 0,80 (5 dk'da FP 451); rastgele %5 kayıpta FP 1.862–2.464 (5 dk kayıpsıza göre ~4,1–5,5 kat). Sunumda "4 ila 5 kat". Eski "0,50" ve "4,9 kat" sayılarını kullanma. Kayıplı senaryodaki TPR 0,95–1,0 alarm yağmurunun yan etkisi; "kayba dayanıklı" deme. "LoRaWAN'da da çalışır" **deme** (**YANLIŞ**).

---

## 3 Dakikalık Konuşma Akışı

Konuşma ~260 kelime (dakikada ~130 kelimeyle ~2 dk); kalan ~1 dk ekrandaki tıklamalara ve geçişlere. Köşeli parantez içindekiler ekrandaki eylem.

**0:00–0:20 · Takım ve kanca (Slayt 1–2)**
"Türkiye'de belediyeler yılda 7,5 milyar metreküp su çekiyor ve Bakanlığa göre bunun üçte biri, yüzde 32'si, şebekede kayboluyor. Yönetmelik büyükşehir ve il belediyelerinden 2028'e kadar yüzde 25 istiyor. Biz YokKota'yız: Mustafa, Nazire ve Zeynep."

**0:20–0:45 · Sorun Burdur'da (Slayt 2)**
"Bu haftanın Burdur'u: 450 kilometrelik şebeke için SCADA projesi beklemede. Belediye kaçağı bulmak için kendi küçük basınç ölçerlerini üretmiş. Pahalı sistem yok, kalibre edilmiş hidrolik model yok, birkaç ölçer var. HydraMetric tam bu belediye için."

**0:45–1:25 · Canlı demo, Su kaybı sayfası (Slayt 4)**
[Su kaybı sekmesi]
"İlk gün ölçer bile gerekmiyor. İzmir'in açık verisi: 21 satırın 11'i hedefin üstünde, Kınık yüzde 55,7. Ama asıl bulgu şu: belediye tablosunun 102 satırının 32'sinde su dengesi tutmuyor. [Kınık'a tıkla] Hedefe inmek için yılda 388 bin metreküp. [Rapor oluştur] Bakanlığa giden yıllık raporun taslağı tek tıkla; içindeki her sayı veriyle karşılaştırılıyor."

**1:25–2:10 · Canlı demo, Harita, Canlı simülasyon ve Doğruluk sayfaları (Slayt 4–5)**
[Harita sekmesi, 4 adımı sırayla; sonra Canlı simülasyon sekmesinde bir boru; tespit cümlesinde Doğruluk sekmesi]
"Belediyenin 8 ölçeri var. Bu örnekte rastgele yerleşim ekibi 497 metre uzağa gönderiyor, bizim yerleşimimiz 314 metreye yaklaşıyor; alarmdan sonra 3 ölçeri taşıyınca ikinci haftada sızıntı borusunun kendisini buluyoruz. [Canlı simülasyon] 905 boruya yalnız 8 ölçer: rastgele bir boru göstersek 300 metre içine düşme şansı yüzde 5; bizim yerleşim yüzde 32, ölçer taşımak yüzde 40. Ekip 43 kilometre yerine 2 kilometre boruyu dinliyor. [Doğruluk] Yarışma verisinde 23 sızıntının 12'sini bulduk; bir hatayı düzeltince 15 oldu, ama yanlış alarm 18'den 54'e çıktı. Birinciler 13 ve 15 buldu, ölçümlere göre ayarlanmış modelle. Eşiklerimizi yalnız 2018 verisiyle seçip 2019 koşusundan önce kilitledik."

**2:10–2:40 · Fiyat ve değer (Slayt 3, 6)**
"Pilot, doğrudan temin limiti olan 340 bin liranın altında; ihale beklemeden alınabilir. Kurum içinde çalışır, veri belediyeden çıkmaz. Hedefe inilirse İzmir'de yılda 10,8 milyon metreküp su kurtulur; örnek bir katsayıyla bu yaklaşık 2.350 ton karbon. Biz ekibin nereye bakacağını daraltıyoruz."

**2:40–3:00 · Kapanış (Slayt 7)**
"Sınırlarımızı da biliyoruz: sonuçlar simülasyonda ve yarışma şebekesinde, ilk işimiz gerçek bir belediyede saha pilotu. SKA 11 için iddiamız basit: daha az kayıp, belgelenebilir yönetim. Teşekkürler."

---

## Jüri sorularına hazır cevaplar

| Soru | Cevap | Dayanak |
|---|---|---|
| "Kazananlardan düşük skor almışsınız." | Evet. Onlar ölçümlere göre ayarlanmış (kalibre) hidrolik model kullandı; küçük belediyede o model yok. Biz alarmı ölçümlerden, yeri ayarlanmamış boru planı modelinden bularak 1. koşuda 12/23'e geldik. Konum hesabındaki bir hatayı düzeltince 15/23 oldu; oran Under Pressure ile aynı ama onların 4 yanlış alarmına karşı bizim 54. Eşikler iki koşuda da aynı, 2019'dan önce kilitli. | SOURCES_CHECK §5, §8.2; `battledim_2019.json` |
| "%32 / %40 düşük değil mi?" | 905 boruya 8 ölçer, yani 113 boruya bir ölçer. Rastgele bir boru göstermenin 300 m isabeti %5; biz %32, ölçer taşıyınca %40, büyük sızıntıda %64. Ekip 43 km yerine ~2 km boru dinliyor. Fark etme oranı ayrıca %97. | `osp_exp_b.json`, `ltown_topo_dist.npz` |
| "İkinci koşu hile değil mi, sonucu görüp düzelttiniz?" | Eşiklere ve alarm zamanlarına dokunulmadı; yalnız konumu hesaplayan kodda bir hata düzeltildi (imzalar ile ölçüm artığı farklı uzaydaydı). İki koşuyu da yayımlıyoruz ve kötüleşen yanını (yanlış alarm 54) da söylüyoruz. | #208, `battledim_2019.json` `post_loc_fix_run2` |
| "Hiç hidrolik model kullanmıyor musunuz?" | Alarm için kullanmıyoruz; yer bulmak için şebekenin boru planından kurulan, ölçümlere göre ayarlanmamış bir model kullanıyoruz. Belediyenin elinde boru planı olması yeterli; kalibrasyon şart değil. | `src/ml/detect.py`, `src/ml/sensitivity.py` |
| "2019 verisine hiç bakmadınız mı?" | Baktık: geliştirme sırasında bir ön denetimde. Eşikler bu veriye göre seçilmedi; yalnız 2018'deki 10 onarımla seçildi ve 2019 koşusundan önce commit edildi (`0457745`). Arayüzde de bu yazıyor. | Doğruluk sayfası, kıyas tablosu notu; SOURCES_CHECK §8.2 |
| "18 yanlış alarm çok değil mi?" | 1. koşuda resmî skorda 18, 2. koşuda 54. Şeffaf olalım: bir yılda toplam 854 alarm çıktı; 1. koşuda 12'si yeni sızıntı, 18'i yanlış, 824'ü zaten yakalanmış sızıntılar için tekrar (2. koşuda 15 / 54 / 785). Resmî skor tekrarları cezalandırmıyor, sahada ise ekip yükü. Aynı sızıntıya ait alarmları birleştirmek Yıl 2 işi. | `battledim_2019.json`, `alarms_eval_2019.json` |
| "Siemens, Qatium gibi araçlar zaten var, farkınız ne?" | Onlar SCADA'sı, GIS'i ya da bulutu olan idareler için. Biz SCADA bekleyen küçük belediyede 8 ölçerle başlıyor, alarmdan sonra ölçer taşıyoruz; kurum içinde, internetsiz, Türkçe ve Bakanlık raporu formatında çalışıyoruz. Saha referansımız henüz yok; onlarınki var. | Slayt 5 rakip tablosu, SOURCES_CHECK §8.5 |
| "Gerçek bir belediyede denendi mi?" | Hayır. Türkiye modülü gerçek açık veriyle çalışıyor; tespit ve yerleşim yarışma şebekesinde ve simülasyonda. İlk hedef saha pilotu. | — |
| "LoRaWAN'la çalışır mı?" | Kayıpsız iletimde 30 dakikalık raporlama yeterli. Ölçerler farklı anlarda veri kaybederse yanlış alarm 4 ila 5 kat artıyor; kayba dayanıklı sürüm Yıl 2'de. | SOURCES_CHECK §8.3, #224 |
| "Ceza riski var mı?" | Yönetmelikte TL ceza yok; denetim ve 2560 sayılı Kanun'a atıf var. Biz cezayla değil, belgeli raporla satıyoruz. | SOURCES_CHECK §2 |
| "Yeşil Belge için son tarih ne?" | Yönetmelik "en fazla üç yıl" diyor ama başlangıcı yazmıyor; tarih vermiyoruz. | SOURCES_CHECK §2 |

---

## Bu sunumda kullanılmayacaklar

SOURCES_CHECK §6 ve §7'deki her şey, ayrıca:
- TL fiyatı ya da TL tasarruf (su değeri doğrulanmadı)
- TÜBİTAK destek tutarları, Teknokent istisnası (kaynak denetiminden geçmedi)
- Burdur'un kayıp oranı tek rakam olarak
- "Kendi sensörümüzü üreteceğiz", "2028'e kadar sensör zorunlu" (Mustafa #233'te Yıl 3 için "kendi hidrant-üstü taşınabilir düğüm" önerdi; ekip bu satırı değiştirmeye karar verene kadar slayta girmez)
- "450 km yerine 300 m": 450 km Burdur'un şebekesi, sonuçlarımız L-Town'da (43 km). İkisini aynı cümlede birleştirme.
- "Dünya 1.si 33 ölçerle %56,5" ile bizim %32 / %40'ı yan yana koymak: biri 2019 yarışması, öteki kendi simülasyonumuz. 2019 kıyası yalnız 12/23 → 15/23 ve yanlış alarm 54 ile.
- 2. koşunun %65,2'sini yanlış alarm 54 söylenmeden
- Eski LoRa sayıları (TPR 0,50, "4,9 kat")
- Slayt 5'teki doğrulanmış 4 örnek dışında rakip adı ve özelliği (Product Hunt taraması kaynak denetiminden geçmedi)
