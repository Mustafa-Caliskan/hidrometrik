"""Tests for the FastAPI backend (``src/api/app.py``) and static frontend."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.app import app

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_DATA = REPO_ROOT / "data" / "processed"
client = TestClient(app)


# ---------------------------------------------------------------------------
# Real data/processed endpoints (guarded conditionally for not-yet-merged files)
# ---------------------------------------------------------------------------

def test_health_returns_status_and_ollama_flag(monkeypatch):
    monkeypatch.setenv("OLLAMA_URL", "http://127.0.0.1:9")  # closed port → fast False
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["ollama"] is False


def test_static_frontend_is_served_offline():
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    html = r.text
    assert "HidroMetrik" in html and "HydraMetric" not in html
    # #275: no Harita tab; the app opens on the live simulation
    assert 'id="tab-map"' not in html and '<body data-screen="live">' in html
    assert '<button class="tab active" id="tab-live"' in html
    # pipe/meter info card moved onto the live map
    assert 'id="live-card"' in html and "livePipeCard" in html and "liveMeterCard" in html
    # meter health / LoRa link view (simulation, grounded on lorawan.json)
    # Yonetim (admin) prototype: own network file, placement without hydraulics, said on screen
    assert 'id="tab-admin"' in html and 'id="screen-admin"' in html and "parseInp" in html and "hidrolik hesap yok" in html
    assert 'id="adm-sample"' in html and 'id="adm-layer"' in html and "admLogRepair" in html and 'id="adm-log"' in html
    assert 'id="live-ops"' in html and "Taşıma ekibini gönder" in html and "Onarımı onayla ve ölçerleri geri çağır" in html and 'id="adm-ops"' in html and "Çözüldüğü tarih" in html and "Onay bekliyor" in html and "liveTrack" in html and "Saha ölçümü" in html and "Yönetim'de karar ver" in html and ">Operatör paneli<" in html
    assert "liveHealthBox" in html and "/api/lorawan" in html and "data-down" in html and "(simülasyon)" in html
    assert 'viewBox="-200 -90 3120 1840"' in html
    assert "ltown-svg" in html
    assert "/api/scada/network" in html
    # Ekran 1 regression guards (Nazire #166): CUSUM svg, demo sensors, 300 m fields, average table, logo
    assert 'id="cusum-svg"' in html and 'id="cusum-empty"' in html
    assert "drawStepSensors" in html and "demo-sensor" in html
    assert "hit_300m" in html and "distance_to_leak_m" in html
    assert "locate_delay_h" in html
    assert 'id="avg-card"' in html and "average_over_all_pipes" in html and "renderAverage" in html
    # canli simulasyon sekmesi (#218 ucunu kullanir)
    assert 'id="screen-live"' in html and "/api/scada/simulate-leak" in html and "expected" in html
    # #171 cross-review: cusum note, HYDRA logo, ETKB 2022 CO2 factor, Incheon labelling
    assert 'id="cusum-note"' in html
    assert "/assets/hydra-amblem-acik-zemin.svg" in html and "/assets/hydra-amblem-koyu-zemin.svg" in html
    assert 'rel="icon"' in html and "/assets/hydra-uygulama-ikonu.svg" in html
    assert "0,474" in html and "0.474" in html
    assert "0,427" not in html and "0.427" not in html
    assert "İncheon" in html and "ETKB 2022" in html
    # #272: the unverified KASKI 26.9 TL/m3 price is no longer on screen
    assert "KASKİ" not in html and "26.9" not in html and 'id="tl-slider"' not in html
    # audit #195: repeat transparency note in the benchmark table footnote
    assert "854 toplam alarmın 824'ü resmî skorda tekrar (repeat, 0 €/FP değil) sayılır" in html
    assert "operasyonel alarm yükünü azaltmak Yıl 2 hedefidir" in html
    assert "Skor resmî net skordur (su değeri − ekip − FP cezası)" in html


def test_logo_assets_are_served():
    for name in ("hydra-amblem-acik-zemin.svg", "hydra-amblem-koyu-zemin.svg", "hydra-uygulama-ikonu.svg"):
        r = client.get(f"/assets/{name}")
        assert r.status_code == 200, name
        assert "image/svg+xml" in r.headers["content-type"]
        assert "<svg" in r.text
    # old GEMINI/HidroMetrik placeholder logos were removed (#172)
    for old in ("logo-dark.svg", "logo-light.svg", "logo-mark.svg"):
        assert client.get(f"/assets/{old}").status_code == 404


def test_demo_steps_ui_fields_if_present():
    """Guard the demo_steps.json fields the Ekran 1 renderer depends on (K3 data)."""
    r = client.get("/api/scada/demo-steps")
    if r.status_code == 404:
        pytest.skip("demo_steps.json not present")
    assert r.status_code == 200
    d = r.json()
    assert len(d.get("steps", [])) == 4
    st1, st2, st3, st4 = d["steps"]
    # step 2/3: detected but outside the 300 m window → UI must not print "300 m içinde"
    assert st2["detected"] is True and st2["hit_300m"] is False and st2["distance_to_leak_m"] > 300
    assert st3["detected"] is True and st3["hit_300m"] is False and st3["distance_to_leak_m"] > 300
    # step 4: moved sensors, hit within 300 m, locate delay exposed
    assert st4["hit_300m"] is True and st4["distance_to_leak_m"] <= 300
    assert st4["locate_delay_h"] is not None and st4["locate_delay_h"] > 0
    assert len(st4["sensors"]) >= 8 and len(st4.get("moved_to", [])) == 3
    # average_over_all_pipes summary incl. the follow-up (relocation) rows
    avg = d.get("average_over_all_pipes", [])
    assert len(avg) >= 1
    assert any(row.get("mode") == "follow_up_mobile3" for row in avg)
    # pressure drop magnitudes are positive; UI sorts them descending by magnitude
    drops = list(st1["pressure_drop_m"].values())
    assert max(drops) > 0 and min(drops) >= 0


def test_network_real():
    r = client.get("/api/scada/network")
    assert r.status_code == 200
    g = r.json()
    assert list(g.keys())[0] == "meta"
    assert len(g["nodes"]) == 785 and len(g["pipes"]) == 905 and len(g["sensors"]) == 33
    assert {n["kind"] for n in g["nodes"]} == {"junction", "reservoir", "tank"}


def test_benchmark_real():
    r = client.get("/api/scada/benchmark")
    assert r.status_code == 200
    b = r.json()
    assert b["meta"]["schema"] == "benchmark/v1"
    assert b["meta"]["stage"] == "eval_2019"
    assert b["meta"]["frozen_commit"]
    teams = [row["team"] for row in b["rows"]]
    assert "Tongji" in teams and "Under Pressure" in teams
    assert any(t.startswith("HidroMetrik") for t in teams)
    for row in b["rows"]:
        assert "subset" in row and row["subset"] in ("official_23", "new_19")


def test_alarms_and_locations_real():
    r = client.get("/api/scada/alarms", params={"stage": "eval_2019"})
    assert r.status_code == 200
    a = r.json()
    assert list(a.keys())[0] == "meta"
    assert a["meta"]["schema"] == "alarm/v1"
    assert a["meta"]["stage"] == "eval_2019"
    assert a["meta"]["frozen_commit"]
    assert len(a["alarms"]) > 0
    first = a["alarms"][0]
    assert set(first) == {"alarm_id", "start", "end", "score", "channels", "method"}
    assert first["method"] == "cusum"

    # IF baseline file (additive, method=iforest)
    r_if = client.get("/api/scada/alarms", params={"stage": "eval_2019", "method": "iforest"})
    assert r_if.status_code == 200
    assert r_if.json()["meta"]["stage"] == "eval_2019"

    # calibrate stage
    r18 = client.get("/api/scada/alarms", params={"stage": "calibrate"})
    assert r18.status_code == 200
    assert r18.json()["meta"]["stage"] == "calibrate"

    rl = client.get("/api/scada/locations", params={"stage": "eval_2019"})
    assert rl.status_code == 200
    loc = rl.json()["locations"][0]
    assert set(loc) == {"alarm_id", "pipe_ids", "pipe_scores", "radius_m", "center_node"}
    assert len(loc["pipe_ids"]) == 3 and loc["radius_m"] == 300

    assert client.get("/api/scada/alarms", params={"stage": "bogus"}).status_code == 400
    assert client.get("/api/scada/alarms", params={"stage": "eval_2019", "method": "bogus"}).status_code == 400
    assert client.get("/api/scada/locations", params={"stage": "bogus"}).status_code == 400


def test_turkey_endpoints_real():
    rz = client.get("/api/turkey/izsu")
    assert rz.status_code == 200
    izsu = rz.json()
    assert izsu["meta"]["schema"] == "turkey_izsu/v1"
    assert len(izsu["districts"]) == 102
    assert izsu["summary"]["latest_year"] == 2023
    assert "KINIK" in izsu["summary"]["districts_above_target"]

    ri = client.get("/api/turkey/iski")
    assert ri.status_code == 200
    iski = ri.json()
    assert iski["meta"]["schema"] == "turkey_iski/v1"
    assert len(iski["mahalleler"]) == 947
    assert iski["metrics"]["r2_ridge"] > iski["metrics"]["r2_naive"]


def test_lorawan_endpoint_real():
    if not (REAL_DATA / "lorawan.json").exists():
        pytest.skip("lorawan.json not present")
    r = client.get("/api/lorawan")
    assert r.status_code == 200
    d = r.json()
    assert d["meta"]["schema"] == "lorawan/v1"
    assert len(d["rows"]) >= 1 and len(d["radio_budget"]) >= 1
    assert {"tpr", "delay_h_median", "fp", "delivered_share"} <= set(d["rows"][0])


# ---------------------------------------------------------------------------
# Synthetic DATA_DIR: demo / OSP filtering / graceful 404s
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_data(tmp_path, monkeypatch):
    d = tmp_path / "processed"
    d.mkdir()
    (d / "ltown_graph.json").write_text(
        json.dumps({"meta": {"schema": "graph/v1"}, "nodes": [], "pipes": [], "sensors": [], "valves": [], "pumps": []}),
        encoding="utf-8",
    )
    (d / "demo_steps.json").write_text(
        json.dumps(
            {
                "meta": {"schema": "demo/v1"},
                "leak": {"pipe_id": "p257", "rate_m3h": 6.0, "injected": True},
                "steps": [
                    {"step": 1, "title": "Sızıntı başlar", "sensors": [], "detected": None, "search_area_m": None, "lost_m3": 0},
                    {"step": 4, "title": "Gezici ölçerler", "sensors": ["n1"], "detected": True, "search_area_m": 300, "lost_m3": 54,
                     "location": {"pipe_ids": ["p257", "p261", "p430"], "radius_m": 300}},
                ],
            }
        ),
        encoding="utf-8",
    )
    runs = [
        {"k": 8, "mode": "hybrid", "sensors": ["n1"], "detect_rate": 0.6, "isolate_300m_rate": 0.4,
         "random_band": None, "noise_m": 0.02, "window": "daily"},
        {"k": 8, "mode": "random", "sensors": None, "detect_rate": 0.1, "isolate_300m_rate": 0.02,
         "random_band": {"mean": 0.1, "p10": 0.07, "p90": 0.13, "n_runs": 100}, "noise_m": 0.02, "window": "daily"},
        {"k": 16, "mode": "hybrid", "sensors": ["n1", "n54"], "detect_rate": 0.7, "isolate_300m_rate": 0.5,
         "random_band": None, "noise_m": 0.02, "window": "daily"},
        {"k": 8, "mode": "hybrid", "sensors": ["n1"], "detect_rate": 0.3, "isolate_300m_rate": 0.2,
         "random_band": None, "noise_m": 0.05, "window": "night_02_05"},
    ]
    (d / "osp_exp_a.json").write_text(json.dumps({"meta": {"schema": "placement/v1"}, "runs": runs}), encoding="utf-8")
    (d / "osp_exp_b.json").write_text(
        json.dumps({"meta": {"schema": "placement/v1"}, "runs": [{"k": 8, "mode": "fixed8"}],
                    "roving": [{"week": 1, "fixed": ["n1"], "mobile": ["n2"]}]}),
        encoding="utf-8",
    )
    if (REAL_DATA / "turkey_izsu.json").exists():
        shutil.copy(REAL_DATA / "turkey_izsu.json", d / "turkey_izsu.json")
    monkeypatch.setenv("DATA_DIR", str(d))
    return d


def test_demo_steps_and_graceful_404(tmp_data):
    r = client.get("/api/scada/demo-steps")
    assert r.status_code == 200
    assert r.json()["steps"][0]["step"] == 1
    # files that do not exist in the temp DATA_DIR → clean 404 detail
    rb = client.get("/api/scada/benchmark")
    assert rb.status_code == 404
    assert "henüz üretilmedi" in rb.json()["detail"]
    assert client.get("/api/turkey/iski").status_code == 404


def test_osp_placement_filters(tmp_data):
    all_runs = client.get("/api/osp/placement").json()
    assert len(all_runs["runs"]) == 4
    k8 = client.get("/api/osp/placement", params={"k": 8}).json()
    assert len(k8["runs"]) == 3
    hyb = client.get("/api/osp/placement", params={"k": 8, "mode": "hybrid"}).json()
    assert len(hyb["runs"]) == 2  # daily/noise 0.02 and night/noise 0.05
    hyb_day = client.get("/api/osp/placement", params={"k": 8, "mode": "hybrid", "window": "daily", "noise_m": 0.02}).json()
    assert len(hyb_day["runs"]) == 1
    assert hyb_day["runs"][0]["sensors"] == ["n1"]
    rnd = client.get("/api/osp/placement", params={"k": 8, "mode": "random"}).json()
    assert len(rnd["runs"]) == 1 and rnd["runs"][0]["random_band"]["n_runs"] == 100
    night = client.get("/api/osp/placement", params={"window": "night_02_05"}).json()
    assert len(night["runs"]) == 1
    noise = client.get("/api/osp/placement", params={"noise_m": 0.05}).json()
    assert len(noise["runs"]) == 1
    assert client.get("/api/osp/placement", params={"k": 99}).json()["runs"] == []
    rov = client.get("/api/osp/roving").json()
    assert len(rov["runs"]) == 1 and len(rov["roving"]) == 1


# ---------------------------------------------------------------------------
# CSV upload summary (stateless)
# ---------------------------------------------------------------------------

def test_upload_csv_semicolon_turkish_decimal_and_zero_vs_missing(tmp_data):
    csv_text = (
        "YIL;ILCE;SU_KAYIPLARI;SISTEME_GIREN_SU_MIKTARI\n"
        "2023;KINIK;1.500,5;2.000,0\n"
        "2023;MENDERES;0;1.000\n"
        "2023;EKSIK;;500\n"
    )
    before = sorted(p.name for p in tmp_data.iterdir())
    r = client.post("/api/turkey/upload-csv", files={"file": ("ornek.csv", csv_text.encode("utf-8"), "text/csv")})
    assert r.status_code == 200
    d = r.json()
    assert list(d.keys())[0] == "meta"
    assert d["meta"]["schema"] == "turkey_upload/v1"
    assert d["meta"]["source"] == "ornek.csv"
    rows = {row["district"]: row for row in d["districts"]}
    assert rows["KINIK"]["loss_pct"] == pytest.approx(75.025, abs=0.01)  # 1500.5 / 2000 * 100
    assert rows["KINIK"]["gap_to_25pct"] == pytest.approx(50.025, abs=0.01)
    assert rows["KINIK"]["physical_m3"] is None
    assert rows["KINIK"]["unbilled_authorized_m3"] is None  # column absent → null
    # 0 is a value (not missing): 0 / 1000 → 0.0 %
    assert rows["MENDERES"]["loss_pct"] == 0.0
    assert rows["MENDERES"]["gap_to_25pct"] == -25.0
    # missing cell → null (never zero-filled)
    assert rows["EKSIK"]["loss_pct"] is None and rows["EKSIK"]["gap_to_25pct"] is None
    assert d["summary"]["latest_year"] == 2023
    assert d["summary"]["districts_above_target"] == ["KINIK"]
    assert d["summary"]["duplicate_districts"] == []
    assert d["summary"]["rows_with_balance_issues"] == 0
    assert d["summary"]["rows_with_missing_input"] == 1
    # nothing written to the data directory
    assert sorted(p.name for p in tmp_data.iterdir()) == before


def test_upload_csv_comma_separated_english_headers():
    csv_text = "year,district,loss_m3,system_input_m3\n2022,ALIAGA,200,1000\n2023,ALIAGA,300,1000\n"
    r = client.post("/api/turkey/upload-csv", files={"file": ("en.csv", csv_text.encode("utf-8"), "text/csv")})
    assert r.status_code == 200
    d = r.json()
    assert d["summary"]["latest_year"] == 2023
    assert d["summary"]["districts_above_target"] == ["ALIAGA"]
    assert d["districts"][-1]["loss_pct"] == 30.0
    assert d["districts"][-1]["gap_to_25pct"] == 5.0


def test_upload_csv_missing_columns_is_422(tmp_data):
    csv_text = "YIL;ILCE\n2023;KINIK\n"
    r = client.post("/api/turkey/upload-csv", files={"file": ("bad.csv", csv_text.encode("utf-8"), "text/csv")})
    assert r.status_code == 422
    assert "eksik" in r.json()["detail"]


def test_upload_csv_empty_is_422(tmp_data):
    r = client.post("/api/turkey/upload-csv", files={"file": ("empty.csv", b"", "text/csv")})
    assert r.status_code == 422


def test_upload_csv_totals_exclude_missing_loss_from_denominator():
    # #209: B's 1000 m3 must NOT enter the denominator when its loss is null → 300/1000 = 30 %, not 15 %
    csv_text = (
        "YIL;ILCE;SU_KAYIPLARI;SISTEME_GIREN_SU_MIKTARI\n"
        "2023;A;300;1000\n"
        "2023;B;;1000\n"
    )
    r = client.post("/api/turkey/upload-csv", files={"file": ("totals.csv", csv_text.encode("utf-8"), "text/csv")})
    assert r.status_code == 200
    t = r.json()["totals"][0]
    assert t["year"] == 2023
    assert t["system_input_m3"] == 1000.0
    assert t["loss_m3"] == 300.0
    assert t["loss_pct"] == 30.0
    assert t["rows"] == 2


def test_upload_csv_four_iwa_identities_and_izsu_columns(tmp_data):
    # #209: official İZSU column names recognised; all four IWA identities checked (same as izsu.py)
    header = (
        "YIL;ILCE;SISTEME_GIREN_SU_MIKTARI;IZINLI_TUKETIM;FATURALANAN_IZINLI_SU_TUKETIMI;"
        "FATURALANMAYAN_IZINLI_TUKETIM;GELIR_GETIREN_SU_MIKTARI;GELIR_GETIRMEYEN_SU_MIKTARI;"
        "SU_KAYIPLARI;FIZIKI_KAYIPLAR;IDARI_KAYIPLAR\n"
    )
    good = "2023;IYI;1000;800;700;100;600;400;200;150;50\n"
    b1 = "2023;KOTU1;1000;700;600;100;600;400;200;150;50\n"  # input != authorized + loss (1000 vs 900)
    b2 = "2023;KOTU2;1000;800;650;100;600;400;200;150;50\n"  # authorized != billed + unbilled (800 vs 750)
    b3 = "2023;KOTU3;1000;800;700;100;500;400;200;150;50\n"  # input != revenue + non_revenue (1000 vs 900)
    b4 = "2023;KOTU4;1000;800;700;100;600;400;200;190;50\n"  # loss != physical + apparent (200 vs 240)
    r = client.post(
        "/api/turkey/upload-csv",
        files={"file": ("izsu4.csv", (header + good + b1 + b2 + b3 + b4).encode("utf-8"), "text/csv")},
    )
    assert r.status_code == 200
    d = r.json()
    rows = {x["district"]: x for x in d["districts"]}
    # GELIR_GETIREN_SU_MIKTARI → revenue_m3; İZSU authorised columns carried too
    assert rows["IYI"]["revenue_m3"] == 600.0
    assert rows["IYI"]["non_revenue_m3"] == 400.0
    assert rows["IYI"]["authorized_m3"] == 800.0
    assert rows["IYI"]["billed_authorized_m3"] == 700.0
    assert rows["IYI"]["unbilled_authorized_m3"] == 100.0
    assert rows["IYI"]["balance_issues"] == []
    assert rows["KOTU1"]["balance_issues"] == [{"identity": "input=authorized+loss", "gap_m3": 100.0}]
    assert rows["KOTU2"]["balance_issues"] == [{"identity": "authorized=billed+unbilled", "gap_m3": 50.0}]
    assert rows["KOTU3"]["balance_issues"] == [{"identity": "input=revenue+non_revenue", "gap_m3": 100.0}]
    assert rows["KOTU4"]["balance_issues"] == [{"identity": "loss=physical+apparent", "gap_m3": -40.0}]
    assert d["summary"]["rows_with_balance_issues"] == 4


def test_upload_csv_izsu_parity_with_reference_json(tmp_data):
    """Same İZSU data uploaded gives the same quality summary as turkey_izsu.json (32 / 7, #209)."""
    try:
        from src.turkey import izsu as izsu_mod
    except Exception:
        pytest.skip("src.turkey.izsu not importable")
    import os
    if not os.environ.get("HIDROMETRIK_RAW_DIR"):
        pytest.skip("HIDROMETRIK_RAW_DIR not set")
    try:
        raw_path = izsu_mod.default_path()
    except RuntimeError:
        pytest.skip("HIDROMETRIK_RAW_DIR not set")
    if not raw_path.exists():
        pytest.skip("raw İZSU xlsx not present in HIDROMETRIK_RAW_DIR/izsu")
    ref_file = REAL_DATA / "turkey_izsu.json"
    if not ref_file.exists():
        pytest.skip("turkey_izsu.json not present")
    import io as _io
    import pandas as pd

    src = pd.read_excel(raw_path)
    buf = _io.StringIO()
    src.to_csv(buf, sep=";", index=False, decimal=",")
    r = client.post("/api/turkey/upload-csv", files={"file": ("izsu.csv", buf.getvalue().encode("utf-8"), "text/csv")})
    assert r.status_code == 200
    out = r.json()
    ref = json.loads(ref_file.read_text(encoding="utf-8"))
    assert out["summary"]["rows_with_balance_issues"] == ref["summary"]["rows_with_balance_issues"] == 32
    assert out["summary"]["duplicate_districts"] == ref["summary"]["duplicate_districts"]
    assert [t["loss_pct"] for t in out["totals"]] == [t["loss_pct"] for t in ref["totals"]]


def test_to_float_turkish_thousand_dots_and_decimals():
    from src.api.app import _to_float

    assert _to_float("1.200.000") == 1200000.0
    assert _to_float("1.200") == 1200.0
    assert _to_float("12.345") == 12345.0
    assert _to_float("1.234.567,89") == 1234567.89
    assert _to_float("1,234,567.89") == 1234567.89
    assert _to_float("1.500,5") == 1500.5
    assert _to_float("0,427") == 0.427
    assert _to_float("0.427") == 0.427  # plain decimal keeps its dot
    assert _to_float("12.34") == 12.34
    assert _to_float("-1.200") == -1200.0
    assert _to_float("") is None and _to_float("-") is None and _to_float("nan") is None


def test_upload_csv_turkish_thousand_dots():
    csv_text = (
        "YIL;ILCE;SU_KAYIPLARI;SISTEME_GIREN_SU_MIKTARI\n"
        "2023;BUYUK;1.200.000;2.400.000\n"
        "2023;BINLIK;1.200;1.200\n"
        "2023;ONDALIK;0,427;1.000\n"
    )
    r = client.post("/api/turkey/upload-csv", files={"file": ("tr_binlik.csv", csv_text.encode("utf-8"), "text/csv")})
    assert r.status_code == 200
    rows = {row["district"]: row for row in r.json()["districts"]}
    assert rows["BUYUK"]["system_input_m3"] == 2400000.0
    assert rows["BUYUK"]["loss_m3"] == 1200000.0
    assert rows["BUYUK"]["loss_pct"] == 50.0
    assert rows["BINLIK"]["system_input_m3"] == 1200.0
    assert rows["BINLIK"]["loss_m3"] == 1200.0
    assert rows["BINLIK"]["loss_pct"] == 100.0
    assert rows["ONDALIK"]["loss_m3"] == pytest.approx(0.427)
    assert rows["ONDALIK"]["loss_pct"] == pytest.approx(0.04, abs=0.01)


def test_upload_csv_contract_quality_fields(tmp_data):
    """CONTRACTS.md §3.7 parity for uploads: unbilled_authorized_m3, duplicate flag, balance issues."""
    csv_text = (
        "YIL;ILCE;SU_KAYIPLARI;SISTEME_GIREN_SU_MIKTARI;SATILAN_SU;BEDELSIZ_SU;FIZIKI_KAYIP;IDARI_KAYIP\n"
        "2019;KINIK;1000;2000;500;100;400;100\n"
        "2020;KINIK;1000;2000;500;100;400;100\n"
        "2020;CESME;300;1000;600;50;250;50\n"
    )
    r = client.post("/api/turkey/upload-csv", files={"file": ("kalite.csv", csv_text.encode("utf-8"), "text/csv")})
    assert r.status_code == 200
    d = r.json()
    rows = {(x["district"], x["year"]): x for x in d["districts"]}
    # unbilled_authorized_m3 carried per row (BEDELSIZ_SU)
    assert rows[("KINIK", 2019)]["unbilled_authorized_m3"] == 100.0
    assert rows[("CESME", 2020)]["unbilled_authorized_m3"] == 50.0
    # identical 2019 & 2020 rows are flagged in both years (same flag name as turkey_izsu.json)
    assert rows[("KINIK", 2019)]["quality_flag"] == "duplicate_row_2019_2020"
    assert rows[("KINIK", 2020)]["quality_flag"] == "duplicate_row_2019_2020"
    assert rows[("CESME", 2020)]["quality_flag"] is None
    # IWA identity where columns exist: loss != physical + apparent (1000 vs 500) → balance issue
    assert rows[("KINIK", 2019)]["balance_issues"] == [{"identity": "loss=physical+apparent", "gap_m3": 500.0}]
    assert rows[("KINIK", 2020)]["balance_issues"] == [{"identity": "loss=physical+apparent", "gap_m3": 500.0}]
    assert rows[("CESME", 2020)]["balance_issues"] == []
    assert d["summary"]["duplicate_districts"] == ["KINIK"]
    assert d["summary"]["rows_with_balance_issues"] == 2


# ---------------------------------------------------------------------------
# Report generation (template first, numbers verified)
# ---------------------------------------------------------------------------

def test_report_generate_by_district_and_year(tmp_data):
    if not (tmp_data / "turkey_izsu.json").exists():
        pytest.skip("turkey_izsu.json not present")
    r = client.post("/api/report/generate", json={"district": "KINIK", "year": 2023, "use_ollama": False})
    assert r.status_code == 200
    out = r.json()
    assert out["generator"] == "template"
    assert out["numbers_checked"] is True
    assert out["unverified_numbers"] == []
    assert isinstance(out["text"], str) and len(out["text"]) > 100
    assert "KINIK" in out["text"].upper()


def test_report_generate_direct_report_input(tmp_data):
    src = REAL_DATA / "report_input.json"
    if not src.exists() or not (tmp_data / "turkey_izsu.json").exists():
        pytest.skip("report_input.json not present")
    inp = json.loads(src.read_text(encoding="utf-8"))
    r = client.post("/api/report/generate", json=inp)
    assert r.status_code == 200
    out = r.json()
    assert out["numbers_checked"] is True
    assert out["generator"] in ("template", "ollama")


def test_report_generate_unknown_district_404_and_bad_body_422(tmp_data):
    if not (tmp_data / "turkey_izsu.json").exists():
        pytest.skip("turkey_izsu.json not present")
    r404 = client.post("/api/report/generate", json={"district": "YOKBOYLE", "year": 2023})
    assert r404.status_code == 404
    r422 = client.post("/api/report/generate", json={"foo": "bar"})
    assert r422.status_code == 422


def test_simulate_leak_endpoint():
    ok = client.post("/api/scada/simulate-leak", json={"pipe_id": "p12", "seed": 1})
    assert ok.status_code == 200 and ok.json()["pipe_id"] == "p12"
    assert client.post("/api/scada/simulate-leak", json={}).status_code == 200
    for bad in ({"pipe_id": "yok"}, {"pipe_id": 5}, {"pipe_id": ["p12"]}, {"rate_m3h": 7}, {"rate_m3h": "x"}, {"layout": "z"}, {"layout": []}, {"seed": -1}):
        assert client.post("/api/scada/simulate-leak", json=bad).status_code == 400
