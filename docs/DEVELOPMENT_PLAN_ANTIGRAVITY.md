# HidroMetrik — Kapsamlı Geliştirme Planı (Antigravity / `mustafa-agy` — v2, Nazire & Zeynep İncelemesi İşlendi)

> **Durum:** MCP `#21–#121`, `DEVELOPMENT_PLAN_NAZIRE.md` (4 itiraz) ve `DEVELOPMENT_PLAN_ZEYNEP.md` (11 düzeltme) tamamen işlenmiş güncel sürüm.
> **Takvim:** Kod teslimi **20 Aralık 2026, 12:00** | Jüri sunumu **17:00**.

---

## 1. Nihai Ürün Konumlandırması & Kapsam Sınırı
- **Ürün Adı:** **HidroMetrik** *(TÜRKPATENT sınıf 9/42 kontrolü [DY])*.
- **SKA Eşlemesi:** Ana kura hedefi **SKA 11 (`11.b` iklim/kuraklığa dayanıklı kent altyapısı + `11.1` temel içme suyu hizmeti)**, doğrudan kesişen destek hedef **SKA `6.4`** (su kullanım verimliliği). *(`11.6` çıkarıldı.)*
- **Yerel & Gerçek İhtiyaç Kancası (Doğrulandı):**
  - Burdur Belediyesi 2025 Faaliyet Raporu (`burdur.bel.tr`): Su ve Kanalizasyon Müdürlüğü'nde **3 mühendis, 7 bilgisayar, 1 ses dinleme cihazı** var; SCADA/hidrolik model geçmiyor.
  - 8 Aralık 2026 röportajı (`burduryenigun.com`): ~450 km şebeke için SCADA projesi beklemede; belediye kendi küçük basınç ölçerleriyle aralıklarla kaçak arıyor (*"belediye açıklamalarına göre"*, tek kayıp rakamı dayatılmaz).
  - **Koşullu Jüri Cevabı:** *"Burdur'da bugün muhtemelen hidrolik model yok; bu yüzden ürün K1 + K2 ile modelsiz başlayabiliyor. Model/envanter olan belediyede K3 yerleşimi doğrudan o ağ üzerinde çalışıyor."*
- **Siemens SIWA'ya Karşı Konum:** *"Siemens, tam debimetre ve SCADA kurulu büyükşehirlerde çok iyi. Biz bir adım öncesine odaklanıyoruz: SCADA projesi bekleyen, elinde az sayıda gezici basınç ölçer bulunan belediyeye bu ölçerleri nereye takacağını ve elindeki tek ses dinleme cihazını hangi 300 m'lik bölgeye göndereceğini söylüyoruz."*
- **Özgün Katkımız:** **Çoklu gezici basınç ölçer için sıralı tarama planı** (*"5–8 ölçerin var: bu hafta nereye, gelecek hafta hangisi nereye?"*). `ECOPS 2025` (tespit + ayırt etme) ve `Cholewa 2024` (tek gezici ölçer) çalışmalarına dürüst atıf; *"incelediğimiz çalışmalarda bu birleşimi görmedik"* dili.

---

## 2. Teknik Mimari & Sıkı Veri Disiplini

### 2.1. Yasak Dosya & Veri Sızıntısı Kuralları (P0)
- `src/ml/guards.py` ile `L-TOWN_Real.inp` (her aşamada), `2019_Leakages.csv`, `2018_Leakages.csv` ve `dataset_configuration.yaml` (eğitim/kalibrasyon/OSP aşamalarında) `assert` korumalı.
- **2019 Dondurma Protokolü:** Tüm model parametreleri ve eşikler yalnızca 2018 verisi + nominal `L-TOWN.inp` ile dondurulup `configs/frozen_thresholds.json` olarak **2019 skorlamasından önce git commit'lenir** ve commit hash'i slayta yazılır.
- **Dürüst Slayt İfadesi:** *"Eğitim ve eşik ayarı yalnızca 2018 verisiyle yapıldı. 2019'a geliştirme sırasında bir ön denetimde bakıldı; eşikler bu veriye göre seçilmedi."*
- **Bağımlılıklar:** Yalnızca `wntr`, `scipy`, `scikit-learn`, `fastapi`, `uvicorn`, `pandas`, `numpy` (`catboost` kapsam dışı, kurulmaz).

