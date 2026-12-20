"""K3 yerlesim testleri; ham veri ve uzun simulasyon gerektirmez."""
import json
from pathlib import Path

import numpy as np
import pytest

from src.osp.placement import coverage, hybrid, match, whitener

OUT = Path(__file__).resolve().parents[1] / "data" / "processed"


def test_coverage_picks_complementary_sensors():
    S = np.array([[9, 9, 0], [9, 9, 0], [9, 0, 0], [0, 0, 9.0]])
    assert coverage(S, 2) == [0, 2]


def test_hybrid_prefers_sensor_that_separates():
    # 0 ve 1 butun borulari ayni gorur; 2 borulari ayirir
    S = np.array([[5, 5, 5], [5, 5, 0], [5, 5, 5], [5, 5, 0.0]])
    far = ~np.eye(4, dtype=bool)
    assert hybrid(S, far, 1, fixed=S[:, [0]]) == [2]
    chosen = hybrid(S, far, 3)
    assert len(set(chosen)) == 3


def test_match_finds_pipe_regardless_of_leak_size():
    r = np.random.default_rng(0)
    sig = np.abs(r.normal(0, 1, (20, 5)))
    W = whitener(np.diag([1, 2, 3, 4, 5.0]))
    for scale in (0.5, 1, 4):
        assert (match(sig * scale, sig, W).argmax(1) == np.arange(20)).all()


def test_match_treats_pressure_rise_as_not_a_leak():
    sig = np.ones((3, 4))
    assert (match(-sig, sig, np.eye(4)) < 0).all()


def test_plan_covariance_matches_simulated_observations():
    from src.osp.exp_b import observe, plan_cov
    r = np.random.default_rng(0)
    days = r.normal(0, 0.03, (3000, 6)) @ (np.eye(6) + 0.3)
    weekly, biases = [[0, 1, 2], [0, 1, 4]], [[0.02, 0.02, 0.05]] * 2
    x = observe(r, days, 0.02, weekly, biases, 40000)
    expected = plan_cov(np.cov(days, rowvar=False), 0.02, weekly, biases)
    assert np.allclose(np.cov(x, rowvar=False), expected, atol=1.5e-4)


@pytest.mark.parametrize("name", ["osp_exp_a.json", "osp_exp_b.json", "demo_steps.json"])
def test_outputs_follow_contract(name):
    path = OUT / name
    if not path.exists():
        pytest.skip(f"{name} henuz uretilmedi")
    data = json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda c: pytest.fail(f"gecersiz sayi {c}"))
    assert next(iter(data)) == "meta"
    assert data["meta"]["data_kind"] == "simulation" and data["meta"]["stage"] == "osp"
    for run in data.get("runs", []):
        assert 0 <= run["isolate_300m_rate"] <= run["detect_rate"] <= 1
        assert (run["random_band"] is not None) == (run["mode"] == "random")


def test_moved_meter_loses_its_first_day():
    from src.osp.exp_b import DAYS, active_days
    assert [list(x) for x in active_days([[0, 1], [0, 2], [0, 2]])] == [[DAYS, DAYS], [DAYS, DAYS - 1], [DAYS, DAYS]]


def test_follow_up_picks_node_that_separates_suspects():
    from src.osp.exp_b import pick_separating
    S = np.array([[4, 4, 0], [4, 0, 4], [4, 4, 4.0]])
    far = ~np.eye(3, dtype=bool)
    C = np.ones((3, 3)) * 16.0
    assert 0 not in pick_separating(S, far, C, 2)


def test_live_simulation_is_repeatable_and_valid_json():
    from src.osp.live import simulate
    a = simulate("p12", 6.0, "fixed8", seed=3)
    assert a == simulate("p12", 6.0, "fixed8", seed=3)
    json.dumps(a, allow_nan=False)
    assert a["pipe_id"] == "p12" and len(a["signal"]) == 28 and len(a["sensors"]) == 8
    assert a["detected"] and a["signal"][a["alarm_day"] - 1] > 1 and max(a["signal"][: a["alarm_day"] - 1], default=0) <= 1
    for step in a["follow_up"]:
        assert step["day"] > a["alarm_day"] and len(step["sensors"]) == 8 and len(step["moved_to"]) == 3


def test_live_simulation_reports_missed_leak():
    from src.osp.live import simulate
    a = simulate("p110", 3.0, "random8", seed=2)
    assert not a["detected"] and a["location"] is None and not a["hit_300m"] and a["follow_up"] == []


def test_live_simulation_matches_experiment_b():
    from src.osp.live import _data, simulate
    runs = [simulate(p, seed=k) for k, p in enumerate(_data()["pipes"][::9])]
    avg = runs[0]["average_over_all_pipes"]
    assert abs(np.mean([r["detected"] for r in runs]) - avg["detect_rate"]) < 0.08
    assert abs(np.mean([r["expected"]["isolate_300m_rate"] for r in runs]) - avg["isolate_300m_rate_at_alarm"]) < 0.1


def test_live_simulation_meter_reach_matches_placement_coverage():
    from src.osp.live import _data, simulate
    from src.osp.placement import DETECT_Z
    a = simulate("p12", 6.0, "fixed8", seed=3)
    reach, c = a["reach"], _data()
    assert reach["pipe_ids"] == c["pipes"] and len(reach["meter"]) == len(reach["level"]) == len(c["pipes"])
    assert set(reach["meter"]) <= set(range(8)) and set(reach["level"]) <= {0, 1, 2}
    idx = [c["nodes"].index(n) for n in a["sensors"]]
    z = np.abs(c["d"]["test"][1][:, idx]) / c["den_fixed"][idx]
    assert reach["level"] == np.where(z.max(1) > DETECT_Z, 2, np.where(z.max(1) > 1, 1, 0)).tolist()
    for step in a["follow_up"]:
        assert len(step["reach"]["meter"]) == len(c["pipes"])


def test_live_simulation_zone_lists_pipes_within_300m_of_top_pipe():
    from src.osp.live import _data, simulate
    a, c = simulate("p12", 6.0, "fixed8", seed=3), _data()
    for loc in [a["location"]] + [f["location"] for f in a["follow_up"]]:
        top = c["pipes"].index(loc["pipe_ids"][0])
        zone = loc["zone_pipe_ids"]
        assert loc["pipe_ids"][0] in zone
        assert all(c["dist"][top, c["pipes"].index(p)] <= 300 for p in zone)
        assert len(zone) == int((c["dist"][top] <= 300).sum())


def test_live_simulation_reports_distance_of_every_pipe_to_the_leak():
    from src.osp.live import _data, simulate
    a, c = simulate("p12", 6.0, "fixed8", seed=3), _data()
    d = a["pipe_dist_m"]
    assert len(d) == len(c["pipes"]) and d[c["pipes"].index("p12")] == 0
    if a["location"]:
        top = c["pipes"].index(a["location"]["pipe_ids"][0])
        assert d[top] == a["distance_to_leak_m"]
