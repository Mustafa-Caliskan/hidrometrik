import numpy as np
import pandas as pd
import pytest

from src.ml import lorawan_sim as L


def test_time_on_air_matches_reference_values():
    # Semtech calculator, 125 kHz, CR 4/5, 8 preamble, CRC on, 15 B PHY payload
    assert L.time_on_air_s(15, 7) * 1000 == pytest.approx(46.3, abs=0.1)
    assert L.time_on_air_s(15, 12) * 1000 == pytest.approx(1155.1, abs=0.1)
    assert L.time_on_air_s(30, 12) > L.time_on_air_s(15, 12)


def test_radio_budget_batching_and_limits():
    single = L.radio_budget(5, "single", 12)
    batched = L.radio_budget(5, "batched", 12)
    assert single["readings_per_packet"] == 1 and batched["readings_per_packet"] == 12
    assert batched["app_payload_b"] == 12 * 2 + 4 and batched["fits_payload"]
    assert batched["airtime_s_per_day"] < single["airtime_s_per_day"]
    assert single["duty_cycle_ok"] and not single["ttn_fair_use_ok"]
    assert L.radio_budget(15, "single", 7)["ttn_fair_use_ok"]


@pytest.mark.parametrize("model", ["random", "burst"])
def test_loss_mask_rate(model):
    mask = L.loss_mask(200_000, model, 0.1, np.random.default_rng(0))
    assert mask.mean() == pytest.approx(0.1, abs=0.01)


def test_burst_losses_are_longer_than_random():
    def mean_run(mask):
        runs, cur = [], 0
        for x in mask:
            if x:
                cur += 1
            elif cur:
                runs.append(cur); cur = 0
        return np.mean(runs)
    rng = np.random.default_rng(1)
    assert mean_run(L.loss_mask(50_000, "burst", 0.1, rng)) > 2 * mean_run(L.loss_mask(50_000, "random", 0.1, rng))


def test_no_loss_model():
    assert not L.loss_mask(10, "none", 0.5, np.random.default_rng(0)).any()
    with pytest.raises(ValueError):
        L.loss_mask(10, "bogus", 0.1, np.random.default_rng(0))


def series(hours=2):
    ts = pd.date_range("2018-01-01", periods=hours * 12, freq="5min")
    return pd.Series(np.arange(len(ts), dtype=float), index=ts)


def test_transmit_resample_mean_and_delay():
    out = L.transmit(series(), 15, "none", 0.0, "single", np.random.default_rng(0))
    assert len(out) == 8
    assert out.value.iloc[0] == pytest.approx(1.0)          # mean of 0,1,2
    assert (out.delay_min == 15).all()


def test_batched_packet_loss_drops_whole_batch():
    out = L.transmit(series(4), 5, "random", 0.5, "batched", np.random.default_rng(3))
    packet = np.arange(len(out)) // 12
    lost_per_packet = out.value.isna().groupby(packet).agg(["all", "any"])
    assert (lost_per_packet["all"] == lost_per_packet["any"]).all()
    assert out.value.isna().any()
    kept = out.dropna()
    assert kept.delay_min.max() == 60 and kept.delay_min.min() == 5


def test_run_without_detector_leaves_metrics_null():
    ts = pd.date_range("2018-01-01", periods=288, freq="5min")
    sensors = pd.DataFrame({"timestamp": np.tile(ts, 2), "sensor_id": np.repeat(["n1", "n2"], 288), "value": 1.0})
    grid = [L.Scenario(5, "none", 0.0, "single"), L.Scenario(15, "random", 0.2, "batched")]
    rows = L.run(sensors, grid=grid)
    assert rows[0]["delivered_share"] == 1.0 and rows[0]["tpr"] is None
    assert 0.6 < rows[1]["delivered_share"] < 0.95


