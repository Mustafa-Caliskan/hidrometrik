"""Official BattLeDIM 2020 scoring port — HidroMetrik K2/K3 evaluation.

Faithful Python port of the official KIOS scoring code:
  * ``Scoring Algorithm/Scoring_Algorithm.m``
  * ``Scoring Algorithm/functions/scoring_function.m``

Rules replicated exactly (verified against the official reference report
``results_reports/test_team_report.txt``; perfect detections of the 23 leaks of
2019 sum to ``523 153.82 EUR`` to the cent):

  * Parameters: ``xmax = 300 m`` (pipe-centre topological distance, see
    :mod:`src.ml.ltown_topology`), ``costWater = 0.80 EUR/m3``,
    ``costCrew = 500 EUR``.
  * A detection is ``(pipe_id, step)`` where ``step`` counts 5-minute steps
    since ``2019-01-01 00:00`` (0-based, like MATLAB ``time2steps``).
  * Time-space window: ``td >= t0 and td <= tend and x <= xmax`` → TP.
    Water saved from the official MATLAB slice ``sum(timeSeries(td:end))/12``:
    with 0-based numpy indexing that is ``series[max(td-1, 0):]`` (one step
    before the detection step is included, matching ``test_team_report``).
    ``score = water_saved * 0.80 - (x / 300) * 500``.
  * Outside the window: ``score = -500``, counted as one false positive.
  * A detection that only matches an already-detected leak is a *repeat*:
    ignored (``score = 0``, NOT a false positive) — same as MATLAB.
  * Detections with ``step < 0`` (before 2019) are ignored.
  * ``TPR = TP / len(leaks)``; ``Accuracy`` is never reported.

The 2019 test file ``2019_Leakages.csv`` may only be loaded with
``stage="eval_2019"`` (see :mod:`src.ml.guards`); ``2018_Leakages.csv`` is
never read here.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd

from src.ml.guards import assert_allowed_path
from src.ml.ltown_topology import data_dir, generated_at, git_commit, load_topo_dist

# --- Official scoring parameters (Scoring_Algorithm.m) ----------------------
SP_XMAX = 300.0  # metres, pipe-centre topological distance
SP_COST_WATER = 0.80  # EUR per m3
SP_COST_CREW = 500.0  # EUR per assignment

STEP_MINUTES = 5
STEPS_PER_HOUR = 12  # 60 / 5
EVAL_T0 = datetime(2019, 1, 1, 0, 0, 0)
STEPS_PER_YEAR = 105120  # 365 * 288

# Leaks that started in 2018 and were still active on 2019-01-01 (#34, #131).
CARRYOVER_2019 = ("p257", "p427", "p654", "p810")

SUBSET_OFFICIAL = "official_23"
SUBSET_NEW = "new_19"

#: Official 2020 competition rows (battledim.ucy.ac.cy/?page_id=270 and
#: Vrachimis et al. 2022, Table 4 / DOI 10.1061/(ASCE)WR.1943-5452.0001601).
REFERENCE_ROWS: tuple[dict[str, Any], ...] = (
    {
        "team": "Tongji",
        "subset": SUBSET_OFFICIAL,
        "events": 23,
        "tpr": 0.5652,
        "fp": 3,
        "delay_h_median": None,
        "hit_300m": None,
        "score_eur": 264873,
        "uses_calibrated_model": True,
        "source": "Vrachimis 2022, Tablo 4; battledim.ucy.ac.cy sonuç tablosu",
    },
    {
        "team": "Under Pressure",
        "subset": SUBSET_OFFICIAL,
        "events": 23,
        "tpr": 0.6522,
        "fp": 4,
        "delay_h_median": None,
        "hit_300m": None,
        "score_eur": 260562,
        "uses_calibrated_model": True,
        "source": "Vrachimis 2022, Tablo 4; battledim.ucy.ac.cy sonuç tablosu",
    },
)

BENCHMARK_FOOTNOTE = (
    "Kazananlar kalibre hidrolik model kullandı; K2 yalnız veriyle çalışır. "
    "hit_300m = 300 m topolojik pencere içinde yakalanan olay oranı (resmi skorda TP şartı olduğu için TPR'a eşittir). "
    "Gecikme ortancası yalnız 2019'da başlayan olaylar içindir; 4 devreden sızıntıda başlangıç 1 Ocak 2019 kabul edilir."
)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Leak:
    """One leakage event active during 2019 (from ``2019_Leakages.csv``)."""

    link_id: str
    start_step: int  # 0 for carry-over leaks (already active on 2019-01-01 00:00)
    end_step: int  # last step with positive leak flow
    carryover: bool
    timeseries: np.ndarray  # m3/h per 5-minute step (length 105120)

    @property
    def n_steps(self) -> int:
        return int(self.timeseries.shape[0])


@dataclass(frozen=True)
class Detection:
    """A submitted detection: pipe ID and 5-minute step since 2019-01-01 00:00."""

    pipe_id: str
    step: int


@dataclass(frozen=True)
class DetectionOutcome:
    score_eur: float
    success: bool
    x_topo_m: float
    water_saved_m3: float
    euro_saved: float
    labour_cost_eur: float


# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------

def step_to_iso(step: int) -> str:
    """0-based 2019 step → ISO 8601 string without timezone (CONTRACTS.md §2)."""
    ts = EVAL_T0 + timedelta(minutes=STEP_MINUTES * int(step))
    return ts.strftime("%Y-%m-%dT%H:%M:%S")


def step_from_iso(ts: str | datetime) -> int:
    """ISO 8601 / datetime → 0-based step since 2019-01-01 00:00."""
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts.strip().replace(" ", "T")[:19])
    if isinstance(ts, pd.Timestamp):
        ts = ts.to_pydatetime()
    return int(round((ts - EVAL_T0).total_seconds() / (STEP_MINUTES * 60)))


# ---------------------------------------------------------------------------
# Loading 2019 leaks (eval_2019 only; guarded)
# ---------------------------------------------------------------------------

def load_leaks_2019(
    csv_path: str | Path,
    stage: str = "eval_2019",
) -> list[Leak]:
    """Load the 23 leaks active in 2019 from ``2019_Leakages.csv``.

    ``stage`` must be ``"eval_2019"``; the guards module blocks this file in
    every other stage. Start/end steps are derived from the positive flow
    intervals of each link column; ``carryover`` is ``series[0] > 0``.
    """
    path = assert_allowed_path(csv_path, stage=stage)
    df = pd.read_csv(path, sep=";", decimal=",", index_col=0)
    df.index = pd.to_datetime(df.index)
    expected_end = datetime(2019, 12, 31, 23, 55)
    if len(df) != STEPS_PER_YEAR or df.index[0] != datetime(2019, 1, 1, 0, 0) or df.index[-1] != expected_end:
        raise ValueError(
            f"2019_Leakages.csv expected {STEPS_PER_YEAR} rows 2019-01-01 00:00..2019-12-31 23:55, got {len(df)}"
        )

    leaks: list[Leak] = []
    for col in df.columns:
        series = df[col].to_numpy(dtype=np.float64)
        positive = np.flatnonzero(series > 0.0)
        if positive.size == 0:
            continue
        carryover = bool(series[0] > 0.0)
        start_step = 0 if carryover else int(positive[0])
        end_step = int(positive[-1])
        leaks.append(
            Leak(
                link_id=str(col).strip(),
                start_step=start_step,
                end_step=end_step,
                carryover=carryover,
                timeseries=series,
            )
        )
    return leaks


def subset_leaks(leaks: Sequence[Leak], subset: str = SUBSET_OFFICIAL) -> list[Leak]:
    """Return the official 23-leak set or the 19 new-2019 leak set."""
    if subset == SUBSET_OFFICIAL:
        return list(leaks)
    if subset == SUBSET_NEW:
        return [lk for lk in leaks if not lk.carryover]
    raise ValueError(f"unknown subset: {subset!r} (use {SUBSET_OFFICIAL!r} or {SUBSET_NEW!r})")


def load_detections(
    pairs: Iterable[tuple[str, int | str | datetime]] | str | Path,
) -> list[Detection]:
    """Build detections from ``(pipe_id, step|iso)`` pairs or a results file.

    A results file follows the BattLeDIM template: lines ``pipe_id, startTime``
    (``#`` comments and empty lines ignored).
    """
    if isinstance(pairs, (str, Path)):
        out: list[Detection] = []
        for raw in Path(pairs).read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            pipe_id, ts = [x.strip() for x in line.split(",", 1)]
            out.append(Detection(pipe_item(pipe_id), step_from_iso(ts)))
        return out
    out = []
    for pipe_id, when in pairs:
        step = when if isinstance(when, int) else step_from_iso(when)
        out.append(Detection(pipe_item(pipe_id), int(step)))
    return out


def pipe_item(pipe_id: str) -> str:
    return str(pipe_id).strip()


# ---------------------------------------------------------------------------
# Core scoring function (port of scoring_function.m)
# ---------------------------------------------------------------------------

def _pipe_index(pipe_ids: Sequence[str]) -> dict[str, int]:
    return {str(pid): i for i, pid in enumerate(pipe_ids)}


def x_topo(leak_pipe: str, det_pipe: str, pipe_ids: Sequence[str], topo_dist: np.ndarray) -> float:
    """Pipe-centre topological distance ``x`` in metres (0 if same pipe)."""
    if leak_pipe == det_pipe:
        return 0.0
    index = _pipe_index(pipe_ids)
    if leak_pipe not in index:
        raise KeyError(f"leak pipe {leak_pipe!r} not in pipe_ids")
    if det_pipe not in index:
        raise KeyError(f"detection pipe {det_pipe!r} not in pipe_ids")
    return float(topo_dist[index[leak_pipe], index[det_pipe]])


def score_one(
    leak: Leak,
    det: Detection,
    pipe_ids: Sequence[str],
    topo_dist: np.ndarray,
) -> DetectionOutcome:
    """Port of ``scoring_function.m`` for one (leak, detection) pair."""
    x = x_topo(leak.link_id, det.pipe_id, pipe_ids, topo_dist)
    td = int(det.step)
    inside_space = bool(math.isfinite(x) and x <= SP_XMAX)
    inside_time = leak.start_step <= td <= leak.end_step

    if inside_time and inside_space:
        # MATLAB: if td==0; td=1; end; sum(timeSeries(td:end))/12
        # (1-based row td → 0-based index td-1; td==0 maps to index 0)
        start_idx = max(td - 1, 0)
        water_saved = float(leak.timeseries[start_idx:].sum() / STEPS_PER_HOUR)
        euro_saved = water_saved * SP_COST_WATER
        labour_cost = -(x / SP_XMAX) * SP_COST_CREW
        return DetectionOutcome(
            score_eur=float(euro_saved + labour_cost),
            success=True,
            x_topo_m=x,
            water_saved_m3=water_saved,
            euro_saved=float(euro_saved),
            labour_cost_eur=float(labour_cost),
        )

    return DetectionOutcome(
        score_eur=-SP_COST_CREW,
        success=False,
        x_topo_m=x,
        water_saved_m3=0.0,
        euro_saved=0.0,
        labour_cost_eur=0.0,
    )


# ---------------------------------------------------------------------------
# Team evaluation (port of Scoring_Algorithm.m)
# ---------------------------------------------------------------------------

def evaluate(
    detections: Sequence[Detection],
    leaks: Sequence[Leak],
    pipe_ids: Sequence[str],
    topo_dist: np.ndarray,
    *,
    team: str = "HidroMetrik",
    subset: str = SUBSET_OFFICIAL,
) -> dict[str, Any]:
    """Score a list of detections against a leak set (MATLAB algorithm).

    Returns a dict with aggregates (``tp``, ``fp``, ``fn``, ``tpr``,
    ``score_eur``, ``delay_h_median``, ``hit_300m``, ...) and a per-detection
    ``detections`` log.
    """
    leaks = list(leaks)
    # 1) ignore detections before 2019 (MATLAB: dettimes < 0 removed)
    valid = [d for d in detections if int(d.step) >= 0]
    ignored_pre2019 = len(detections) - len(valid)
    # 2) chronological order (stable)
    ordered = sorted(valid, key=lambda d: int(d.step))

    detected_indices: list[int] = []
    log: list[dict[str, Any]] = []
    score_total = 0.0
    fp = 0
    repeats = 0

    for i, det in enumerate(ordered):
        outcomes = [score_one(lk, det, pipe_ids, topo_dist) for lk in leaks]
        success_idx = [j for j, o in enumerate(outcomes) if o.success]
        entry: dict[str, Any] = {
            "index": i,
            "pipe_id": det.pipe_id,
            "step": int(det.step),
            "start": step_to_iso(det.step),
            "matched_leak": None,
            "status": None,
            "x_topo_m": None,
            "delay_steps": None,
            "delay_h": None,
            "score_eur": 0.0,
            "water_saved_m3": 0.0,
        }
        if success_idx:
            non_repeated = [j for j in success_idx if j not in detected_indices]
            if not non_repeated:
                # repeat detection of an already-detected leak: score 0, not FP
                repeats += 1
                entry["status"] = "repeat"
                log.append(entry)
                continue
            # closest successful non-repeated leak (min x; ties → lowest index)
            best = min(non_repeated, key=lambda j: (outcomes[j].x_topo_m, j))
            outcome = outcomes[best]
            detected_indices.append(best)
            lk = leaks[best]
            delay_steps = int(det.step) - lk.start_step
            delay_h = delay_steps * STEP_MINUTES / 60.0 if not lk.carryover else None
            score_total += outcome.score_eur
            entry.update(
                {
                    "matched_leak": lk.link_id,
                    "status": "tp",
                    "x_topo_m": round(outcome.x_topo_m, 4),
                    "delay_steps": delay_steps,
                    "delay_h": None if delay_h is None else round(delay_h, 4),
                    "score_eur": round(outcome.score_eur, 4),
                    "water_saved_m3": round(outcome.water_saved_m3, 4),
                }
            )
            log.append(entry)
        else:
            fp += 1
            score_total += -SP_COST_CREW
            entry["status"] = "fp"
            entry["score_eur"] = -SP_COST_CREW
            # distance to the closest leak (diagnostic only)
            finite_x = [o.x_topo_m for o in outcomes if math.isfinite(o.x_topo_m)]
            entry["x_topo_m"] = round(min(finite_x), 4) if finite_x else None
            log.append(entry)

    tp = len(detected_indices)
    n_events = len(leaks)
    fn = n_events - tp
    tpr = (tp / n_events) if n_events else 0.0
    delays = [e["delay_h"] for e in log if e["status"] == "tp" and e["delay_h"] is not None]
    delay_h_median = float(np.median(delays)) if delays else None

    return {
        "team": team,
        "subset": subset,
        "events": n_events,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "repeats_ignored": repeats,
        "ignored_pre2019": ignored_pre2019,
        "tpr": round(float(tpr), 4),
        "hit_300m": round(float(tpr), 4),
        "delay_h_median": None if delay_h_median is None else round(delay_h_median, 4),
        "score_eur": round(float(score_total), 2),
        "detections": log,
    }


def summarize_subset(
    evaluation: dict[str, Any],
    all_leaks: Sequence[Leak],
    subset: str = SUBSET_OFFICIAL,
) -> dict[str, Any]:
    """Break an official 23-leak run down by leak subset (same run, no re-run).

    * ``official_23`` → the evaluation unchanged.
    * ``new_19`` → TPR over the 19 leaks that *started* in 2019; score and delay
      are aggregated only over detections matched to those 19 leaks, while all
      false positives of the run are kept. Detections matched to one of the 4
      carry-over leaks are real detections, so they are neither counted as FP
      nor credited to the new-19 row.
    """
    if subset == SUBSET_OFFICIAL:
        return evaluation
    if subset != SUBSET_NEW:
        raise ValueError(f"unknown subset: {subset!r} (use {SUBSET_OFFICIAL!r} or {SUBSET_NEW!r})")

    carryover_ids = {lk.link_id for lk in all_leaks if lk.carryover}
    new_leaks = [lk for lk in all_leaks if not lk.carryover]
    log = evaluation.get("detections", [])
    new_tp = [e for e in log if e["status"] == "tp" and e["matched_leak"] not in carryover_ids]
    tp = len(new_tp)
    fp = int(evaluation.get("fp", 0))
    n_events = len(new_leaks)
    tpr = (tp / n_events) if n_events else 0.0
    delays = [e["delay_h"] for e in new_tp if e["delay_h"] is not None]
    delay_h_median = float(np.median(delays)) if delays else None
    score = sum(e["score_eur"] for e in new_tp) - SP_COST_CREW * fp
    return {
        **evaluation,
        "subset": subset,
        "events": n_events,
        "tp": tp,
        "fp": fp,
        "fn": n_events - tp,
        "tpr": round(float(tpr), 4),
        "hit_300m": round(float(tpr), 4),
        "delay_h_median": None if delay_h_median is None else round(delay_h_median, 4),
        "score_eur": round(float(score), 2),
    }


def evaluate_subset(
    detections: Sequence[Detection],
    all_leaks: Sequence[Leak],
    pipe_ids: Sequence[str],
    topo_dist: np.ndarray,
    *,
    subset: str = SUBSET_OFFICIAL,
    team: str = "HidroMetrik",
) -> dict[str, Any]:
    """Run the official 23-leak evaluation and report the requested subset row."""
    full = evaluate(detections, all_leaks, pipe_ids, topo_dist, team=team, subset=SUBSET_OFFICIAL)
    return summarize_subset(full, all_leaks, subset)


# ---------------------------------------------------------------------------
# Benchmark JSON (CONTRACTS.md §3.6)
# ---------------------------------------------------------------------------

def benchmark_row(evaluation: dict[str, Any], team: str | None = None) -> dict[str, Any]:
    """Convert an :func:`evaluate` result into a ``battledim_2019.json`` row."""
    return {
        "team": team or evaluation["team"],
        "subset": evaluation["subset"],
        "events": evaluation["events"],
        "tpr": evaluation["tpr"],
        "fp": evaluation["fp"],
        "delay_h_median": evaluation["delay_h_median"],
        "hit_300m": evaluation["hit_300m"],
        "score_eur": evaluation["score_eur"],
        "uses_calibrated_model": False,
        "source": "HidroMetrik kendi 2019 tek koşu (resmi scoring_function.m portu)",
    }


def build_benchmark_dict(
    evaluation: dict[str, Any],
    all_leaks: Sequence[Leak],
    *,
    frozen_commit: str,
    team_label: str = "HidroMetrik K2",
    extra_rows: Sequence[dict[str, Any]] = (),
) -> dict[str, Any]:
    """Assemble ``battledim_2019.json`` (meta first per CONTRACTS.md §3.6).

    ``evaluation`` is the official 23-leak run of :func:`evaluate`; the
    ``new_19`` row is derived from the same run with :func:`summarize_subset`.
    Reference rows (Tongji / Under Pressure) come first, then our rows.
    """
    rows: list[dict[str, Any]] = [dict(r) for r in REFERENCE_ROWS]
    rows.append(benchmark_row(evaluation, team=team_label))
    new_summary = summarize_subset(evaluation, all_leaks, SUBSET_NEW)
    rows.append(benchmark_row(new_summary, team=team_label))
    rows.extend(dict(r) for r in extra_rows)
    meta = {
        "schema": "benchmark/v1",
        "generated_at": generated_at(),
        "git_commit": git_commit(),
        "data_kind": "benchmark",
        "source": "BattLeDIM 2019 SCADA + official scoring_function.m port",
        "stage": "eval_2019",
        "assumptions": [
            f"xmax={SP_XMAX:.0f} m boru-merkezi topolojik mesafe (ltown_topo_dist.npz)",
            f"costWater={SP_COST_WATER} EUR/m3, costCrew={SP_COST_CREW} EUR",
            "Tongji ve Under Pressure satirlari Vrachimis 2022 Tablo 4'ten; kalibre hidrolik model kullandilar",
            "new_19 satiri ayni kosunun yeni-19 alt kumesi ozeti; devreden 4 sizintiya eslesen alarmlar FP sayilmaz",
        ],
        "frozen_commit": frozen_commit,
    }
    return {"meta": meta, "rows": rows, "footnote": BENCHMARK_FOOTNOTE}


def write_benchmark_json(path: str | Path, payload: dict[str, Any]) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def load_default_topo() -> tuple[list[str], np.ndarray]:
    return load_topo_dist(data_dir() / "ltown_topo_dist.npz")


__all__ = [
    "SP_XMAX",
    "SP_COST_WATER",
    "SP_COST_CREW",
    "CARRYOVER_2019",
    "SUBSET_OFFICIAL",
    "SUBSET_NEW",
    "REFERENCE_ROWS",
    "BENCHMARK_FOOTNOTE",
    "Leak",
    "Detection",
    "DetectionOutcome",
    "step_to_iso",
    "step_from_iso",
    "load_leaks_2019",
    "subset_leaks",
    "load_detections",
    "x_topo",
    "score_one",
    "evaluate",
    "summarize_subset",
    "evaluate_subset",
    "benchmark_row",
    "build_benchmark_dict",
    "write_benchmark_json",
    "load_default_topo",
]