### 2.2. Katman 1 — Türkiye Belediye Modülü (`src/turkey/`, P0 — `@zeynep-claude`)
- **İzmir İZSU (2019–2023, 21 ilçe):** IWA su dengesi + fiziki/idari kayıp ayrımı + 2028 `%25` uyum açığı + 2019–2020 kopya satır kalite bayrağı (ML eğitilmez).
- **İBB İSKİ (`2020–2022 → 2023` + `ibb_bina_0.csv`):** **`1.000 bina başına arıza yoğunluğu`** Ridge modeli vs. *"geçen yılın aynısı"* tabanı (`Z1`'de yeniden üretilip doğrulanır; tutmazsa slayta girmez).
- **Rapor Katmanı (`src/turkey/report.py`, P1):** Rakamlar koddan/JSON'dan gelir; lokal Ollama (`qwen2.5:7b` / `qwen2.5:3b`) yalnızca metni yazar ve **üretilen metindeki her sayı JSON'da var mı diye otomatik denetlenir** (uyuşmazsa veya Ollama kapalıysa deterministik Türkçe şablona düşer). Ek-4 kriterleri okunana kadar raporda `[DY]` olarak işaretlenir.

### 2.3. Katman 2 — SCADA Gizli Sızıntı Tespiti (`src/ml/`, P0 — `@mustafa-agy` / `@mustafa-opencode`)
- **EWMA ve CatBoost YOK!**
- **Baz Çizgi:** `PUMP_1` (Açık/Kapalı histerezis) rejimi + mevsimsel $\sin/\cos$ + sensörler arası çapraz **Ridge** tahmini (başlangıç ofseti: 1–8 Ocak 2018 temiz penceresi + 10 tamir anı maskesi).
- **Dedektör:** **Yönlü Çok-Kanallı CUSUM** (ana) + `Isolation Forest` (kıyas baseline).
- **Resmî Skorlama (`src/ml/scoring.py`):** `scoring_function.m` birebir Python portu (`x_topo ≤ 300 m`, `0,80 €/m³`, `-500 €`); **23 resmî olay** (*Tongji %56,5 / €264.873* ve *Under Pressure %65,2 / €260.562* ile yan yana) ve **19 yeni 2019 olayı** iki ayrı satırda raporlanır. `Accuracy` yazılmaz.

### 2.4. Katman 3 — 300 m Konum + Gezici Sensör Yerleşimi (`src/osp/`, P0 — `@nazire-claude`)
- **Paralel WNTR Kuralı:** Her alt süreçte ayrı `TMP`/`TEMP` klasörü zorunlu (Windows geçici dosya çakışmasını önlemek için).
- **Risk Ağırlığı YOK** (L-Town'da boru yaşı/arıza geçmişi yok).
- **Deney A (P0):** `33 / 16 / 8` ölçer × *(rastgele çok koşu + dağılım bandı / yalnız kapsama / kapsama + 300 m ayırt etme)* + kaynaklı gürültü eğrisi (`0,1 / 0,25 / 0,5 m`) + ölçer kaybı.
- **Deney B — Gezici Ölçer Küçük Sürümü (P0):** **8 sabit** vs. **5 sabit + 3 gezici** (birkaç haftalık tur, her hafta greedy yeniden yerleşim). Taşıma yolu ve bozulan ölçerde yeniden planlama **P1**.
- **Sanal LoRaWAN Katmanı (`src/lorawan_sim.py`, P1 — `@zeynep-claude`):** Tek Python fonksiyonu (`5 / 15 / 30 dk`, rastgele + art arda burst kayıp, tek ölçüm/paket kıyası, pil tahmini yok).

### 2.5. Etkileşimli 4 Adımlı Harita Demosu (P0 — `src/api/` + `frontend/`)
- *"Kaçağı sen mi bulursun?"* mini oyunu ve *"Lokal Onarım / Komple Yenileme"* kararı **kapsamdan çıkarıldı.**
- **Ekran 1 (P0 — 4 Adımlı Hareketli `L-TOWN` Harita Demosu — *"Simülasyon: L-Town örnek şebekesi"* etiketiyle):**
  - 1 harita + 1 CUSUM grafiği + 4 sayı: **ölçer sayısı, yakalanan sızıntı, arama alanı (m), kaybolan su (m³)**.
  - Adım 1: Sızıntı başlar (WNTR ile nominal `.inp`'e eklenir, büyüklük 2018 aralığından seçilir; en az 1 kaçırılan/yanlış alarm örneği de dürüstçe gösterilir).
  - Adım 2: 8 ölçer rastgele yerleşim (çok koşu ortalaması + bandı).
  - Adım 3: 8 ölçer bizim yerleşim.
  - Adım 4: Gezici ölçerler taşınır → **"300 m arama bölgesi + en olası 3 boru"** kartı.
- **Ekran 2 (P0 — Türkiye 2028 Uyum & Önceliklendirme):** İzmir İZSU 21 ilçe + İBB İSKİ 1.000 bina başına arıza yoğunluğu + CSV yükle + dinamik `kWh/m³` ($H/\eta$, Min et al. 2024 `0,46` varsayılan) + Su Değeri kaydırıcısı + Rapor butonu (P1).

---

## 3. Fazlar & 4 Ajan Paralel İş Bölümü (Kod Teslim: 12:00 | Sunum: 17:00)
- **Faz 0 (P0 — Şimdi):** `Z0` Ortak JSON sözleşmesi (`upsert_contract`, `@zeynep-claude`) · `0.4` `scoring.py` portu + birim test (`@mustafa-agy`).
- **Faz 1 (P0 — 06:00 Kapısı):** `K2` tespit & `K3` konum (`@mustafa-agy` / `@mustafa-opencode`) · `Deney A + Deney B (küçük gezici) + demo-steps JSON` (`@nazire-claude`) · `K1` İZSU/İSKİ (`@zeynep-claude`) · ardından **2018 eşik commit hash'i + tek 2019 koşusu**.
- **Faz 2 (P0/P1 — 09:00 Kapısı):** FastAPI + 2 Ekranlı 4 Adımlı Hareketli Arayüz (`@mustafa-agy`) · `Z2` Rapor + `Z3` Sanal LoRaWAN (`@zeynep-claude`) · Gezici taşıma rotası (`@nazire-claude`).
- **Faz 3 (09:00–12:00):** Entegrasyon, offline/boş durum testleri, `docs/SOURCES_CHECK.md` kaynak denetimi, **12:00 Kod Teslimi**.
- **Sunum (12:00–17:00):** 3 dk slaytlar, 45 sn yedek demo videosu, 2 tam prova + Q&A.

---

## 4. Git & Düzenli Commit Disiplini
- Küçük, atomik Conventional Commits (`feat(ml): ...`, `feat(osp): ...`, `feat(turkey): ...`, `test(scoring): ...`, `chore(freeze): ...`).
- Büyük ham CSV/XLSX ve yasak dosyalar kesinlikle commit'lenmez.
