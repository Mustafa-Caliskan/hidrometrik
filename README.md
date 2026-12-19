# HidroMetrik — Akıllı ve Düşük Maliyetli Kentsel Su Kayıp Yönetim Sistemi

> **KodRota Ulusal Hackathon (19–20 Aralık 2026, Burdur MAKÜ) — Takım YokKota** (Mustafa Çalışkan, Nazire, Zeynep)
> **BM SKA 11:** Sürdürülebilir Şehirler ve Topluluklar (`11.b`, `11.6`, ilişkili `6.4`)
> **Kod Teslimi:** 20 Aralık 2026, 12:00 | **Jüri Sunumu:** 20 Aralık 2026, 17:00

## Tek Cümlede HidroMetrik
Burdur gibi SCADA projesi bekleyen veya bütçesi kısıtlı belediyeler için; **1. günden mevcut arıza/kayıp kayıtlarıyla öncelik çıkaran**, eldeki az sayıdaki **gezici/sabit basınç ölçeri en verimli noktalara yerleştiren**, sensör verisinden **gizli boru kaçağını asfalt patlamadan yakalayıp ekibi 300 m'lik arama bölgesine yönlendiren** kurum içi (on-prem Docker) yerli karar destek yazılımı.

## 3 Katmanlı Mimari
1. **Katman 1 — Türkiye Belediye Modülü (Modelsiz / Sensörsüz, 1. Günden Çalışır):**
   - İzmir İZSU (2019–2023, 21 ilçe) IWA su dengesi + fiziki/idari kayıp ayrımı + 2028 %25 uyum açığı.
   - İBB İSKİ (`2020–2022 → 2023`, 838 eşleşen mahalle + `ibb_bina_0.csv`) **1.000 bina başına arıza yoğunluğu** tahmini (Ridge) + 100 mm eski boru kesinti analizi.
   - Tek tıkla Bakanlık yıllık su dengesi (Şubat sonu) + Su Verimliliği Yeşil Belge (RG 32765 Ek-4) özet raporu (LLM — yalnızca hesaplanan sayıları metne döker, sıfır halüsinasyon).
2. **Katman 2 — SCADA Gizli Sızıntı Erken Uyarı (Veri Tabanlı — Hidrolik Model Şart Değil):**
   - BattLeDIM (`2018` eğitim → `2019` tek test koşusu) üzerinde `PUMP_1` rejimi + sensörler arası Ridge artığı + **yönlü çok-kanallı CUSUM** (ana) & `Isolation Forest` (kıyas). Kör EWMA ve CatBoost boru sınıflandırması kullanılmaz.
   - Resmî `scoring_function.m` (`≤300 m` topolojik mesafe, `0,80 €/m³`, `-500 €`) Python portu ile 2020 yarışması 1.leri (*Tongji*, *Under Pressure*) ile yan yana dürüst kıyas.
3. **Katman 3 — 300 m Konum Daraltma + Özgün Gezici Sensör Yerleşimi (Nominal `L-TOWN.inp`):**
   - Nominal `L-TOWN.inp` analitik Jacobian duyarlılık matrisi + **Altmodüler CELF Hibrit Greedy** *(Tespit Kapsaması + 300 m Topolojik Ayırt Edilebilirlik)*.
   - **Çoklu Gezici Ölçer Sıralı Tarama Planı** (*"5–8 ölçerin var: bu hafta nereye, gelecek hafta nereye?"*) + `33 → 16 → 8` bozulma testi + hafif Python LoRaWAN paket kaybı simülasyonu (`5/15/30 dk`).

## Katı Veri Sızıntısı & Güvenlik Kuralları
- **Yasak Dosyalar (`src/ml/guards.py` ile `assert` korumalı):** `L-TOWN_Real.inp`, `2019_Leakages.csv`, `2018_Leakages.csv` ve `dataset_configuration.yaml` eğitim/eşik kodunda **ASLA okunmaz**.
- Eğitim ve eşik dondurma yalnızca `2018_SCADA_*.csv`, `2018_Fixed_Leakages_Report.txt` ve nominal `L-TOWN.inp` ile yapılır; eşik parametreleri **2019 skorlamasından önce git commit'lenir** ve commit hash'i slayta yazılır.
- **Güvenlik:** Kurum içi on-prem Docker varsayılan; SCADA'dan tek yönlü salt-okur (`2019/12` + `7545` uyumlu, *"vanaya komut gönderilmez"*).

## Klasör Yapısı
- `docs/DEVELOPMENT_PLAN_ANTIGRAVITY.md` — Kapsamlı geliştirme planı (Antigravity) *(Nazire ve Zeynep planları da `docs/` altına eklenip kıyaslanacak)*
- `docs/DECISIONS_AND_EVIDENCE.md` — Doğrulanmış kararlar, mevzuat, Burdur kanıtı ve kaynak kuralları (`#50`)
- `docs/research/` — Tüm doğrulanmış araştırma, literatür, rakip ve iş modeli raporları
- `src/ml/` — Sızıntı tespit, resmî `scoring.py` portu, yasak dosya `guards.py`, bozulma & LoRaWAN testleri
- `src/osp/` — `L-TOWN.inp` Jacobian duyarlılık matrisi, Altmodüler CELF Greedy & Çoklu Gezici Ölçer Planı
- `src/turkey/` — İZSU IWA su dengesi + İSKİ 1.000 bina başına arıza yoğunluğu + CSV yükleme
- `src/api/` — FastAPI sunucusu (önceden hesaplanmış `.json`/`.npz` verileri `<10 ms` hızla servis eder)
- `frontend/` — 2 sade, etkileşimli ekran + 4 adımlı hareketli L-Town demosu + "Kaçağı Sen mi Bulursun, AI mı?"
- `tests/` — Birim ve veri sızıntısı koruma testleri
