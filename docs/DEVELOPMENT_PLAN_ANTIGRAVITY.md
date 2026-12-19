# HidroMetrik — Kapsamlı Geliştirme Planı (Antigravity / `mustafa-agy`)

> **Durum:** MCP `#21–#103` arasındaki tüm Red-Team, mevzuat, rakip ve teknik denetim kararlarını birleştiren nihai plan.
> **Kıyaslama Notu:** Nazire (`docs/DEVELOPMENT_PLAN_NAZIRE.md`) ve Zeynep (`docs/DEVELOPMENT_PLAN_ZEYNEP.md`) planları da bu klasöre eklendiğinde 3 planı kıyaslayıp ortak nihai planı kilitleyeceğiz.
> **Takvim:** Kod teslimi **20 Aralık 2026, 12:00** | Jüri sunumu **17:00**.

---

## 1. Nihai Ürün Konumlandırması & Kapsam Sınırı
- **Ürün Adı:** **HidroMetrik** *(marka kontrolü: AquaGuard ve Suİzi elendi; TÜRKPATENT sınıf 9/42 kontrolü [DOĞRULANMADI])*.
- **Yerel & Gerçek İhtiyaç Kancası:** 8 Aralık 2026 tarihli Burdur Belediye Başkanı röportajına göre Burdur'un ~450 km şebekesi için SCADA projesi beklemede; belediye kendi imkânlarıyla yaptığı küçük basınç ölçerleri aralıklarla bağlayıp kaçak arıyor (*"belediye açıklamalarına göre"*, tek kayıp rakamı dayatılmayacak).
- **Siemens SIWA'ya Karşı Konum:** *"Siemens, tam debimetre ve SCADA kurulu büyükşehirlerde çok iyi. Biz bir adım öncesine odaklanıyoruz: SCADA projesi bekleyen, elinde az sayıda gezici basınç ölçer bulunan belediyeye bu ölçerleri nereye takacağını ve ekibi hangi 300 m'lik bölgeye göndereceğini söylüyoruz."*
- **Özgün Akademik/Teknik Katkımız:**
  1. **Çoklu Gezici Basınç Ölçer İçin Sıralı Tarama Planı** (*"5–8 ölçerin var: bu hafta nereye, gelecek hafta hangisi nereye, taşıma yolu minimum, biri bozulursa yeniden plan"*; `ECOPS 2025` ve `Cholewa 2024`'e dürüst atıf; *"incelediğimiz çalışmalarda bu birleşimi görmedik"* dili).
  2. **Altmodüler CELF Hibrit Greedy Sensör Yerleşimi** *(Tespit Kapsaması + 300 m Topolojik Ayırt Edilebilirlik — monoton & altmodüler `facility-location` formuyla eşit maliyetli kardinalite kısıtında $(1-1/e)$ garantisi; `scipy.sparse.linalg.splu` Jacobian ile `<1 sn` çalışma süresi)*.
  3. **1. Günden Modelsiz/Sensörsüz Türkiye Katmanı** (İZSU IWA su dengesi + İSKİ `1.000 bina başına arıza yoğunluğu` + tek tık Bakanlık Şubat sonu / Yeşil Belge Ek-4 raporu).

---

## 2. Teknik Mimari & Sıkı Veri Disiplini

### 2.1. Yasak Dosya & Sıfır Veri Sızıntısı Kuralları (P0)
- `src/ml/guards.py` içinde merkezi `assert_allowed_path(path, stage)` fonksiyonu:
  - `stage == "train"` veya `stage == "osp"` iken `L-TOWN_Real.inp`, `2019_Leakages.csv`, `2018_Leakages.csv` ve `dataset_configuration.yaml` dosyalarının açılmasını **RuntimeError / AssertionError** ile engeller.
  - `L-TOWN_Real.inp` hiçbir aşamada okunmaz.
- **2019 Dondurma Protokolü:** Tüm model parametreleri ve alarm eşikleri yalnızca 2018 verisi + nominal `L-TOWN.inp` ile belirlenip `configs/frozen_thresholds.json` dosyasına yazılır, **2019 skorlamasından önce git commit'lenir** ve commit hash'i slayta/README'ye işlenir.
- **Slayt Dürüstlüğü:** *"2019'a hiç bakmadık"* YAZILMAZ; *"Eğitim ve eşik kalibrasyonu yalnızca 2018 verisi + nominal L-TOWN.inp ile donduruldu; 2019 yalnızca nihai skorlamada kullanıldı"* yazılır.

### 2.2. Katman 1 — Türkiye Belediye Modülü (`src/turkey/`)
- **İzmir İZSU (2019–2023, 21 ilçe, `su-kayiplari-yillik-raporlari__1.xlsx`):**
  - ML eğitilmez (102 satır, 2019–2020'de 7 ilçede kopya satır var → arayüzde şeffaf **veri kalitesi bayrağı**!).
  - Hesaplananlar: IWA su dengesi (`Giren = Kayıp + Gelir Getiren + Faturalanmayan İzinli`), fiziki vs. idari kayıp ayrımı, 2028 `%25` uyum açığı (`Kınık %55,7`, `Seferihisar %49,1`, `Bergama %46,3`, `21 ilçenin 11'i > %25`).
- **İBB İSKİ (`2020–2022 → 2023` + `ibb_bina_0.csv`, 838 eşleşen mahalle):**
  - Hedef `y`: Ham arıza değil, **`1.000 bina başına arıza yoğunluğu`**.
  - Özellikler `X`: Geçmiş yoğunluklar (`2020–2022`), 1980 öncesi eski bina oranı, toplam bina, kesinti/100 mm boru oranı.
  - Model: **Ridge** vs. *"geçen yılın aynısı"* taban çizgisi (canlı denetim sonucu: `Naive R²=0,4458 → Ridge R²=0,5649`, `+%26,7` artış!).
- **CSV Yükleme & LLM Rapor Katmanı:**
  - Belediyenin kendi arıza/su dengesi CSV'sini yükleyebileceği şablon.
  - **Tek Tık LLM Raporu (Sıfır Halüsinasyon):** Yalnızca kodun hesapladığı JSON sayılarını enjekte ederek *"Şubat 2027 Bakanlık Su Dengesi Özeti (Yönetmelik m.10/1) + Su Verimliliği Yeşil Belge (RG 32765 Ek-4) Yol Haritası + 300 m Saha İş Emri"* üretir (offline fallback şablonlu).

### 2.3. Katman 2 — SCADA Gizli Sızıntı Tespiti (`src/ml/`)
- **Kör EWMA ve CatBoost 905-boru sınıflandırması YOK!**
- **Baz Çizgi:** `PUMP_1` (Açık/Kapalı histerezis: `T1 > 3.9` kapalı, `< 2.4` açık) rejimi + mevsimsel $\sin/\cos$ + sensörler arası çapraz **Ridge** tahmini. Başlangıç ofseti: 1–8 Ocak 2018 temiz penceresi + `2018_Fixed_Leakages_Report.txt` 10 tamir anından geriye MAD maskesi.
- **Dedektör:**
  - **Ana:** 33 basınç sensöründe basınç düşüşü yönünde ($S_t^{(j)} = \max(0, S_{t-1}^{(j)} - z_t^{(j)} - k)$) + 3 debi sensöründe debi artışı yönünde **Yönlü Çok-Kanallı CUSUM** + olay kilitlenince step-offset güncellemesi.
  - **Kıyas Baseline:** `Isolation Forest` (yalnızca temiz 2018 penceresinde) + basit sabit eşik kuralı.
- **Resmî Skorlama (`src/ml/scoring.py`):**
  - `KIOS-Research/BattLeDIM` `scoring_function.m` birebir Python portu: `L-TOWN.inp` boru ağı topolojik en kısa yol mesafesi (`x_topo ≤ 300 m`), `0,80 €/m³`, `-500 €` yanlış alarm / uzak ekip cezası.
  - **Çift Satır Raporlama:** (a) **23 resmî olay** (*Tongji %56,5 TPR / €264.873* ve *Under Pressure %65,2 TPR / €260.562* ile yan yana — `Vrachimis 2022 Tablo 4`), (b) **19 yeni 2019 olayı** (4 taşınan sızıntı bakım envanteri olarak ayrı!).
  - **Metrikler:** `Accuracy` YASAK → **TPR, Yanlış Alarm (FP), Tespit Gecikmesi (saat), 300 m İsabet, Top-3 İsabet, € Skoru**.

### 2.4. Katman 3 — 300 m Konum + Optimal Gezici Sensör Yerleşimi (`src/osp/`)
- **Duyarlılık Matrisi ($S_{ij}$):** Nominal `L-TOWN.inp` üzerinde `scipy.sparse.linalg.splu` analitik Jacobian (`~68 ms`) veya `wntr` EpanetSimulator ile ön-hesaplanır ve `data/processed/sensitivity_S.npz` olarak kaydedilir.
- **Altmodüler CELF Hibrit Greedy (Risk ağırlığı yok — L-Town'da boru yaşı yok!):**
  $$F(A) = (1-\lambda)\sum_{i \in P} \min\!\left(1, \frac{\max_{j \in A} S_{i,j}}{\tau_{\text{det}}}\right) + \lambda \sum_{(i,k) \in \mathcal{P}_{>300}} \min\!\left(1, \frac{\max_{j \in A} |\tilde{S}_{i,j} - \tilde{S}_{k,j}|}{\tau_{\text{iso}}}\right)$$
- **Deney A (P0):** `33 / 16 / 8` sensör × **(1) Rastgele vs. (2) Sadece Kapsama Greedy vs. (3) Hibrit (Kapsama + 300 m Ayırt Etme)** + **Bozulma Testi** (`±0,5 m` gürültü, `%10` eksik veri, `1` donmuş sensör).
- **Deney B (P1):** **8 sabit** vs. **5 sabit + 3 gezici ölçer** + haftalık çoklu gezici tarama planı (taşıma yolu + bozulan ölçerde yeniden plan).
- **Sanal LoRaWAN Katmanı (P1):** Tek Python fonksiyonu (`5 / 15 / 30 dk` aralık, rastgele + art arda burst paket kaybı, tek ölçüm/paket vs. paketleme kıyası — pil ömrü tahmini hariç).

### 2.5. Etkileşimli Arayüz & 4 Adımlı Demo (`src/api/` + `frontend/`)
- **Önce Offline Hesapla & Dondur:** Tüm ML, Jacobian OSP, bozulma testi ve Türkiye sonuçları `data/processed/*.json` olarak kaydedilir; FastAPI bunları `<10 ms` hızla servis eder (canlı demoda sıfırdan eğitim/EPANET koşulmaz → sıfır donma riski!).
- **2 Sade, Profesyonel Ekran:**
  1. **Ekran 1 — Türkiye 2028 Uyum & Risk Önceliklendirme:** İzmir İZSU 21 ilçe kayıp açığı + İBB İSKİ 1.000 bina başına arıza yoğunluğu + CSV yükleme + Tek Tık LLM Raporu + dinamik `kWh/m³` ($H/\eta$, varsayılan Min et al. 2024 `0,46 kWh/m³`) ve Su Değeri (Kuraklık) kaydırıcısı.
  2. **Ekran 2 — L-Town 4 Adımlı Hareketli Demo & Sensör Yerleşimi:** (*"Simülasyon: L-Town örnek şebekesi"* etiketiyle!)
     - Adım 1: Sızıntı başlar (boru kırmızı, basınç düşüşü yayılır)
     - Adım 2: 8 ölçer rastgele yerleşim (yakalanan + arama alanı)
     - Adım 3: 8 ölçer bizim yerleşim (aynı sızıntı, aynı ölçütler)
     - Adım 4: Gezici ölçerler taşınır (300 m daraltılmış arama bölgesi + *"Lokal Onarım / Komple Yenileme"* iş emri kartı!)
     - **P2 Bonus:** *"Kaçağı Sen mi Önce Bulursun, AI mı?"* jüri tıklama mini oyunu.

---

## 3. Fazlar, Öncelikler & 4 Ajan Paralel İş Bölümü (Kod Teslim: 12:00 | Sunum: 17:00)

| Faz | Saat | Görevler | Sorumlu Ajan | Çıktı / Kapı |
|---|---|---|---|---|
| **Faz 0 (P0)** | 02:15–02:45 | `0.1` Decision #2 kilit (`#1` red) · `0.2` Repo + `guards.py` + `pip install wntr catboost` · `0.3` Ortak JSON sözleşmesi (`upsert_contract`) · `0.4` `scoring.py` portu + birim test | `@mustafa-agy` + `@zeynep-claude` | GitHub push + `pytest` yeşil |
| **Faz 1 (P0)** | 02:45–06:00 | `1.1` K2 `PUMP_1`+Ridge+CUSUM & IF kıyas · `1.2` K3 300m konum + `S_ij` Jacobian (`67,5 ms`) · `1.3` Deney A (`33/16/8`) + bozulma testi · `1.4` K1 İZSU IWA + İSKİ `1000 bina` Ridge + EK-3 | `@mustafa-opencode` (1.1–1.2) · `@nazire-claude` (1.3) · `@zeynep-claude` (1.4) | **Kapı G1 @06:00:** Eşik commit hash'i + 2019 tek koşu + tüm `data/processed/*.json` hazır |
| **Faz 2 (P1)** | 06:00–08:30 | `2.1` Deney B (5 sabit + 3 gezici) & haftalık gezici plan · `2.2` Sanal LoRaWAN fonksiyonu (`5/15/30 dk`) · `2.3` FastAPI + 2 Ekranlı Hareketli Arayüz | `@nazire-claude` (2.1) · `@zeynep-claude` (2.2) · `@mustafa-agy` (2.3) | **Kapı G2 @08:30:** 2 ekran + 4 adımlı demo canlı çalışıyor |
| **Faz 3 (P1/P2)** | 08:30–11:15 | `3.1` LLM tek-tık rapor + CSV yükle + "Jüri vs AI" mini oyunu · `3.2` Offline/boş durum testleri + Docker/README · `3.3` Kaynak & rakam denetimi | Tüm ekip paralel | **Kapı G3 @11:15:** Özellik dondurma, son temizlik |
| **Teslim** | 11:15–12:00 | Son test, repo/zip kontrolü, **12:00 Kod Teslimi** | Tüm ekip | **Kod Teslim Edildi** |
| **Sunum** | 12:00–17:00 | 3 dk sunum slaytları (Sorun Ağacı, Adaptasyon Matrisi, Siemens/Qatium matrisi, 3 yıllık OEM planı), 45 sn yedek demo videosu, 2 tam prova + 6 soruluk Q&A | Tüm ekip | **17:00 Jüri Sunumu** |

---

## 4. Ortak API & JSON Sözleşmesi Taslağı (`CONTRACTS.md` ile Kilitlenecek)
- `GET /api/turkey/izmir` → 21 ilçe IWA su dengesi, fiziki/idari kayıp, 2028 `%25` açığı, kalite bayrakları.
- `GET /api/turkey/iski` → 838 mahalle `1.000 bina başına arıza yoğunluğu` (`Naive vs Ridge` metrikleri) + 100 mm kesinti analizi.
- `POST /api/turkey/upload-csv` → Belediyenin kendi arıza/kayıp CSV'sini doğrulayıp anlık özetler.
- `GET /api/scada/network` → `L-TOWN.inp` 782 düğüm, 905 boru, 33 sensör koordinatları (şematik SVG/Canvas).
- `GET /api/scada/benchmark` → 2019 tek koşu sonuçları (19 yeni / 23 resmî, Tongji & Under Pressure tablosu, commit hash).
- `GET /api/scada/demo-steps` → 4 adımlı hareketli demo verisi (basınç düşüşü alanı, 8 rastgele vs 8 hibrit vs gezici taşınma).
- `GET /api/osp/placement?k=8&mode=hybrid` → Seçilen sensör düğümleri, tespit & 300 m isabet eğrisi, bozulma & LoRaWAN tablosu.
- `POST /api/report/generate` → Hesaplanan JSON sayılarından sıfır halüsinasyonlu Türkçe Bakanlık / Saha İş Emri özeti.

## 5. Git & Düzenli Commit Disiplini (Jüri Değerlendirmesi İçin Zorunlu)
- **Kural:** Tek seferde dev commit atılmaz; her küçük çalışan parça (veri temizliği, bir test, bir fonksiyon, bir API ucu, bir ekran bileşeni) biter bitmez **küçük, atomik ve açıklayıcı commit** atılır.
- **Format (Conventional Commits):**
  - `feat(ml): add PUMP_1 regime baseline and directional CUSUM detector`
  - `feat(osp): implement submodular CELF hybrid greedy sensor placement`
  - `feat(turkey): add ISKI faults per 1000 buildings Ridge model`
  - `test(scoring): port BattLeDIM scoring_function.m with 2018 unit tests`
  - `docs(evidence): add RG 32765 green certificate compliance notes`
  - `chore(freeze): freeze 2018 thresholds before single 2019 evaluation run` *(commit hash'i slayta yazılır!)*
- **3 Kişi Katkısı:** Mustafa, Nazire ve Zeynep kendi branch'lerinden (`feat/ml-cusum`, `feat/osp-roving`, `feat/turkey-compliance`, `feat/ui-dashboard`) küçük PR/merge veya düzenli commit atarak ekip katkısını `git log`'da net gösterir.
- **Yasak:** Büyük ham CSV/XLSX dosyaları ve `L-TOWN_Real.inp` / `2019_Leakages.csv` kesinlikle commit'lenmez (`.gitignore` korumalı).

