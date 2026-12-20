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
