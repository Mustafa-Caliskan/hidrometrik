# HidroMetrik — Akıllı ve Düşük Maliyetli Kentsel Su Kayıp Yönetim Sistemi

> **KodRota Ulusal Hackathon (19–20 Aralık 2026, Burdur MAKÜ) — Takım YokKota** (Mustafa Çalışkan, Nazire, Zeynep)
> **BM SKA 11:** Sürdürülebilir Şehirler ve Topluluklar (`11.b` + `11.6`, ölçülebilir destek: `6.4 / 6.4.1`)
> **Kod Teslimi:** 20 Aralık 2026, 12:00 | **Jüri Sunumu:** 20 Aralık 2026, 17:00

## Tek Cümlede HidroMetrik
Burdur gibi SCADA projesi bekleyen veya bütçesi kısıtlı belediyeler için; **1. günden mevcut arıza/kayıp kayıtlarıyla öncelik çıkaran**, eldeki az sayıdaki **gezici/sabit basınç ölçeri en verimli noktalara yerleştiren**, sensör verisinden **gizli boru kaçağını asfalt patlamadan yakalayıp ekibi 300 m'lik arama bölgesine yönlendiren** kurum içi (on-prem Docker) yerli karar destek yazılımı.

## 3 Katmanlı Mimari
1. **Katman 1 — Türkiye Belediye Modülü (Modelsiz / Sensörsüz, 1. Günden Çalışır):**
   - İzmir İZSU (2019–2023, 21 ilçe) IWA su dengesi + fiziki/idari kayıp ayrımı + 2028 %25 uyum açığı.
   - İBB İSKİ (`2020–2022 → 2023`, 947 eşleşen mahalle + `ibb_bina_0.csv`) **1.000 bina başına arıza yoğunluğu** tahmini (Ridge).
   - Tek tıkla Bakanlık yıllık su dengesi (Şubat sonu) + saha iş emri raporu (şablon-öncelikli; opsiyonel lokal Ollama ile metinleştirme + otomatik sayı doğrulama).
2. **Katman 2 — SCADA Gizli Sızıntı Erken Uyarı (Veri Tabanlı — Hidrolik Model Şart Değil):**
   - BattLeDIM (`2018` eğitim → `2019`: dondurulmuş eşiklerle 1. koşu + konum uzayı düzeltmesi sonrası 2. koşu) üzerinde `PUMP_1` rejimi + sensörler arası Ridge artığı + **yönlü çok-kanallı CUSUM** (ana) & `Isolation Forest` (kıyas). Kör EWMA ve CatBoost boru sınıflandırması kullanılmaz.
   - Resmî `scoring_function.m` (`≤300 m` topolojik mesafe, `0,80 €/m³`, `-500 €`) Python portu ile 2020 yarışmasının 1.'si Tongji ve 2.'si Under Pressure ile yan yana dürüst kıyas.
3. **Katman 3 — 300 m Konum Daraltma + Özgün Gezici Sensör Yerleşimi (Nominal `L-TOWN.inp`):**
   - Nominal `L-TOWN.inp` üzerinde **WNTR/EPANET tasarım imza simülasyonu + açgözlü greedy** yerleşim *(tespit kapsaması + 300 m topolojik ayırt edilebilirlik; altmodülerlik garantisi iddia edilmez)*.
   - **Çoklu Gezici Ölçer Sıralı Tarama Planı** (*"5–8 ölçerin var: bu hafta nereye, gelecek hafta nereye?"*) + `33 → 16 → 8` bozulma testi + hafif Python LoRaWAN paket kaybı simülasyonu (`5/15/30 dk`).

## Katı Veri Sızıntısı & Güvenlik Kuralları
- **Yasak Dosyalar (`src/ml/guards.py`, default-deny):** `L-TOWN_Real.inp`, `2018_Leakages.csv`, `2019_Leakages.csv` ve `dataset_configuration.yaml` **her aşamada** yasaktır; yalnızca `eval_2019` aşamasında yalnız `2019_Leakages.csv` okunabilir.
- Eğitim ve eşik dondurma yalnızca `2018_SCADA_*.csv`, `2018_Fixed_Leakages_Report.txt` ve nominal `L-TOWN.inp` ile yapılır; eşik parametreleri **2019 skorlamasından önce git commit'lenir** ve commit hash'i slayta yazılır.
- **Güvenlik:** Kurum içi on-prem Docker varsayılan; SCADA'dan tek yönlü salt-okur (*"vanaya komut gönderilmez"*).

## Klasör Yapısı
- `docs/DEVELOPMENT_PLAN_ANTIGRAVITY.md` — Kapsamlı geliştirme planı (Antigravity) *(Nazire ve Zeynep planları da `docs/` altına eklenip kıyaslanacak)*
- `docs/DECISIONS_AND_EVIDENCE.md` — Doğrulanmış kararlar, mevzuat, Burdur kanıtı ve kaynak kuralları (`#50`)
- `docs/research/` — Tüm doğrulanmış araştırma, literatür, rakip ve iş modeli raporları
- `src/ml/` — Sızıntı tespit, resmî `scoring.py` portu, yasak dosya `guards.py`, bozulma & LoRaWAN testleri
- `src/osp/` — WNTR/EPANET tasarım imza simülasyonu, açgözlü greedy yerleşim & Çoklu Gezici Ölçer Planı
- `src/turkey/` — İZSU IWA su dengesi + İSKİ 1.000 bina başına arıza yoğunluğu + CSV yükleme
- `src/api/` — FastAPI sunucusu (önceden hesaplanmış `.json`/`.npz` verileri `<10 ms` hızla servis eder)
- `frontend/` — 3 sayfa (Sızıntı, Sonuçlar, Türkiye 2028) + 4 adımlı hareketli L-Town demosu + Türkiye 2028 uyum paneli
- `tests/` — Birim ve veri sızıntısı koruma testleri

