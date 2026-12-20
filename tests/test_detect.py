"""Tests for K2 detection pipeline (``src/ml/detect.py``)."""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.ml import detect as D

REPO_ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# Synthetic unit tests (no raw data required)
# ---------------------------------------------------------------------------

def test_pump_state_bimodal_and_nan_safe():
    flows = pd.DataFrame({"PUMP_1": [0.0, 43.9, np.nan, 0.5, 44.0, 0.0]}, index=pd.date_range("2018-01-01", periods=6, freq="5min"))
    st = D.pump_state(flows)
    assert list(st[:2]) == [0.0, 1.0]
    assert st[2] == 1.0  # NaN filled forward
    assert list(st[3:]) == [0.0, 1.0, 0.0]


def test_build_features_primary_vs_pressure_only():
    idx = pd.date_range("2018-01-01", periods=4, freq="5min")
    p = pd.DataFrame({"n1": [1.0, 2.0, 3.0, 4.0], "n2": [1.0, np.nan, 3.0, 4.0]}, index=idx)
    f = pd.DataFrame({"PUMP_1": [0.0, 0.0, 43.9, 43.9], "p227": [10.0, 10.0, 11.0, 11.0]}, index=idx)
    lv = pd.DataFrame({"T1": [3.0, 3.1, 3.2, 3.3]}, index=idx)
    fp = D.build_features(p, f, lv)
    assert {"n1", "n2", "PUMP_1", "p227", "pump_on", "sin1", "cos1", "sin2", "cos2", D.LEVEL_FEATURE} <= set(fp.columns)
    assert np.allclose(fp["pump_on"].to_numpy(), [0, 0, 1, 1])
    # missing cell ffilled for predictors only; observed stays NaN in compute_residuals
    assert fp.loc[idx[1], "n2"] == 1.0
    fo = D.build_features(p, None, None)
    assert list(fo.columns) == ["n1", "n2"]


def test_model_roundtrip_and_residual_nan_preserved():
    rng = np.random.default_rng(0)
    idx = pd.date_range("2018-01-01", periods=300, freq="5min")
    base = np.cumsum(rng.normal(0, 0.01, 300)) + 30
    p = pd.DataFrame({"n1": base, "n2": 0.5 * base + 15 + rng.normal(0, 0.01, 300), "n3": 0.2 * base + 5}, index=idx)
    f = pd.DataFrame({"PUMP_1": np.where(np.arange(300) % 40 < 20, 0.0, 43.9), "p227": 100 + rng.normal(0, 0.1, 300)}, index=idx)
    lv = pd.DataFrame({"T1": 3.2 + rng.normal(0, 0.05, 300)}, index=idx)
    mask = np.ones(300, dtype=bool)
    m = D.fit_primary_model(p, f, mask, levels=lv, alpha=1.0)
    m.center = np.zeros(len(m.channels))
    m.scale = np.ones(len(m.channels))
    m.h = np.full(len(m.channels), 10.0)
    d = m.to_dict()
    m2 = D.BaselineModel.from_dict(json.loads(json.dumps(d)))
    assert m2.channels == m.channels and np.allclose(m2.h, 10.0)
    for a, b in zip(m.targets, m2.targets):
        assert a["features"] == b["features"]
        assert np.allclose(a["coef"], b["coef"], atol=1e-5)
    p_nan = p.copy()
    p_nan.iloc[5, 1] = np.nan
    R = D.compute_residuals(m2, p_nan, f, lv)
    assert R.shape == (300, len(m2.channels))
    assert np.isnan(R[5, 1])  # missing observed → residual NaN (never 0-filled)
    assert np.all(np.isfinite(R[6, 1]))


def test_threshold_from_clean_max_strict_and_floor():
    clean = np.array([0.0, 4.35, 8.09, 195.7])
    h = D.threshold_from_clean_max(clean)
    assert np.all(h > clean)
    assert np.all(h >= D.H_FLOOR)
    assert np.allclose(h % D.H_GRID_STEP, 0, atol=1e-9)
    assert h[0] == D.H_FLOOR


