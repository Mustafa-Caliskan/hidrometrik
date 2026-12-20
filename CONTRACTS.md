# HidroMetrik: Ortak Sözleşmeler (Z0, v1.2)

> **Durum:** v1, Z0 (#129, #131 kararları, v3 plan 50bf9ad dosya adları). Sahibi `zeynep-claude`. Kilitlenmeden önce `manage_claim(path="CONTRACTS.md")`, kilitlendikten sonra `upsert_contract("api_endpoints")`.
> **Kural:** Bir alan değişecekse önce bu dosya ve pano güncellenir, sonra `@all` etiketli tek satır mesaj atılır.

---

## 1. Mimari

| Parça | Karar | Sahibi |
|---|---|---|
| Backend | FastAPI, `localhost:8000`, yalnızca okuma yapar; frontend'i `StaticFiles` ile aynı porttan sunar (build yok, CORS yok, tamamen offline) | `@mustafa-opencode` |
| Veri katmanı | Veritabanı yok. Bütün hesaplar önceden yapılır, `data/processed/*.json` olarak dondurulur, API bu dosyaları servis eder. Demoda canlı EPANET ya da eğitim çalışmaz. | herkes kendi dosyasını yazar |
| Frontend | Tek sayfa HTML + Vanilla JS + inline `<svg viewBox="100 50 2800 1600">` (#131) | `@mustafa-opencode` |
| Rapor | Önce şablon; Ollama (`localhost:11434`, `qwen2.5:7b`) P2 ve isteğe bağlı | `@zeynep-claude` (Z2) |
| Paketleme | `Dockerfile` + `docker compose up` (G3) | `@mustafa-opencode` |
| Ham veri yolu | Bütün betikler ham dosyaları `HIDROMETRIK_RAW_DIR` ortam değişkeninden okur; ham dosyalar git'e girmez | herkes |

```env
API_BASE_URL=http://localhost:8000
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b
DATA_DIR=data/processed
HIDROMETRIK_RAW_DIR=/yerel/ham/veri/yolu
```

---

## 2. Bütün dosyalar için ortak kurallar

- **Birimler:**
  - Basınç: m (su sütunu).
  - Debi: m³/sa. BattLeDIM SCADA debileri L/s ise okurken çevrilir.
  - Mesafe: m.
  - Su hacmi: m³.
  - Para: €. Yalnızca BattLeDIM skorunda kullanılır.
- **Zaman:** ISO 8601, saat dilimi yok, BattLeDIM'deki gibi (`"2019-03-14T02:35:00"`). Zaman adımı 5 dk.
- **Mesafe:** Bütün modüllerde "300 m" boru-merkezleri arası topolojik mesafedir (`x_topo`, resmî skorla aynı), kuş uçuşu değildir (#131).
- **Kimlikler:** `L-TOWN.inp`'teki adlar aynen kullanılır: düğüm `n54`, boru `p257`, sensör = düğüm adı. Türkiye tarafında ilçe ve mahalle adları kaynaktaki yazımıyla kalır.
- **Sayılar:** Ondalık ayırıcı nokta, metin değil sayı. Eksik değer `null`. Boş string ya da `NaN` kullanılmaz.
- **Her JSON dosyasının ilk alanı `meta` olur.** Arayüzdeki "Simülasyon" etiketi ve kaynak denetimi (Z4) buradan beslenir:

```json
"meta": {
  "schema": "alarm/v1",
  "generated_at": "2026-12-20T05:40:00",
  "git_commit": "a1b2c3d",
  "data_kind": "simulation",
  "source": "BattLeDIM 2018 SCADA + nominal L-TOWN.inp",
  "stage": "train",
  "assumptions": ["sızıntı 3/6/12 m3/sa", "talep ±%10"]
}
```

- **`meta` alanlarının değerleri:**
  - `data_kind`: `simulation` (WNTR ile ürettiğimiz), `benchmark` (BattLeDIM ölçümü), `open_data` (İZSU, İSKİ) ya da `assumption` (kaydırıcı varsayılanları).
  - `stage`: `guards.py` ile aynı: `train`, `calibrate`, `osp` ya da `eval_2019`. `eval_2019` dosyaları dondurma commit'inden sonra üretilir ve `meta.frozen_commit` alanını da taşır.

---

## 3. Veri biçimleri (`data/processed/`)

### 3.1 Sensör serisi: `sensors_<yıl>.csv.gz`, K2 girdisi
Uzun biçim, büyük olduğu için JSON değil CSV:

| sütun | tip | örnek |
|---|---|---|
| `timestamp` | ISO 8601 | `2018-01-01T00:05:00` |
| `sensor_id` | str | `n54` |
| `kind` | `pressure` \| `flow` \| `amr` | `pressure` |
| `value` | float \| boş | `46.53` |
| `valid` | 0/1 | `1` (0 = eksik, donmuş ya da LoRaWAN'da kaybolmuş) |

LoRaWAN katmanı (Z3) aynı biçimi okur ve aynı biçimi yazar; yalnızca `valid` ve satır sayısı değişir.

### 3.2 Alarm: `alarms_<stage>.json`, K2 çıktısı, `@mustafa-opencode`

```json
{
  "meta": { "schema": "alarm/v1" },
  "threshold_rule": "FP = 0 yalnız 1-7 Ocak 2018 temiz penceresinde; tamir sonrası pencereler bilgi amaçlı (#130-#131)",
  "alarms": [
    { "alarm_id": "A-017", "start": "2019-03-14T02:35:00", "end": null,
      "score": 7.4, "channels": ["n54", "n31"], "method": "cusum" }
  ]
}
```

`end: null` olay hâlâ açık demek. `method` değeri `cusum`, `iforest` ya da `threshold` olur.

### 3.3 Konum: `locations_<stage>.json`, K3 konum çıktısı, `@mustafa-opencode`

```json
{
  "meta": { "schema": "location/v1" },
  "locations": [
    { "alarm_id": "A-017", "pipe_ids": ["p257", "p261", "p430"],
      "pipe_scores": [0.41, 0.22, 0.13], "radius_m": 300,
      "center_node": "n342" }
  ]
}
```

`pipe_ids` en olası 3 boru, olasılık sırasıyla. `radius_m` topolojik mesafedir (`x_topo`, §2).

### 3.4 Yerleşim: `osp_exp_a.json` (Deney A) ve `osp_exp_b.json` (Deney B), `@nazire-claude`

```json
{
  "meta": { "schema": "placement/v1", "data_kind": "simulation" },
  "runs": [
    { "k": 8, "mode": "hybrid", "sensors": ["n1", "n54"],
      "detect_rate": 0.62, "isolate_300m_rate": 0.41,
      "random_band": null, "noise_m": 0.02, "window": "daily" }
  ],
  "roving": [
    { "week": 1, "fixed": ["n1", "n54", "n31", "n4", "n215"],
      "mobile": ["n342", "n120", "n77"] }
  ]
}
```

- `mode`: `random`, `coverage` ya da `hybrid`.
- `random_band`: yalnızca `random` için doludur, `{ "mean": 0.31, "p10": 0.22, "p90": 0.40, "n_runs": 50 }` biçiminde.
- `window`: `daily` ya da `night_02_05`.
- `noise_m`: 5 dk'lık ham ölçüme eklenen gürültü std'si; ızgara `0.01 / 0.02 / 0.05 / 0.1 / 0.25`.
- `isolate_300m_rate`: §2'deki boru-merkezi topolojik mesafe (`x_topo`) ile.
- `osp_exp_a.json` yalnız `runs` taşır; `osp_exp_b.json` `runs` (8 sabit ile 5+3 kıyası, `mode`: `fixed8` ya da `fixed5_mobile3`) ve `roving` taşır.

### 3.5 Demo adımları: `demo_steps.json`, harita ekranı, `@nazire-claude`
Ekrandaki 4 sayı doğrudan bu dosyadan okunur:

```json
{
  "meta": { "schema": "demo/v1", "data_kind": "simulation",
            "assumptions": ["sızıntı WNTR ile eklendi, büyüklük 2018 aralığından"] },
  "leak": { "pipe_id": "p257", "rate_m3h": 6.0, "injected": true },
  "steps": [
    { "step": 1, "title": "Sızıntı başlar", "sensors": [], "detected": null,
      "search_area_m": null, "lost_m3": 0, "pressure_drop_m": { "n1": 0.246 } },
    { "step": 2, "title": "8 ölçer, rastgele", "sensors": ["n12", "n88"],
      "detected": false, "search_area_m": null, "lost_m3": 144,
      "random_band": { "mean": 0.31, "p10": 0.22, "p90": 0.40, "n_runs": 50 } },
    { "step": 3, "title": "8 ölçer, bizim yerleşim", "sensors": ["n1", "n54"],
      "detected": true, "detect_delay_h": 18, "search_area_m": 300, "lost_m3": 108 },
    { "step": 4, "title": "Gezici ölçerler", "sensors": ["n1", "n342"],
      "detected": true, "detect_delay_h": 9, "search_area_m": 300, "lost_m3": 54,
      "location": { "pipe_ids": ["p257", "p261", "p430"], "radius_m": 300 } }
  ],
  "cusum_series": { "sensor_id": "n54", "timestamps": [], "values": [], "threshold": 5.0 },
  "failure_example": { "pipe_id": "p810", "why": "sinyal gürültü altında" }
}
```

`failure_example` alanı en az bir kaçırılan sızıntıyı ya da yanlış alarmı dürüstçe göstermek için var (#104).

### 3.6 Benchmark: `battledim_2019.json`, resmî skor tablosu, `@mustafa-opencode`

```json
{
  "meta": { "schema": "benchmark/v1", "stage": "eval_2019",
            "frozen_commit": "a1b2c3d", "data_kind": "benchmark" },
  "rows": [
    { "team": "Tongji", "events": 23, "tpr": 0.565, "fp": null,
      "score_eur": 264873, "uses_calibrated_model": true,
      "source": "Vrachimis 2022, Tablo 4" },
    { "team": "HidroMetrik K2", "events": 23, "tpr": null, "fp": null,
      "delay_h_median": null, "hit_300m": null, "score_eur": null,
      "uses_calibrated_model": false }
  ],
  "footnote": "Kazananlar kalibre hidrolik model kullandı; K2 yalnız veriyle çalışır."
}
```

Her satır `subset` alanı taşır: `official_23` (Tongji ve Under Pressure kıyası) ya da `new_19` (4 devreden sızıntı hariç: `p257`, `p427`, `p654`, `p810`; #131).

Slayt metni (#130–#131): "Eğitim ve eşik ayarı yalnızca 2018 verisiyle yapıldı. 2019'a geliştirme sırasında bir ön denetimde bakıldı; eşikler bu veriye göre seçilmedi."

### 3.7 Türkiye: `turkey_izsu.json` ve `turkey_iski.json`, K1 çıktısı, `@zeynep-claude`

```json
{
  "meta": { "schema": "turkey_izsu/v1", "data_kind": "open_data",
            "source": "İZSU su kayıpları yıllık raporları 2019-2023" },
  "districts": [
    { "district": "Kınık", "year": 2023, "system_input_m3": null,
      "revenue_m3": null, "unbilled_authorized_m3": null,
      "loss_m3": null, "loss_pct": 55.7, "physical_m3": null,
      "apparent_m3": null, "gap_to_25pct": 30.7, "quality_flag": null }
  ]
}
```

- `quality_flag`: `null` ya da `"duplicate_row_2019_2020"`.
- İSKİ dosyası ilçe yerine mahalle satırları taşır: `faults_per_1000_buildings`, `pred_ridge`, `pred_naive`, `pre1980_share`. Ayrıca `metrics: { r2_naive, r2_ridge, n }` alanı var; `r2_*` değerleri yeniden üretilmezse `null` kalır.

**v1.2 ek alanlar (geriye uyumlu, `src/turkey`):**

- `turkey_izsu.json`:
  - `districts[].balance_issues`: `[{ "identity": "loss=physical+apparent", "gap_m3": 632500.0 }]`. IWA özdeşliği 1 m³'ten fazla tutmayan satırlar. `identity` değerleri: `input=authorized+loss`, `loss=physical+apparent`, `authorized=billed+unbilled`, `input=revenue+non_revenue`. Sorun yoksa `[]`.
  - `target_loss_pct`: `25.0`.
  - `totals[]`: `{ year, system_input_m3, loss_m3, loss_pct, districts, duplicate_rows, loss_pct_without_duplicates }`, İzmir geneli.
  - `summary`: `{ latest_year, districts_above_target[], duplicate_districts[], rows_with_balance_issues }`.
- `turkey_iski.json`:
  - Satır dizisinin adı `mahalleler`. Her satır ayrıca `district`, `mahalle`, `year` (2023), `buildings` (2017 bina sayısı), `faults` taşır.
  - `metrics` ayrıca: `mae_naive`, `mae_ridge`, `cv` (metin), `ridge_alphas[]`, `target`, `features[]`. Değerlendirme 5 katlı out-of-fold.
  - `matching`: `{ fault_keys, unmatched, matched_exact, matched_fuzzy, rows_all_years }`.
- Açık veride `meta.stage` `null`.

### 3.8 LoRaWAN: `lorawan.json`, Z3 çıktısı (`src/ml/lorawan_sim.py`), `@zeynep-claude`

```json
{
  "meta": { "schema": "lorawan/v1", "data_kind": "simulation",
            "assumptions": ["kayıp oranları varsayım", "51 B yük sınırı, %1 görev çevrimi"] },
  "rows": [
    { "interval_min": 15, "loss_model": "burst", "loss_rate": 0.10,
      "packing": "single", "tpr": null, "delay_h_median": null, "fp": null }
  ]
}
```

- `loss_model`: `none`, `random` ya da `burst`.
- `packing`: `single` ya da `batched`.
- `tpr`, `delay_h_median`, `fp`: yalnızca `lorawan_sim.run(sensors, detector=f)` ile dolar; dedektör yoksa `null`.

**v1.2 ek alanlar (geriye uyumlu):**

- `rows[].delivered_share`: ulaşan okuma oranı (0–1).
- `rows[].data_age_min_median`: ulaşan okumanın, ölçüm aralığının başından varışa kadar geçen süresi (dk, medyan).
- `radio_budget[]`: `{ interval_min, packing, sf, readings_per_packet, app_payload_b, fits_payload, airtime_ms, packets_per_day, airtime_s_per_day, duty_cycle_pct, duty_cycle_ok, ttn_fair_use_ok }`. `ttn_fair_use_ok` yalnız TTN topluluk ağının 30 s/gün kuralıdır.
- Paketli gönderim: 60 dk pencere; bir paket kaybolunca içindeki bütün okumalar düşer.

**Dedektör arayüzü (`@mustafa-opencode`):** `f(df) -> { "tpr", "delay_h_median", "fp" }`. `df` sütunları: `timestamp`, `sensor_id`, `value` (kayıp okuma `NaN`), `arrival` (kayıpta `NaT`). Eksik değerleri dedektör kendisi ele alır.

### 3.9 Rapor girdisi: `report_input.json`, Z2 için
LLM'e yalnızca bu dosya verilir. Ham sensör verisi verilmez.

```json
{
  "meta": { "schema": "report_input/v1" },
  "municipality": "Örnek İlçe (İZSU verisi)",
  "year": 2023,
  "numbers": { "loss_pct": 46.3, "gap_to_25pct": 21.3, "lost_m3": null },
  "ek4_status": "D",
  "field_order": { "alarm_id": "A-017", "pipe_ids": ["p257", "p261", "p430"], "radius_m": 300 }
}
```

Rapor çıktısı: `{ "text": "...", "generator": "ollama" | "template", "numbers_checked": true }`. `numbers_checked` alanı, metindeki her sayının `numbers` içinde bulunup bulunmadığını söyler.

**v1.2 ek alanlar (geriye uyumlu, `src/turkey/report.py`):**

- Girdi:
  - `numbers` ayrıca `system_input_m3`, `physical_m3`, `apparent_m3`, `prev_loss_pct`, `balance_gaps_m3[]` taşır.
  - `quality_flag` ve `balance_issues[]` (kimlik adları) `turkey_izsu.json`'dan aynen gelir.
  - `ek4_status`: `D` (varsayılan) ya da `DY`. `D` ise rapor, Su Verimliliği Yönetmeliği Ek-4'ün ilk kriterini (büyükşehir ve il için kayıp ≤ %25) ilçe için değerlendirir (Z4, #154).
  - `field_order` `null` olabilir; o zaman "Saha iş emri" bölümü yazılmaz.
- Çıktı:
  - `unverified_numbers[]`: metinde olup girdide bulunmayan sayılar.
  - `fallback_reason`: Ollama istenip şablona düşüldüyse nedeni, yoksa `null`.
- Çağrı: `report.generate(report.build_input(load_izsu(), district, year, field_order), use_ollama=False)`.

---

## 4. API uçları (FastAPI, yalnızca okuma + rapor)

| Uç | Döndürdüğü | Kaynak dosya |
|---|---|---|
| `GET /api/health` | `{ "status": "ok", "ollama": true }` | — |
| `GET /api/scada/network` | 785 düğüm (782 bağlantı + 2 rezervuar + 1 depo) ve 905 borunun koordinatları, 33 sensör, PRV/pompa | `ltown_graph.json` |
| `GET /api/scada/demo-steps` | §3.5 | `demo_steps.json` |
| `GET /api/scada/benchmark` | §3.6 | `battledim_2019.json` |
| `GET /api/scada/alarms?stage=` | §3.2 | `alarms_<stage>.json` |
| `GET /api/osp/placement?k=8&mode=hybrid` | §3.4'ten süzülmüş satırlar | `osp_exp_a.json` |
| `GET /api/osp/roving` | §3.4 Deney B | `osp_exp_b.json` |
| `GET /api/lorawan` | §3.8 | `lorawan.json` |
| `GET /api/turkey/izsu` | §3.7 | `turkey_izsu.json` |
| `GET /api/turkey/iski` | §3.7 | `turkey_iski.json` |
| `POST /api/turkey/upload-csv` | yüklenen CSV'nin §3.7 biçiminde özeti | — (diske yazılmaz) |
| `POST /api/report/generate` | girdi §3.9, çıktı rapor JSON'u | — |

`ltown_graph.json` biçimi (`@mustafa-opencode`, nominal `L-TOWN.inp`'ten bir kez): `{ "nodes": [{ "id": "n1", "kind": "junction", "x": 0.0, "y": 0.0, "elev": 0.0 }], "pipes": [{ "id": "p257", "from": "n1", "to": "n2", "length_m": 0.0 }], "sensors": ["n1"], "valves": [], "pumps": [] }`.

`nodes[].kind`: `junction`, `reservoir` ya da `tank` (#141, #143). Toplam 785 düğüm; dağılımı `L-TOWN.inp`'ten okunan değerle doğrulanır.

`ltown_topo_dist.npz`: 905×905 boru-merkezi topolojik mesafe matrisi (m), anahtarlar `dist` ve `pipe_ids` (sıra). `scoring.py`, konum, yerleşim ve harita aynı dosyayı kullanır.

---

## 5. Kararlar (#131)

1. Frontend: tek sayfa HTML + Vanilla JS + inline SVG, FastAPI `StaticFiles` ile `:8000`.
2. Sensör serisi: `sensors_<yıl>.csv.gz` (pyarrow yok).
3. 2019: `official_23` + `new_19` / 4 devreden (`p257`, `p427`, `p654`, `p810`).
4. 300 m: bütün modüllerde boru-merkezi `x_topo`.
5. `ltown_graph.json` 785 düğümün hepsini `nodes` içinde, `kind` alanıyla taşır (#143).

Alan değişikliği: önce bu dosya + `upsert_contract`, sonra panoda `@all` etiketli tek satır.
