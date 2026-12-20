import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.turkey import iski, izsu
from src.turkey.common import norm_tr, write_json

IZSU_COLS = ["YIL", "ILCE", *izsu.COLS.values()]


def izsu_row(year, district, system_input=1000, loss=300, physical=250):
    authorized = system_input - loss
    return {
        "YIL": year, "ILCE": district,
        "SISTEME_GIREN_SU_MIKTARI": system_input,
        "IZINLI_TUKETIM": authorized,
        "FATURALANAN_IZINLI_SU_TUKETIMI": authorized - 10,
        "FATURALANMAYAN_IZINLI_TUKETIM": 10,
        "GELIR_GETIREN_SU_MIKTARI": authorized - 10,
        "GELIR_GETIRMEYEN_SU_MIKTARI": loss + 10,
        "SU_KAYIPLARI": loss,
        "FIZIKI_KAYIPLAR": physical,
        "IDARI_KAYIPLAR": loss - physical,
    }


@pytest.fixture
def izsu_file(tmp_path):
    rows = [
        izsu_row(2019, "AYNI"), izsu_row(2020, "AYNI"),            # duplicate
        izsu_row(2019, "FARKLI"), izsu_row(2020, "FARKLI", loss=310, physical=260),
        izsu_row(2020, "SIFIR", loss=0, physical=0),               # 0 is a value
        izsu_row(2020, "BOS"),                                     # loss cell missing
        izsu_row(2020, "BOZUK", physical=999),                     # breaks loss=physical+apparent
    ]
    df = pd.DataFrame(rows, columns=IZSU_COLS)
    df.loc[df.ILCE == "BOS", "SU_KAYIPLARI"] = np.nan
    df.loc[df.ILCE == "BOZUK", "IDARI_KAYIPLAR"] = 0
    path = tmp_path / "su-kayiplari.xlsx"
    df.to_excel(path, index=False)
    return path


def by(out, district, year):
    return next(r for r in out["districts"] if r["district"] == district and r["year"] == year)


def test_norm_tr_handles_turkish_case_and_suffix():
    assert norm_tr("Burgazada Mah") == "BURGAZADA"
    assert norm_tr("izzet paşa mahallesi") == "İZZETPAŞA"
    assert norm_tr("  ") is None
    assert norm_tr(None) is None


def test_izsu_duplicate_rows_flagged_not_dropped(izsu_file):
    out = izsu.build(izsu.load(izsu_file))
    assert by(out, "AYNI", 2019)["quality_flag"] == izsu.DUPLICATE_FLAG
    assert by(out, "AYNI", 2020)["quality_flag"] == izsu.DUPLICATE_FLAG
    assert by(out, "FARKLI", 2019)["quality_flag"] is None
    assert out["summary"]["duplicate_districts"] == ["AYNI"]


def test_izsu_loss_pct_and_gap(izsu_file):
    out = izsu.build(izsu.load(izsu_file))
    row = by(out, "FARKLI", 2020)
    assert row["loss_pct"] == 31.0
    assert row["gap_to_25pct"] == 6.0


def test_izsu_zero_is_value_missing_is_null(izsu_file):
    out = izsu.build(izsu.load(izsu_file))
    zero = by(out, "SIFIR", 2020)
    assert zero["loss_m3"] == 0 and zero["loss_pct"] == 0.0
    missing = by(out, "BOS", 2020)
    assert missing["loss_m3"] is None or (isinstance(missing["loss_m3"], float) and math.isnan(missing["loss_m3"]))
    assert missing["loss_pct"] is None and missing["gap_to_25pct"] is None


def test_izsu_balance_identity_checked(izsu_file):
    out = izsu.build(izsu.load(izsu_file))
    issues = by(out, "BOZUK", 2020)["balance_issues"]
    assert [i["identity"] for i in issues] == ["loss=physical+apparent"]
    assert by(out, "FARKLI", 2020)["balance_issues"] == []


def test_write_json_has_meta_first_and_no_nan(izsu_file, tmp_path):
    path = write_json(izsu.build(izsu.load(izsu_file)), "turkey_izsu.json", tmp_path)
    text = path.read_text(encoding="utf-8")
    assert "NaN" not in text
    data = json.loads(text)
    assert next(iter(data)) == "meta"
    assert data["meta"]["data_kind"] == "open_data"
    assert by(data, "BOS", 2020)["loss_m3"] is None


def faults(year, rows):
    df = pd.DataFrame(rows, columns=["district", "mahalle", "faults"])
    df["dkey"] = df.district.map(iski.district_key)
    df["mkey"] = df.mahalle.map(norm_tr)
    return df