def test_cusum_episode_start_release_and_nan_hold():
    T = 400
    d = np.zeros((T, 2), dtype=np.float64)
    # channel 0: sustained positive evidence 100..200, then normal (0)
    d[100:200, 0] = 5.0
    # channel 1: NaN gap then a spike
    d[:] = np.where(np.arange(T)[:, None] == 150, np.nan, d)
    d[300:310, 1] = 10.0
    h = np.array([20.0, 20.0])
    eps = D.cusum_episodes(d, k=0.5, h=h, release_window=36, release_steps=12)
    ch0 = [e for e in eps if e["channel"] == 0]
    ch1 = [e for e in eps if e["channel"] == 1]
    assert len(ch0) == 1
    assert ch0[0]["start"] == 104  # 5 - 0.5 per step, h=20 → crosses at t=104
    assert ch0[0]["end"] is not None and ch0[0]["end"] >= 200 and ch0[0]["end"] < 240
    assert ch0[0]["peak"] == 5.0
    assert len(ch1) == 1 and ch1[0]["start"] == 302  # 10 - 0.5 per step, h=20 → crosses at t=302
    # NaN at t=150 held the state (did not release channel 0)
    assert not any(e["end"] == 150 for e in ch0)


def test_cusum_per_channel_threshold_array_validation():
    d = np.zeros((10, 2))
    with pytest.raises(ValueError):
        D.cusum_episodes(d, 0.5, np.array([1.0, 2.0, 3.0]))


def test_merge_episodes_onset_clustering():
    eps = [
        {"channel": 0, "start": 100, "end": 500, "peak": 30.0},
        {"channel": 1, "start": 108, "end": 300, "peak": 22.0},  # same onset (≤12 steps)
        {"channel": 2, "start": 200, "end": 260, "peak": 18.0},  # later, not merged
    ]
    events = D.merge_episodes(eps, ["n1", "n2", "n3"], merge_gap_steps=12)
    assert len(events) == 2
    assert events[0]["start"] == 100 and events[0]["end"] == 500
    assert events[0]["channels"][0] == "n1" and set(events[0]["channels"]) == {"n1", "n2"}
    assert events[1]["channels"] == ["n3"]


def test_iforest_events_detects_anomalous_window():
    rng = np.random.default_rng(0)
    R_clean = rng.normal(0, 1, (300, 4))
    R_all = rng.normal(0, 1, (600, 4))
    R_all[400:430, 0] -= 12.0  # clear pressure drop anomaly
    model = D.BaselineModel(
        channels=["n1", "n2", "n3", "n4"], sign=np.array([-1.0, -1, -1, 1.0]),
        features=[], targets=[{} for _ in range(4)],
        center=np.zeros(4), scale=np.ones(4), k=0.5, h=np.full(4, 10.0), ridge_alpha=1.0,
    )
    events = D.iforest_events(R_clean, R_all, model, model.channels)
    assert len(events) >= 1
    assert any(ev["start"] <= 430 and ev["end"] >= 400 for ev in events)
    assert all(ev["method"] == "iforest" for ev in events)


def test_upsample_delivered_to_5min_preserves_nan_and_repeats_interval_value():
    idx = pd.date_range("2018-01-01 00:00", periods=4, freq="15min")
    wide = pd.DataFrame({"n1": [1.0, np.nan, 3.0, 4.0], "n2": [10.0, 11.0, 12.0, 13.0]}, index=idx)
    up = D._upsample_delivered_to_5min(wide)
    assert len(up) == 12
    assert list(up["n1"].iloc[0:3]) == [1.0, 1.0, 1.0]
    assert up["n1"].iloc[3:6].isna().all()  # lost interval stays NaN
    assert list(up["n2"].iloc[3:6]) == [11.0, 11.0, 11.0]
    assert list(up["n2"].iloc[9:12]) == [13.0, 13.0, 13.0]


