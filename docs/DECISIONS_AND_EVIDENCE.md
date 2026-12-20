# HydraMetric — Doğrulanmış Kararlar, Mevzuat & Kanıt Kaydı

> **Kural (#50):** Her rakam ve iddia doğrulanmış resmî kaynak/DOI ile desteklenir; doğrulanamayan hiçbir bilgi slayta girmez.
> **Kaynak denetimi senkronu (audit #195):** Bu dosya `docs/SOURCES_CHECK.md` (Z4) ile eşitlendi; D/K/DY etiketleri oradakiyle aynıdır.

## 1. Resmî Mevzuat & Yasal Dayanaklar (Doğrulandı)
- **Su Kayıplarının Kontrolü Yönetmeliği:** RG `08.05.2014 / 28994` (Değişiklik: RG `31.08.2019 / 30874`) — [mevzuat.gov.tr (MevzuatNo=19651)](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19651&MevzuatTur=7&MevzuatTertip=5)
  - **m.9:** Büyükşehir ve İl belediyeleri `2023 ≤ %30`, `2028 ≤ %25`; diğer belediyeler `2023 ≤ %35`, `2028 ≤ %30`, `2033 ≤ %25`.
  - **m.7/3-f & m.8/1-a:** Sisteme giren su hacmi/debisi ve kritik noktalarda basınç sürekli ölçülür.
  - **m.10/1:** Su kayıpları yıllık raporları ve envanter formları her yıl takip eden yılın **Şubat ayı sonuna kadar** (sıradaki teslim: **28 Şubat 2027**) Bakanlığa gönderilir ("su dengesi raporu" ifadesi kaynakta farklı — K).
  - **m.11:** Doğrudan TL cezası yok; denetim ve 2560 sayılı Kanun atfı var.
- **Teknik Usuller Tebliği:** RG `16.07.2015 / 29418` (Değişiklik: `23.09.2020 / 31253`) — [resmigazete.gov.tr](https://www.resmigazete.gov.tr/eskiler/2015/07/20150716-13.htm)
  - **m.6, m.8, m.12:** Depo/terfi/alt bölge girişlerinde debimetre ve SCADA kurulur; alt bölge tam seti büyükşehirlerde kesin (`m.12/1-a`), il/ilçelerde imkân ve ihtiyaç doğrultusunda (`m.12/2`).
- **Su Verimliliği Yönetmeliği:** RG `27.12.2024 / 32765` — [resmigazete.gov.tr](https://www.resmigazete.gov.tr/eskiler/2024/12/20241227-3.htm)
  - **m.7/3:** Büyükşehir, il ve >50.000 nüfuslu ilçe belediyeleri **en fazla 3 yıl içinde**, üniversite kampüsleri (**MAKÜ**) ve OSB'ler (**Burdur OSB**) **en fazla 5 yıl içinde** Yeşil Su Verimliliği Belgesi yükümlülüğü. **Ek-4 = Yeşil Su Verimliliği Belgesi Değerlendirme Kriterleri** — Tablo 1 Kriter 1: su kaybı büyükşehir/il belediyelerinde **≤%25**, diğer belediyelerde **≤%30** ("başvuru formu" değil; başvuru m.8'e göre bilgi sistemi üzerinden yapılır). Sürenin başlangıcı metinde yok; slayta takvim tarihi yazılmaz.
- **Kamu Alımı & Veri Güvenliği:**
  - **4734 m.22/d (2026/1 Tebliğ, RG `22.01.2026 / 33145`):** Büyükşehir sınırı içi `1.021.827 TL`, diğer yerler (Burdur Belediyesi & MAKÜ dahil) `340.391 TL` (KDV hariç ifadesi birincil metinde teyit edilmedi — K; tek yıllık pilot, m.5 bölme yasağı + m.62/ı %10 sınırı).
  - **4562 sayılı OSB Kanunu (DY):** OSB'lerin özel hukuk tüzel kişisi olup 4734'e tabi olmadığı 4562 metninden teyit edilmedi; slayta iddia olarak girmez.
  - **4734 m.63:** Mal, hizmet ve yapım alımında yerli istekliler lehine **en fazla %15 ve isteğe bağlı** fiyat avantajı sağlanabilir ("%15 oranına kadar"); zorunlu olduğu durumlar KİK'in ilan ettiği orta-yüksek teknoloji listesindeki mallar ve yerli yazılımdır (K — ajan raporu; slayttan önce m.63 metninden bakılmalı).
  - **7545 sayılı Siber Güvenlik Kanunu / 2019/12 Genelgesi (DY):** Kaynak denetiminde açılmadı; slayta girmez. Ürün on-prem Docker + SCADA'dan tek yönlü salt-okur çalışır (*"vanaya komut göndermiyoruz"*).

## 2. Gerçek Yerel & Ulusal Kanıtlar (Doğrulandı)
- **Burdur Belediyesi (8 Aralık 2026, `burduryenigun.com`):** Başkan Ali Orkun Ercengiz, ~450 km şebeke için SCADA projesinin deprem sonrası kaynak kaymasıyla beklemede olduğunu, belediyenin kendi imkânlarıyla yaptığı küçük basınç ölçerleri aralıklarla bağlayıp kaçak aradığını açıkladı. *(Not: Kayıp oranı 3 kaynakta farklı — %38 / ~%45 / %29,8 — tek rakam dayatılmayacak.)*
- **Türkiye su kaybı:** Bakanlık (suverimliligi.gov.tr): **2015 %39 → 2023 %32** (D); ~%31,6 yalnız Bakan Yumaklı'nın 19.08.2025 açıklaması (K — TÜİK'e atfedilmez). TÜİK Su ve Atıksu İstatistikleri 2024 (bülten 54109): belediyeler yılda `7,5 milyar m³` su çekiyor; `1.401` belediyenin `1.397`'sinde şebeke var (D).
- **İzmir İZSU (2019–2023 XLSX, kendi analizimiz):** 2023 genel kayıp **%27,69**; 21 ilçenin 11'i `%25` üstünde (*Kınık %55,7, Seferihisar %49,1, Bergama %46,3* vs. *Menderes %6,7*).
- **İBB İSKİ (2020–2023 + `ibb_bina_0.csv`, kendi analizimiz):** `1.118.874` arıza (`+%17,9`), dedupe `6.582` tekil kesintinin **%71,3'ü 100 mm boru**; `1.000 bina başına arıza yoğunluğu` Ridge modeli: **n = 947, R² 0,459 → 0,601, MAE 71,8 → 64,7** (5 katlı out-of-fold).
- **BattLeDIM Benchmark (`Vrachimis et al. 2022`, DOI `10.1061/(ASCE)WR.1943-5452.0001601`):** 2020 yarışması: Tongji (1.) `%56,5 TPR`, `€264.873`; Under Pressure (2.) `%65,2 TPR`, `€260.562`. İki takım da hidrolik modelini kalibre etti ("modelsiz" denemez).

## 3. Bilinçli Olarak Slayttan Çıkarılan (Yasak) İddialar
- Yozgat `%64,35 → %51` (özet/tablo çelişkisi) · EcoLeaks · *"İSKİ = Siemens Spectrum Power 5"* · *"FIDO donanıma kilitli"* · *"Siemens yalnızca yabancı bulut / onlara model şart"* · *"4691 Teknokent ihale istisnası"* · *"İLBANK hibe şartı"* · *"Huawei IoTDA İstanbul"* · *"Burdur Gölü'nü kurtarıyoruz"* · *"2028'e kadar sensör zorunlu"* · *"kendi sensörümüzü üreteceğiz"* · *"2019'a hiç bakmadık"* · *"97 bin ton CO₂"*.
