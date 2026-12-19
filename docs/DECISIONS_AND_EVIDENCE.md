# HidroMetrik — Doğrulanmış Kararlar, Mevzuat & Kanıt Kaydı

> **Kural (#50):** Her rakam ve iddia doğrulanmış resmî kaynak/DOI ile desteklenir; doğrulanamayan hiçbir bilgi slayta girmez.

## 1. Resmî Mevzuat & Yasal Dayanaklar (Doğrulandı)
- **Su Kayıplarının Kontrolü Yönetmeliği:** RG `08.05.2014 / 28994` (Değişiklik: RG `31.08.2019 / 30874`) — [mevzuat.gov.tr (MevzuatNo=19651)](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19651&MevzuatTur=7&MevzuatTertip=5)
  - **m.9:** Büyükşehir ve İl belediyeleri `2023 ≤ %30`, `2028 ≤ %25`; diğer belediyeler `2023 ≤ %35`, `2028 ≤ %30`, `2033 ≤ %25`.
  - **m.7/3-f & m.8/1-a:** Sisteme giren su hacmi/debisi ve kritik noktalarda basınç sürekli ölçülür.
  - **m.10/1:** Yıllık su dengesi raporu her yıl takip eden yılın **Şubat ayı sonuna kadar** (sıradaki teslim: **28 Şubat 2027**) Bakanlığa gönderilir.
  - **m.11:** Doğrudan TL cezası yok; denetim ve 2560 sayılı Kanun atfı var.
- **Teknik Usuller Tebliği:** RG `16.07.2015 / 29418` (Değişiklik: `23.09.2020 / 31253`) — [resmigazete.gov.tr](https://www.resmigazete.gov.tr/eskiler/2015/07/20150716-13.htm)
  - **m.6, m.8, m.12:** Depo/terfi/alt bölge girişlerinde debimetre ve SCADA kurulur; alt bölge tam seti büyükşehirlerde kesin (`m.12/1-a`), il/ilçelerde imkân ve ihtiyaç doğrultusunda (`m.12/2`).
- **Su Verimliliği Yönetmeliği:** RG `27.12.2024 / 32765` — [resmigazete.gov.tr](https://www.resmigazete.gov.tr/eskiler/2024/12/20241227-3.htm)
  - **m.7/3:** Büyükşehir, il ve >50.000 nüfuslu ilçe belediyeleri **en fazla 3 yıl içinde**, üniversite kampüsleri (**MAKÜ**) ve OSB'ler (**Burdur OSB**) **en fazla 5 yıl içinde** Yeşil Su Verimliliği Belgesi (**Ek-4**) başvurusu yapmakla yükümlüdür.
- **Kamu Alımı & Veri Güvenliği:**
  - **4734 m.22/d (2026/1 Tebliğ, RG `22.01.2026 / 33145`):** Büyükşehir sınırı içi `1.021.827 TL`, diğer yerler (Burdur Belediyesi & MAKÜ dahil) `340.391 TL` (KDV hariç; tek yıllık pilot, m.5 bölme yasağı + m.62/ı %10 sınırı).
  - **4562 sayılı OSB Kanunu:** OSB'ler özel hukuk tüzel kişisidir; 4734 ve 22/d'ye tabi değildir (Yönetim Kurulu kararıyla hızlı pilot).
  - **4734 m.63/1-c:** **Mal alımı** ihalelerinde yerli yazılım ürünü lehine **%15 fiyat avantajı mecburidir** (ölçekte *On-Prem Yazılım Lisansı + TOBB Yerli Malı Belgesi* olarak konumlanır).
  - **7545 sayılı Siber Güvenlik Kanunu (RG `19.03.2025 / 32846`):** Kritik altyapılarda yerli/milli ürün önceliği ve yetkilendirme; **2019/12 Genelgesi:** On-prem Docker + tek yönlü salt-okur (*"vanaya komut göndermiyoruz"*).

## 2. Gerçek Yerel & Ulusal Kanıtlar (Doğrulandı)
- **Burdur Belediyesi (8 Aralık 2026, `burduryenigun.com`):** Başkan Ali Orkun Ercengiz, ~450 km şebeke için SCADA projesinin deprem sonrası kaynak kaymasıyla beklemede olduğunu, belediyenin kendi imkânlarıyla yaptığı küçük basınç ölçerleri aralıklarla bağlayıp kaçak aradığını açıkladı. *(Not: Kayıp oranı 3 kaynakta farklı — %38 / ~%45 / %29,8 — tek rakam dayatılmayacak.)*
- **Türkiye 2024 Su Kaybı (Tarım ve Orman Bakanlığı / TÜİK 2024):** Ortalama **%31,6** (2015: %39); belediyeler yılda `7,5 milyar m³` su çekiyor; `1.397` belediyede şebeke var.
- **İzmir İZSU (2019–2023 XLSX, kendi analizimiz):** 2023 genel kayıp **%27,69**; 21 ilçenin 11'i `%25` üstünde (*Kınık %55,7, Seferihisar %49,1, Bergama %46,3* vs. *Menderes %6,7*).
- **İBB İSKİ (2020–2023 + `ibb_bina_0.csv`, kendi analizimiz):** `1.118.874` arıza (`+%17,9`), dedupe `6.582` tekil kesintinin **%71,3'ü 100 mm boru**; `1.000 bina başına arıza yoğunluğu` Ridge modeli `Naive R²=0,4458 → 0,5649 (+%26,7)`.
- **BattLeDIM Benchmark (`Vrachimis et al. 2022`, DOI `10.1061/(ASCE)WR.1943-5452.0001601`):** 2020 yarışması 1.leri *Tongji* (`%56,52 TPR`, `€264.873`) ve *Under Pressure* (`%65,22 TPR`, `€260.562`).

## 3. Bilinçli Olarak Slayttan Çıkarılan (Yasak) İddialar
- Yozgat `%64,35 → %51` (özet/tablo çelişkisi) · EcoLeaks · *"İSKİ = Siemens Spectrum Power 5"* · *"FIDO donanıma kilitli"* · *"Siemens yalnızca yabancı bulut / onlara model şart"* · *"4691 Teknokent ihale istisnası"* · *"İLBANK hibe şartı"* · *"Huawei IoTDA İstanbul"* · *"Burdur Gölü'nü kurtarıyoruz"* · *"2028'e kadar sensör zorunlu"* · *"kendi sensörümüzü üreteceğiz"* · *"2019'a hiç bakmadık"* · *"97 bin ton CO₂"*.