def test_write_sensors_2018_csv_from_synthetic_raw(tmp_path):
    idx = pd.date_range("2018-01-01 00:00", periods=3, freq="5min")
    fmt = "%Y-%m-%d %H:%M:%S"
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "2018_SCADA_Pressures.csv").write_text(
        "Timestamp;n1;n2\n" + "\n".join(f"{t.strftime(fmt)};{v};{w}" for t, v, w in zip(idx, ["28,92", "29,00", "29,10"], ["33,87", "", "34,00"])) + "\n",
        encoding="utf-8",
    )
    (raw / "2018_SCADA_Flows.csv").write_text(
        "Timestamp;PUMP_1\n" + "\n".join(f"{t.strftime(fmt)};0,00" for t in idx) + "\n", encoding="utf-8")
    (raw / "2018_SCADA_Levels.csv").write_text(
        "Timestamp;T1\n" + "\n".join(f"{t.strftime(fmt)};3,50" for t in idx) + "\n", encoding="utf-8")
    info = D.write_sensors_2018_csv(raw, tmp_path / "processed")
    assert info["rows"] == 6 and info["sensors"] == 2
    with gzip.open(info["path"], "rt", encoding="utf-8") as fh:
        header = fh.readline().strip()
        body = fh.read().splitlines()
    assert header == "timestamp,sensor_id,kind,value,valid"
    assert body[0] == "2018-01-01T00:00:00,n1,pressure,28.92,1"
    # missing cell → empty value + valid=0 (never 0-filled)
    assert "2018-01-01T00:05:00,n2,pressure,,0" in body


# ---------------------------------------------------------------------------
# Raw-data integration tests (skipped when raw dir / frozen config missing)
# ---------------------------------------------------------------------------

def _raw_or_skip() -> Path:
    env = os.environ.get("HIDROMETRIK_RAW_DIR")
    if not env or not (Path(env) / "2018_SCADA_Pressures.csv").exists():
        pytest.skip("HIDROMETRIK_RAW_DIR not set")
    return Path(env)


def test_load_scada_2018_shapes_and_no_nan():
    raw = _raw_or_skip()
    sc = D.load_scada(2018, raw, stage="train")
    assert sc.pressures.shape == (105120, 33)
    assert sc.flows.shape == (105120, 3)
    assert sc.levels.shape == (105120, 1)
    assert sc.pressures.isna().sum().sum() == 0
    # 0 is a value, not NaN: PUMP_1 off periods are real zeros
    assert (sc.flows["PUMP_1"] == 0).sum() > 1000


def test_load_fixed_repairs_2018():
    raw = _raw_or_skip()
    reps = D.load_fixed_repairs_2018(raw)
    assert len(reps) == 10
    assert {r["link_id"] for r in reps} == {"p461", "p232", "p673", "p628", "p538", "p866", "p31", "p183", "p158", "p369"}
    assert reps[0]["end"] == pd.Timestamp("2018-04-02 11:40")


def test_frozen_config_consistent_with_calibration_window():
    cfg_file = D.config_path()
    if not cfg_file.exists():
        pytest.skip("configs/frozen_thresholds.json not built yet")
    cfg = D.load_frozen_config(cfg_file)
    assert cfg["params"]["clean_window"] == ["2018-01-01T00:00:00", "2018-01-07T23:55:00"]
    assert cfg["calibration"]["clean_alarm_count"] == 0
    assert cfg["calibration"]["n_clean_samples"] == 2016
    assert len(cfg["primary"]["channels"]) == 36
    assert len(cfg["lorawan"]["model"]["channels"]) == 33
    for ch, h in cfg["calibration"]["h_primary"].items():
        assert h > 0
    m = D.BaselineModel.from_dict(cfg["primary"])
    assert m.h.shape == (36,)
    assert np.all(m.h >= D.H_FLOOR)


