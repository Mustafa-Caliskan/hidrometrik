"""Tests for the official BattLeDIM scoring port (``src/ml/scoring.py``).

Semantics verified against the official KIOS reference report
``results_reports/test_team_report.txt`` (perfect detections of the 23 leaks of
2019 total 523 153.82 EUR) and the official ``D_Mat_L-TOWN.mat`` distance
matrix (785x785, pipes-only shortest paths).
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from src.ml import scoring
from src.ml.scoring import (
    Detection,
    Leak,
    benchmark_row,
    build_benchmark_dict,
    evaluate,
    evaluate_subset,
    load_detections,
    load_leaks_2019,
    score_one,
    step_from_iso,
    step_to_iso,
    subset_leaks,
    summarize_subset,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TOPO_NPZ = REPO_ROOT / "data" / "processed" / "ltown_topo_dist.npz"

# --- tiny synthetic network for unit tests ---------------------------------
PIPES = ["pA", "pB", "pC", "pD"]
DIST = np.array(
    [
        [0.0, 100.0, 400.0, 150.0],
        [100.0, 0.0, 350.0, 250.0],
        [400.0, 350.0, 0.0, 500.0],
        [150.0, 250.0, 500.0, 0.0],
    ],
    dtype=np.float64,
)


def make_leak(
    link: str,
    start: int,
    end: int,
    *,
    carryover: bool = False,
    rate: float = 6.0,
    n: int = 20,
) -> Leak:
    series = np.zeros(n, dtype=np.float64)
    series[start : end + 1] = rate
    return Leak(link_id=link, start_step=start, end_step=end, carryover=carryover, timeseries=series)


def raw_dir_or_skip() -> Path:
    env = os.environ.get("HIDROMETRIK_RAW_DIR")
    if not env:
        pytest.skip("HIDROMETRIK_RAW_DIR not set")
    p = Path(env)
    if not (p / "2019_Leakages.csv").exists():
        pytest.skip("2019_Leakages.csv not found under HIDROMETRIK_RAW_DIR")
    return p


# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------

def test_step_time_roundtrip():
    assert step_from_iso("2019-01-01T00:00:00") == 0
    assert step_from_iso("2019-01-15T23:00:00") == 4308
    assert step_to_iso(4308) == "2019-01-15T23:00:00"
    assert step_to_iso(0) == "2019-01-01T00:00:00"
    assert step_from_iso("2019-01-01 00:05") == 1


# ---------------------------------------------------------------------------
# score_one (scoring_function.m port)
# ---------------------------------------------------------------------------

def test_same_pipe_perfect_detection_score():
    leak = make_leak("pA", 5, 12, rate=6.0)
    out = score_one(leak, Detection("pA", 5), PIPES, DIST)
    assert out.success is True
    assert out.x_topo_m == 0.0
    # official MATLAB slice sum(timeSeries(td:end))/12 with td=5 → series[max(4,0):]
    assert out.water_saved_m3 == pytest.approx(8 * 6.0 / 12.0)
    assert out.euro_saved == pytest.approx(4.0 * 0.80)
    assert out.labour_cost_eur == 0.0
    assert out.score_eur == pytest.approx(4.0 * 0.80)


def test_water_saved_slice_includes_step_before_detection():
    leak = make_leak("pA", 5, 12, rate=6.0)
    # extra value on the step before the leak start (not physically meaningful,
    # only to pin the MATLAB off-by-one slice sum(series(td:end)))
    ts = leak.timeseries.copy()
    ts[4] = 10.0
    leak = Leak(leak.link_id, leak.start_step, leak.end_step, leak.carryover, ts)
    out5 = score_one(leak, Detection("pA", 5), PIPES, DIST)
    assert out5.water_saved_m3 == pytest.approx((10.0 + 8 * 6.0) / 12.0)
    out6 = score_one(leak, Detection("pA", 6), PIPES, DIST)
    assert out6.water_saved_m3 == pytest.approx((8 * 6.0) / 12.0)  # starts at index 5


def test_detection_at_step_zero_starts_at_index_zero():
    leak = make_leak("pA", 0, 3, carryover=True, rate=12.0)
    out = score_one(leak, Detection("pA", 0), PIPES, DIST)
    assert out.success is True
    assert out.water_saved_m3 == pytest.approx(4 * 12.0 / 12.0)


def test_distance_penalty_from_labour_cost():
    leak = make_leak("pA", 5, 12, rate=6.0)
    out = score_one(leak, Detection("pD", 6), PIPES, DIST)  # 150 m from pA
    assert out.success is True
    assert out.x_topo_m == 150.0
    expected = out.euro_saved - (150.0 / 300.0) * 500.0
    assert out.labour_cost_eur == pytest.approx(-250.0)
    assert out.score_eur == pytest.approx(expected)


def test_outside_300m_is_false_positive():
    leak = make_leak("pA", 5, 12)
    out = score_one(leak, Detection("pC", 6), PIPES, DIST)  # 400 m from pA
    assert out.success is False
    assert out.x_topo_m == 400.0
    assert out.score_eur == -500.0
    assert out.water_saved_m3 == 0.0


def test_detection_before_start_or_after_end_is_false_positive():
    leak = make_leak("pA", 5, 12)
    before = score_one(leak, Detection("pA", 4), PIPES, DIST)
    after = score_one(leak, Detection("pA", 13), PIPES, DIST)
    assert before.success is False and before.score_eur == -500.0
    assert after.success is False and after.score_eur == -500.0


def test_unknown_pipe_raises_keyerror():
    leak = make_leak("pA", 5, 12)
    with pytest.raises(KeyError):
        score_one(leak, Detection("pZZ", 6), PIPES, DIST)


# ---------------------------------------------------------------------------
# evaluate (Scoring_Algorithm.m port)
# ---------------------------------------------------------------------------

def test_repeat_detection_ignored_and_not_fp():
    leak = make_leak("pA", 5, 12)
    dets = [Detection("pA", 5), Detection("pA", 6)]
    res = evaluate(dets, [leak], PIPES, DIST)
    assert res["tp"] == 1
    assert res["fp"] == 0
    assert res["repeats_ignored"] == 1
    assert [e["status"] for e in res["detections"]] == ["tp", "repeat"]
    assert res["detections"][1]["score_eur"] == 0.0
    assert res["score_eur"] == pytest.approx(res["detections"][0]["score_eur"])


def test_sorting_aggregates_and_delay_median():
    new_leak = make_leak("pA", 5, 12, rate=6.0)
    old_leak = make_leak("pC", 0, 19, carryover=True, rate=12.0)
    dets = [Detection("pD", 6), Detection("pC", 1)]  # unsorted on purpose
    res = evaluate(dets, [new_leak, old_leak], PIPES, DIST)
    assert res["events"] == 2
    assert res["tp"] == 2 and res["fp"] == 0 and res["fn"] == 0
    assert res["tpr"] == 1.0
    # delays: pC carryover → None, pA from step 5 → 6 is 1 step = 5 min = 0.0833 h
    assert res["detections"][0]["matched_leak"] == "pC"
    assert res["detections"][0]["delay_h"] is None
    assert res["detections"][1]["matched_leak"] == "pA"
    assert res["detections"][1]["delay_h"] == pytest.approx(5.0 / 60.0, abs=1e-4)
    assert res["delay_h_median"] == pytest.approx(5.0 / 60.0, abs=1e-4)
    assert [e["pipe_id"] for e in res["detections"]] == ["pC", "pD"]
    expected_total = res["detections"][0]["score_eur"] + res["detections"][1]["score_eur"]
    assert res["score_eur"] == pytest.approx(expected_total, abs=0.02)


def test_fp_and_fn_counts():
    leak = make_leak("pA", 5, 12)
    res = evaluate([Detection("pC", 3)], [leak], PIPES, DIST)
    assert res["tp"] == 0 and res["fp"] == 1 and res["fn"] == 1
    assert res["tpr"] == 0.0
    assert res["score_eur"] == -500.0
    assert res["delay_h_median"] is None


def test_pre2019_detections_are_ignored():
    leak = make_leak("pA", 5, 12)
    res = evaluate([Detection("pA", -5), Detection("pA", 5)], [leak], PIPES, DIST)
    assert res["ignored_pre2019"] == 1
    assert res["tp"] == 1 and res["fp"] == 0


def test_closest_successful_leak_is_chosen():
    # two active leaks both within 300 m of the detection pipe pB: pA (100 m), pD (250 m)
    l_a = make_leak("pA", 5, 12)
    l_d = make_leak("pD", 0, 19, carryover=True)
    res = evaluate([Detection("pB", 6)], [l_a, l_d], PIPES, DIST)
    assert res["tp"] == 1
    assert res["detections"][0]["matched_leak"] == "pA"
    assert res["detections"][0]["x_topo_m"] == 100.0


def test_subset_leaks_new19_excludes_carryover():
    leaks = [make_leak("pA", 5, 12), make_leak("pC", 0, 19, carryover=True)]
    assert len(subset_leaks(leaks, scoring.SUBSET_OFFICIAL)) == 2
    new = subset_leaks(leaks, scoring.SUBSET_NEW)
    assert [lk.link_id for lk in new] == ["pA"]
    with pytest.raises(ValueError):
        subset_leaks(leaks, "bogus")


def test_summarize_new19_does_not_penalize_carryover_matches():
    l_new = make_leak("pA", 5, 12, rate=6.0)
    l_old = make_leak("pC", 0, 19, carryover=True, rate=12.0)
    dets = [Detection("pC", 1), Detection("pA", 5)]
    full = evaluate(dets, [l_new, l_old], PIPES, DIST)
    assert full["tp"] == 2 and full["fp"] == 0
    new_ev = summarize_subset(full, [l_new, l_old], scoring.SUBSET_NEW)
    assert new_ev["events"] == 1
    assert new_ev["tp"] == 1 and new_ev["fn"] == 0 and new_ev["fp"] == 0
    assert new_ev["tpr"] == 1.0
    assert new_ev["score_eur"] == pytest.approx(full["detections"][1]["score_eur"])
    # official subset is returned unchanged
    assert summarize_subset(full, [l_new, l_old], scoring.SUBSET_OFFICIAL) is full
    # evaluate_subset convenience wrapper (re-runs the official evaluation)
    wrapped = evaluate_subset(dets, [l_new, l_old], PIPES, DIST, subset=scoring.SUBSET_NEW)
    assert wrapped["tp"] == 1 and wrapped["score_eur"] == pytest.approx(new_ev["score_eur"])


def test_new19_summary_keeps_real_fp_penalty():
    l_new = make_leak("pA", 5, 12, rate=6.0)
    l_old = make_leak("pC", 0, 19, carryover=True, rate=12.0)
    dets = [Detection("pC", 1), Detection("pA", 5), Detection("pB", 2)]  # pB at step2: pC is 350 m → FP
    full = evaluate(dets, [l_new, l_old], PIPES, DIST)
    assert full["fp"] == 1
    new_ev = summarize_subset(full, [l_new, l_old], scoring.SUBSET_NEW)
    assert new_ev["fp"] == 1
    assert new_ev["score_eur"] == pytest.approx(full["detections"][2]["score_eur"] - 500.0)


# ---------------------------------------------------------------------------
# Detections & benchmark JSON helpers
# ---------------------------------------------------------------------------

def test_load_detections_from_pairs_and_file(tmp_path):
    dets = load_detections([("pA", 5), ("pB", "2019-01-15T23:00:00")])
    assert dets == [Detection("pA", 5), Detection("pB", 4308)]

    f = tmp_path / "results.txt"
    f.write_text("# linkID, startTime\np523, 2019-01-15 23:00\n\np827, 2019-01-24 18:30\n", encoding="utf-8")
    dets_file = load_detections(f)
    assert [(d.pipe_id, d.step) for d in dets_file] == [("p523", 4308), ("p827", 6846)]


def test_benchmark_dict_structure_and_order():
    leak = make_leak("pA", 5, 12)
    res = evaluate([Detection("pA", 5)], [leak], PIPES, DIST, team="HidroMetrik K2")
    payload = build_benchmark_dict(res, [leak], frozen_commit="abc1234")
    assert list(payload.keys()) == ["meta", "rows", "footnote"]
    assert list(payload["meta"].keys())[0] == "schema"
    assert payload["meta"]["schema"] == "benchmark/v1"
    assert payload["meta"]["stage"] == "eval_2019"
    assert payload["meta"]["frozen_commit"] == "abc1234"
    rows = payload["rows"]
    teams = [r["team"] for r in rows]
    assert teams[:2] == ["Tongji", "Under Pressure"]
    assert teams[2:] == ["HidroMetrik K2", "HidroMetrik K2"]
    assert [r["subset"] for r in rows[2:]] == ["official_23", "new_19"]
    for r in rows:
        for key in ("team", "subset", "events", "tpr", "fp", "delay_h_median", "hit_300m",
                    "score_eur", "uses_calibrated_model", "source"):
            assert key in r
    assert rows[2]["score_eur"] == res["score_eur"]
    assert "kalibre hidrolik model" in payload["footnote"]
    row = benchmark_row(res)
    assert row["uses_calibrated_model"] is False


# ---------------------------------------------------------------------------
# Raw-data integration tests (skipped when HIDROMETRIK_RAW_DIR is absent)
# ---------------------------------------------------------------------------

def test_load_leaks_2019_raw_counts_and_carryover():
    raw = raw_dir_or_skip()
    leaks = load_leaks_2019(raw / "2019_Leakages.csv")
    assert len(leaks) == 23
    assert {lk.link_id for lk in leaks if lk.carryover} == {"p257", "p427", "p654", "p810"}
    assert sum(1 for lk in leaks if not lk.carryover) == 19
    assert all(lk.n_steps == 105120 for lk in leaks)
    # carry-over leaks are active on row 0 and never stop in 2019
    for lk in leaks:
        if lk.carryover:
            assert lk.start_step == 0 and lk.end_step == 105119


def test_load_leaks_2019_blocked_outside_eval_stage():
    raw = raw_dir_or_skip()
    with pytest.raises(PermissionError):
        load_leaks_2019(raw / "2019_Leakages.csv", stage="train")


def test_official_perfect_score_reproduction():
    """Perfect detections at each leak start must reproduce 523 153.82 EUR."""
    raw = raw_dir_or_skip()
    if not TOPO_NPZ.exists():
        pytest.skip("ltown_topo_dist.npz not built (run python -m src.ml.ltown_topology)")
    from src.ml.ltown_topology import load_topo_dist

    pipe_ids, dist = load_topo_dist(TOPO_NPZ)
    leaks = load_leaks_2019(raw / "2019_Leakages.csv")
    # official test_team_report detects the 4 carry-over leaks at 00:05 (step 1)
    dets = [Detection(lk.link_id, 1 if lk.carryover else lk.start_step) for lk in leaks]
    res = evaluate(dets, leaks, pipe_ids, dist)
    assert res["tp"] == 23 and res["fp"] == 0 and res["fn"] == 0
    assert res["tpr"] == 1.0
    assert res["score_eur"] == pytest.approx(523153.82, abs=0.02)
    assert res["delay_h_median"] == 0.0
    # per-event reference scores from test_team_report.txt
    per_event = {e["matched_leak"]: e["score_eur"] for e in res["detections"]}
    assert per_event["p257"] == pytest.approx(47071.6787, abs=0.01)
    assert per_event["p879"] == pytest.approx(2901.1147, abs=0.01)
    assert per_event["p331"] == pytest.approx(51752.7173, abs=0.01)
    # new-19 subset row derived from the same run
    new19 = summarize_subset(res, leaks, scoring.SUBSET_NEW)
    assert new19["tp"] == 19 and new19["fp"] == 0 and new19["tpr"] == 1.0
    assert new19["score_eur"] == pytest.approx(355471.95, abs=0.05)
