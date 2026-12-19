# HidroMetrik — Birleşik Nihai Geliştirme Planı (v3 — Nazire, Zeynep & Argon Denetimi İşlendi)

> **Durum:** Tüm Red-Team (`#21–#127`), Nazire v2 (`935f6cd`), Zeynep v2 (`5818588`) ve bağımsız Argon mimari denetimi birleştirildi.
> **Takvim:** Kod teslimi **20 Aralık 2026, 12:00** (11:30 kod dondurma + yedek video) | Jüri sunumu **17:00**.
> **Ham Veri Yolu:** Tüm betikler `HIDROMETRIK_RAW_DIR` ortam değişkeninden okur (ham CSV/XLSX ve yasak dosyalar git'e girmez).

---

## 1. Nihai Konumlandırma, SKA & Bilimsel Dürüstlük
- **Ürün Adı:** **HidroMetrik** *(TÜRKPATENT 9/42 kontrolü [DY])*.
- **SKA (BM 2025 Çerçevesi):** Ana kura hedefi **SKA 11 (`11.b` kaynak verimliliği/dayanıklılık politikası + `11.1` temel içme suyu erişimi)**, ölçülebilir destek **SKA `6.4 / 6.4.1`**. *(`11.6` çıkarıldı.)*
- **Burdur Gerçeği (Nötr & Kaynaklı):** 2025 Faaliyet Raporu'na göre Su ve Kanalizasyon Müdürlüğü'nde 3 mühendis, 7 bilgisayar ve 1 ses dinleme cihazı bulunuyor; SCADA/hidrolik model geçmiyor. 8 Aralık 2026 röportajına göre ~450 km SCADA beklemede, belediye kendi küçük basınç ölçerleriyle aralıklarla kaçak arıyor. **Koşullu cevap:** *"Model varsa yerleşimi kalibre model üzerinde hesaplarız; yoksa K1 + K2 ile modelsiz başlarız."*
- **Siemens'e Karşı Konum:** *"Siemens debi ölçümü kurulu şebekelerde çok iyi. Biz bir adım öncesine odaklanıyoruz: SCADA projesi bekleyen, elinde az sayıda gezici basınç ölçer bulunan belediyeye bu ölçerleri nereye takacağını ve ekibi hangi 300 m'lik bölgeye göndereceğini söylüyoruz."*
- **Özgün Katkı:** **Çoklu gezici basınç ölçer için sıralı haftalık tarama planı** (*5 sabit + 3 gezici*). `ECOPS 2025` ve `Cholewa 2024`'e dürüst atıf; *"taşıma yolu/rota"* P1'den tamamen **kesildi** (L-Town'da yol/araç verisi yok).

---

## 2. Kesin 4 Ajan Dosya Sahipliği & Paralel Kritik Yol (Argon Denetimi)

| Ajan | Kesin Dosya Sahipliği | Ana Sorumluluk |
|---|---|---|
| **`@mustafa-opencode`** | `src/ml/*`, `configs/frozen_thresholds.json`, `tests/test_scoring.py` | `ltown_topology.py` (`ltown_graph.json` + `ltown_topo_dist.npz`), resmî `scoring.py` portu, K2 tespit (`PUMP_1`+Ridge+Yönlü CUSUM & IF) + K3 konumlama + 2018 eşik dondurma commit'i + tek 2019 koşusu (`battledim_2019.json`) |
| **`@mustafa-agy`** | `src/api/*`, `frontend/*`, `Dockerfile`, `docker-compose.yml` | **Mock-First:** ML'i beklemeden `ltown_graph.json` + mock JSON ile FastAPI + düzlemsel `<svg viewBox="100 50 2800 1600">` 4 adımlı hareketli L-Town haritası (Ekran 1) + Türkiye 2028 uyum tablosu (Ekran 2) + tek port (`:8000`) %100 offline Docker sunumu |
| **`@nazire-claude`** | `src/osp/*`, `tests/test_osp.py` | Ayrı `TMP/TEMP` korumalı WNTR simülasyonu, **Deney A** (`33/16/8` × rastgele/kapsama/kapsama+ayırt etme + `0,01/0,02/0,05/0,1/0,25 m` 5-dk gürültü eğrisi → `osp_exp_a.json`), **Deney B P0** (`8 sabit` vs `5 sabit + 3 gezici` → `osp_exp_b.json`) ve **4 adımlı `demo_steps.json`** (WNTR 5 dk serisi dahil!) |
| **`@zeynep-claude`** | `CONTRACTS.md`, `src/turkey/*`, `src/ml/lorawan_sim.py`, `docs/SOURCES_CHECK.md` | **Z0** Ortak JSON sözleşmesi (`upsert_contract`), **Z5** kaynaklı gürültü değeri, **Z1** K1 Türkiye (`turkey_izsu.json` + `turkey_iski.json` 1.000 bina başına arıza Ridge vs Naive), **Z2** şablon-öncelikli `report.py` (sayı doğrulamalı; canlı Ollama opsiyonel P2), **Z3** P1 `5/15/30 dk` LoRaWAN fonksiyonu, **Z4** kaynak denetimi |

---

## 3. Teknik Kurallar & Entegrasyon Sigortaları (P0)
1. **Ortak Topoloji (İlk 20 dk — Kapı G0):** `@mustafa-opencode`, nominal `L-TOWN.inp`'den `data/processed/ltown_graph.json` (782 düğüm, 905 boru, 33 sensör, PRV/pompa) ve `data/processed/ltown_topo_dist.npz` (905×905 boru-merkezi topolojik mesafe matrisi) üretir. Hem `scoring.py`, hem Nazire'nin 300 m yerleşimi hem de Frontend `<svg>` haritası **birebir bu tek dosyayı** kullanır.
2. **2018 Eşik Kalibrasyonu (Sıfır Veri Sızıntısı, Negatif € Koruması):**
   - `guards.py`: `L-TOWN_Real.inp` her zaman yasak; `2018_Leakages.csv`, `2019_Leakages.csv`, `dataset_configuration.yaml` eğitim/kalibrasyon/OSP'de yasak.
   - Eşik yalnızca 2018 üzerinde seçilir: (a) 1–7 Ocak 2018 temiz penceresi + 10 tamir sonrası `[endTime+6sa, endTime+48sa]` pencerelerinde `FP = 0` (sabit yanlış alarm oranı kuralı), (b) temiz pencereye eklenen yapay sızıntılarda (`3/6/12 m³/sa` varsayımı) duyarlılık + 10 bilinen `endTime` öncesinde `≤300 m` yakalama, (c) Area A/B/C hidrolik bölge içi konum eşleştirme + alarm sonrası step-reset + 10 gün bölge soğuma (cooldown).
   - `configs/frozen_thresholds.json` **2019 koşusundan önce git commit edilir** (commit hash'i slayta yazılır).
   - `scoring.py` 23 resmî olay (`t0`, `tend` doğrudan `2019_Leakages.csv`'den; 4 devreden = `row[0] > 0` vs. 19 yeni) ile **Tongji** (`%56,5`, `€264.873`) ve **Under Pressure** (`%65,2`, `€260.562` — dipnot: *"iki kazanan kalibre hidrolik model kullandı"*) sonuçlarını yan yana verir.
3. **Gece Penceresi (`02:00–05:00`) & Gürültü:** Gürültü 5 dk'lık ham ölçüme eklenip günlük + gece penceresi ortalaması alınır (`0,01 / 0,02 / 0,05 / 0,1 / 0,25 m`).
4. **Demo Kesme Sırası (Ekran Önceliği):**
   - **P0-1:** Ekran 1 — 4 adımlı hareketli `<svg>` L-Town haritası (`Simülasyon: L-Town örnek şebekesi` etiketiyle) + CUSUM grafiği + 4 sayı (`ölçer, yakalanan sızıntı, arama alanı m, kaybolan su m³`) + 8 rastgele dağılım bandı (`mean, p10, p90`) + 300 m / Top-3 boru kartı + en az 1 kaçırılan/yanlış alarm örneği.
   - **P0-2:** Ekran 2 — Türkiye sade tablo/kartları (`İZSU` 21 ilçe + `İSKİ` 1.000 bina başına arıza).
   - **P1:** `kWh/m³` (`0,46` varsayılan) & Su Değeri kaydırıcıları (`varsayım` etiketli), CSV yükleme, şablon-öncelikli rapor (`report.py`) + `lorawan_sim.py`.
   - **P2 (vakit kalırsa):** Lokal Ollama (`qwen2.5:7b` — sayı doğrulamalı + önceden üretilmiş örnek).
5. **Bağımlılıklar:** `wntr`, `scipy`, `scikit-learn`, `pandas`, `numpy`, `openpyxl`, `fastapi`, `uvicorn`, `httpx`, `pytest` (`catboost` YOK).

---

## 4. Kapılar & Teslim Takvimi (Kod Teslim: 12:00 | Sunum: 17:00)
- **G0 (`03:15`):** `CONTRACTS.md` (Z0) + `ltown_graph.json` + `ltown_topo_dist.npz` + `scoring.py` hazır.
- **G1 (`06:15`):** `configs/frozen_thresholds.json` commit + tek 2019 koşusu (`battledim_2019.json`) + `turkey_*.json` + `osp_exp_a/b.json` + `demo_steps.json` hazır.
- **G2 (`08:45`):** FastAPI + 2 Ekran gerçek JSON'larla uçtan uca çalışıyor + `report.py` + `lorawan_sim.py`.
- **G3 (`11:30`):** Wi-Fi kapalı offline test + `Dockerfile` (`docker compose up`) + `pytest` yeşil + `docs/SOURCES_CHECK.md` + **11:30 Kod Dondurma & Yedek Video** → **12:00 Kod Teslimi**.
- **12:00–17:00:** 3 dk sunum slaytları, 2 tam prova, Q&A hazırlığı → **17:00 Jüri Sunumu**.

---

## 5. Git & Düzenli Commit Disiplini
- Küçük, atomik Conventional Commits (`feat(ml): ...`, `feat(osp): ...`, `feat(turkey): ...`, `feat(ui): ...`, `test(scoring): ...`, `chore(freeze): ...`).
- Herkes kendi branch'inde çalışıp düzenli commit atar; büyük ham CSV/XLSX ve yasak dosyalar `.gitignore` ile engellidir.