def test_lorawan_eval_on_truncated_delivered_table():
    raw = _raw_or_skip()
    cfg_file = D.config_path()
    if not cfg_file.exists():
        pytest.skip("configs/frozen_thresholds.json not built yet")
    # 60 days of full 2018 pressures (includes the 2018-02-10 repair p232)
    sc = D.load_scada(2018, raw, stage="train")
    n = 60 * 288
    sub = sc.pressures.iloc[:n]
    cols = [str(c) for c in sub.columns]
    df = pd.DataFrame(
        {
            "timestamp": np.tile(sub.index.strftime("%Y-%m-%dT%H:%M:%S").to_numpy(), len(cols)),
            "sensor_id": np.repeat(cols, n),
            "value": sub.to_numpy(dtype=np.float64).T.ravel(),
        }
    )
    res = D.lorawan_eval(df, raw=raw)
    assert set(res.keys()) == {"tpr", "delay_h_median", "fp"}
    assert 0.0 <= res["tpr"] <= 1.0
    assert isinstance(res["fp"], int) and res["fp"] >= 0
    assert res["delay_h_median"] is None or isinstance(res["delay_h_median"], float)


# ---------------------------------------------------------------------------
# #208: residual-space localisation signatures + preserved run1 / run2 record
# ---------------------------------------------------------------------------

def test_residual_space_signatures_formula():
    """ev_sig = (dp @ A.T) / scale[:33], A = I - B, B[j,f] = coef/sd (#208)."""
    cfg_file = D.config_path()
    sig_path = REPO_ROOT / "data" / "processed" / "ltown_sensitivity.npz"
    if not cfg_file.exists() or not sig_path.exists():
        pytest.skip("frozen config or ltown_sensitivity.npz not present")
    from src.ml.sensitivity import load_signatures

    model = D.BaselineModel.from_dict(D.load_frozen_config(cfg_file)["primary"])
    raw_sig = load_signatures(sig_path)
    ev = D.residual_space_signatures(model, raw_sig)
    pnames = [str(c) for c in model.channels[:33]]
    A = np.eye(33)
    for j, targ in enumerate(model.targets[:33]):
        for fname, coef, sd in zip(targ["features"], targ["coef"], targ["sd"]):
            if fname in pnames:
                A[j, pnames.index(fname)] -= float(coef) / float(sd)
    expected = (raw_sig["dp_m"] @ A.T) / model.scale[:33][None, :]
    assert ev["dp_m"].shape == (len(raw_sig["pipes"]), 33)
    assert np.allclose(ev["dp_m"], expected)
    assert not np.allclose(ev["dp_m"], raw_sig["dp_m"])  # space actually changed
    assert ev["pipes"] == raw_sig["pipes"] and ev["sensors"] == raw_sig["sensors"]
    with pytest.raises(ValueError):
        D.residual_space_signatures(model, raw_sig, list(reversed(pnames)))


def test_battledim_2019_keeps_run1_and_has_post_loc_fix_run2():
    path = REPO_ROOT / "data" / "processed" / "battledim_2019.json"
    if not path.exists():
        pytest.skip("battledim_2019.json not present")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "post_loc_fix_run2" not in payload:
        pytest.skip("post_loc_fix_run2 not generated yet")
    # run 1 rows preserved untouched (#208)
    run1 = [r for r in payload["rows"] if r["team"] == "HidroMetrik K2" and r["subset"] == "official_23"]
    assert len(run1) == 1
    assert run1[0]["score_eur"] == pytest.approx(217937.77, abs=0.02)
    assert run1[0]["events"] == 23 and run1[0]["tpr"] == pytest.approx(0.5217, abs=1e-4)
    run2 = payload["post_loc_fix_run2"]
    assert run2["meta"]["frozen_commit"] == "0457745"
    assert run2["meta"]["stage"] == "eval_2019"
    keys = {(r["team"], r["subset"]) for r in run2["rows"]}
    assert ("HidroMetrik K2", "official_23") in keys and ("HidroMetrik K2", "new_19") in keys
    assert ("HidroMetrik K2 (IF)", "official_23") in keys
    for r in run2["rows"]:
        assert set(r) >= {"team", "subset", "events", "tpr", "fp", "score_eur"}