def test_run_passes_delivered_data_to_detector():
    ts = pd.date_range("2018-01-01", periods=288, freq="5min")
    sensors = pd.DataFrame({"timestamp": ts, "sensor_id": "n1", "value": 1.0})
    seen = {}
    def detector(df):
        seen["cols"] = set(df.columns)
        return {"tpr": 0.5, "delay_h_median": 3.0, "fp": 1}
    row = L.run(sensors, detector=detector, grid=[L.Scenario(30, "none", 0.0, "single")])[0]
    assert {"timestamp", "sensor_id", "value", "arrival"} <= seen["cols"]
    assert (row["tpr"], row["delay_h_median"], row["fp"]) == (0.5, 3.0, 1)


def test_build_matches_contract():
    data = L.build(n_sensors=2, days=1)
    assert next(iter(data)) == "meta" and data["meta"]["data_kind"] == "simulation"
    row = data["rows"][0]
    assert {"interval_min", "loss_model", "loss_rate", "packing", "tpr", "delay_h_median", "fp"} <= set(row)
    assert {r["interval_min"] for r in data["rows"]} == {5, 15, 30}
    assert {r["loss_model"] for r in data["rows"]} == {"none", "random", "burst"}


def fake_detector(df):
    """Stand-in for src.ml.detect: share of delivered readings as 'tpr'."""
    return {"tpr": round(float(df.value.notna().mean()), 4), "delay_h_median": 1.0, "fp": 0}


def write_sensors(path, year=2018):
    ts = pd.date_range(f"{year}-01-01", periods=288, freq="5min")
    df = pd.DataFrame({
        "timestamp": np.tile(ts, 3),
        "sensor_id": np.repeat(["n1", "n4", "n31"], len(ts)),
        "kind": np.repeat(["pressure", "pressure", "flow"], len(ts)),
        "value": 50.0,
        "valid": 1,
    })
    df.loc[5, "valid"] = 0
    df.to_csv(path, index=False)
    return path


def test_load_sensors_filters_kind_and_invalid(tmp_path):
    df = L.load_sensors(write_sensors(tmp_path / "sensors_2018.csv.gz"))
    assert set(df.sensor_id) == {"n1", "n4"}
    assert df.value.isna().sum() == 1


def test_load_sensors_rejects_2019(tmp_path):
    with pytest.raises(PermissionError):
        L.load_sensors(write_sensors(tmp_path / "sensors_2019.csv.gz", year=2019))


def test_load_sensors_blocks_forbidden_file(tmp_path):
    with pytest.raises(PermissionError):
        L.load_sensors(tmp_path / "2019_Leakages.csv")


def test_load_detector_spec():
    f = L.load_detector("tests.test_lorawan:fake_detector")
    assert f.__name__ == "fake_detector" and f(pd.DataFrame({"value": [1.0, None]}))["tpr"] == 0.5
    with pytest.raises(ValueError):
        L.load_detector("no_colon")


def test_cli_end_to_end(tmp_path):
    import json
    sensors = write_sensors(tmp_path / "sensors_2018.csv.gz")
    out = L.main(["--sensors", str(sensors), "--detector", "tests.test_lorawan:fake_detector",
                  "--out", str(tmp_path / "lorawan.json")])
    data = json.loads(out.read_text(encoding="utf-8"))
    assert next(iter(data)) == "meta"
    assert data["meta"]["stage"] == "train" and "sensors_2018.csv.gz" in data["meta"]["source"]
    assert data["meta"]["generated_at"] and "git_commit" in data["meta"]
    none_row = next(r for r in data["rows"] if r["loss_model"] == "none" and r["interval_min"] == 5
                    and r["packing"] == "single")
    assert none_row["tpr"] == pytest.approx(575 / 576, abs=1e-4)   # 2 pressure sensors, 1 invalid
    assert all(r["fp"] == 0 for r in data["rows"])


def test_cli_detector_requires_sensors(tmp_path):
    with pytest.raises(SystemExit):
        L.main(["--detector", "tests.test_lorawan:fake_detector", "--out", str(tmp_path / "x.json")])