def buildings(rows):
    df = pd.DataFrame(rows, columns=["ilce_adi", "mahalle_adi", *iski.AGE_COLS, *iski.FLOOR_COLS])
    df["dkey"] = df.ilce_adi.map(iski.district_key)
    df["mkey"] = df.mahalle_adi.map(norm_tr)
    df["buildings"] = df[iski.AGE_COLS].sum(axis=1)
    return df


def test_iski_table_drops_missing_year_keeps_zero():
    b = buildings([
        ["ADALAR", "BURGAZADA", 400, 400, 200, 900, 100, 0],
        ["ADALAR", "MADEN", 100, 100, 300, 500, 0, 0],
        ["BÜYÜKÇEKMECE", "FATİH", 50, 100, 350, 450, 50, 0],
    ])
    years = {
        2020: faults(2020, [["ADALAR", "BURGAZADA MAH", 10], ["ADALAR", "MADEN MAH", 0], ["B.ÇEKMECE", "FATİH MAH", 5]]),
        2021: faults(2021, [["ADALAR", "BURGAZADA MAH", 12], ["ADALAR", "MADEN MAH", 0], ["B.ÇEKMECE", "FATİH MAH", 6]]),
        2022: faults(2022, [["ADALAR", "BURGAZADA MAH", 11], ["ADALAR", "MADEN MAH", 0]]),  # FATİH missing
        2023: faults(2023, [["ADALAR", "BURGAZADA MAH", 13], ["ADALAR", "MADEN MAH", 0], ["B.ÇEKMECE", "FATİH MAH", 7]]),
    }
    table, stats = iski.build_table(years, b)
    assert sorted(table.mahalle) == ["BURGAZADA MAH", "MADEN MAH"]   # dropped, not zero-filled
    maden = table[table.mahalle == "MADEN MAH"].iloc[0]
    assert maden["faults_2023"] == 0 and maden["density_2023"] == 0
    burgaz = table[table.mahalle == "BURGAZADA MAH"].iloc[0]
    assert burgaz["density_2023"] == pytest.approx(13.0)              # 13 / 1000 buildings × 1000
    assert burgaz["pre1980_share"] == pytest.approx(0.4)
    assert stats["matched_exact"] == 3                                 # B.ÇEKMECE alias resolved


def test_iski_fuzzy_match_within_district_only():
    b = buildings([["AVCILAR", "GÜMÜŞPALA", 1, 1, 1, 3, 0, 0], ["KARTAL", "GÜMÜSPALAX", 1, 1, 1, 3, 0, 0]])
    keys = pd.DataFrame({"dkey": ["AVCILAR", "AVCILAR"], "mkey": ["GÜMÜSPALA", "BAŞKA"]})
    m = iski.match_keys(keys, b)
    assert m[("AVCILAR", "GÜMÜSPALA")] == (("AVCILAR", "GÜMÜŞPALA"), "fuzzy")
    assert ("AVCILAR", "BAŞKA") not in m


def test_iski_evaluate_out_of_fold():
    rng = np.random.default_rng(0)
    n = 60
    t = pd.DataFrame({
        "density_2020": rng.uniform(50, 300, n), "density_2021": rng.uniform(50, 300, n),
        "density_2022": rng.uniform(50, 300, n), "pre1980_share": rng.uniform(0, 1, n),
        "y1980_2000_share": rng.uniform(0, 1, n), "floors_5_9_share": rng.uniform(0, 1, n),
        "floors_9_19_share": rng.uniform(0, 0.2, n), "log_buildings": rng.uniform(5, 8, n),
    })
    t["density_2023"] = t[["density_2020", "density_2021", "density_2022"]].mean(axis=1) + 100 * t.pre1980_share
    out, metrics = iski.evaluate(t)
    assert metrics["n"] == n and out["pred_ridge"].notna().all()
    assert metrics["r2_ridge"] > metrics["r2_naive"]
    assert (out["pred_naive"] == t["density_2022"]).all()


RAW = os.environ.get("HIDROMETRIK_RAW_DIR")


@pytest.mark.skipif(not RAW or not (Path(RAW or ".") / "izsu").exists(), reason="HIDROMETRIK_RAW_DIR not set")
def test_real_data_end_to_end():
    out = izsu.build(izsu.load())
    totals = {t["year"]: t["loss_pct"] for t in out["totals"]}
    assert totals[2019] == 30.69 and totals[2023] == 27.69
    assert len(out["summary"]["duplicate_districts"]) == 7
    res = iski.build(*iski.load_all())
    m = res["metrics"]
    assert m["n"] > 800
    assert m["r2_ridge"] > m["r2_naive"]