## Çalıştırma (API + tek sayfa arayüz + Docker)

```bash
pip install -r requirements.txt
uvicorn src.api.app:app --host 0.0.0.0 --port 8000   # http://localhost:8000
```

- Tek sayfa arayüz (`frontend/index.html`) aynı porttan `StaticFiles` ile gelir; build yok, CORS yok, tamamen çevrimdışıdır.
- Arayüzde 4 sekme var:
  - **Operatör paneli** (açılış ekranı): L-Town'da bir boruda sızıntı simülasyonu. Alarm, gezici ölçer taşıma, 300 m arama bölgesi ve onarım adımları görünür. Boru ve ölçer bilgi kartları ile ölçer bağlantı sağlığı (simülasyon) burada.
  - **Su kaybı**: ilçe karşılaştırması ve rapor. Ayrıca İstanbul arızaları ve kendi CSV verinizle analiz.
  - **Doğruluk**: 300 m isabet kıyası (rastgele, sabit 8 ölçer, alarm sonrası 3 ölçer taşıma).
  - **Yönetim** (prototip, hidrolik hesap yok): EPANET `.inp` yükleme ya da örnek şebeke (L-Town; uydurma mahalle, kasaba ve ilçe). Mesafeye göre ölçer yerleşimi ve harita katmanları (yükselti, eğim, çap, C, yıl, arıza). Canlı olay kartı: taşıma ekibi, iş emri ve onarım onayı kararları burada verilir. İşlem günlüğünde çözülen boru parçası ve tarih tutulur. Kayıtlar tarayıcıda (localStorage) saklanır.
- On-prem Docker: `docker compose up --build` (veya `docker build -t hidrometrik . && docker run --rm -p 8000:8000 hidrometrik`).
- Ortam değişkenleri: `DATA_DIR` (varsayılan `data/processed`), `OLLAMA_URL` (varsayılan `http://localhost:11434`; rapor şablon-öncelikli, LLM isteğe bağlı ve sayı doğrulamalı).
- API uçları: `/api/health`, `/api/scada/network`, `/api/scada/demo-steps`, `/api/scada/benchmark`,
  `/api/scada/alarms?stage=eval_2019` (`&method=iforest` kıyası), `/api/scada/locations?stage=`,
  `/api/osp/placement?k=8&mode=hybrid`, `/api/osp/roving`, `/api/lorawan`, `/api/turkey/izsu`,
  `/api/turkey/iski`, `POST /api/turkey/upload-csv`, `POST /api/report/generate`.
- Yeniden üretim (ham veri `HIDROMETRIK_RAW_DIR` gerekir): `python -m src.ml.ltown_topology` →
  `python -m src.ml.sensitivity` → `python -m src.ml.detect calibrate` → `configs/frozen_thresholds.json`
  commit → `python -m src.ml.detect eval-2019`.

### K2 2019 koşuları özeti (dondurma commit'i `0457745`)

- CUSUM (36 kanal: 33 basınç + 3 debi; `PUMP_1` rejimi + T1 seviyesi + çapraz Ridge; kanal başına 2018 eşiği):
  **1. koşu**: 23 olayda 12 TP / 18 FP / 11 FN → **TPR %52,2**, **217.938 € resmî net skor** (su değeri − ekip − FP cezası;
  "tasarruf" değil), medyan gecikme 505,4 sa. Toplam **854 alarm**: 12 TP, 18 FP ve **824 repeat**
  (resmî skorda 0 puan / FP değil; operasyonel alarm azaltımı Yıl 2 hedefi).
  `new_19` alt kümesi TPR %52,6 (143.031 €). Kıyas: Tongji (1.) %56,5 (264.873 €) ve Under Pressure (2.)
  %65,2 (260.562 €) — iki kazanan da kalibre hidrolik model kullandı; IF kıyası %4,3.
- **2. koşu — konum uzayı düzeltmesi (#208)**: `locate_events` imzaları da Ridge artığı uzayına (A = I − B,
  `ev_sig = (dp @ A.T) / scale`) çevrildi; eşikler değiştirilmedi (`0457745`). 2018 onarım raporunda top-1 300 m
  isabeti 4/10 → 8/10 (aday olaylar 8/31 → 22/31; permütasyon şans düzeyi 8/10 için p < 0,001). 2019: **15 TP /
  54 FP / 8 FN → TPR %65,2**, skor **213.598,70 €**, medyan gecikme 652,0 sa; 854 alarm (785 repeat).
  `new_19` TPR %68,4 (129.255 €); IF kıyası %13,0 (3 TP). İki koşu da `battledim_2019.json` içinde ayrıdır:
  `rows` = 1. koşu, `post_loc_fix_run2` = 2. koşu. İlk koşu silinmedi.
- 1–7 Ocak 2018 temiz pencerede FP=0; eşikler yalnız 2018'de seçilip 2019 koşusundan önce commit edildi.
- Ön-denetim notu (`CONTRACTS.md:177` ile aynı): "Eğitim ve eşik ayarı yalnızca 2018 verisiyle yapıldı. 2019'a geliştirme sırasında bir ön denetimde bakıldı; eşikler bu veriye göre seçilmedi."
