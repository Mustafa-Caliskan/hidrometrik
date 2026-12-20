"""K2: SCADA-based leak detection (BattLeDIM 2018 train → 2019 single eval).

HidroMetrik K2 — data-driven early warning without a hydraulic model.

Pipeline
--------
1. Cleaning / pre-processing (``0 != NaN``; missing stays NaN, never filled with 0):
   reads the 2018 SCADA pressures / flows / levels and the 10-repair
   ``2018_Fixed_Leakages_Report.txt`` (guards.py: ``stage="train"``).
2. Baseline: per-channel cross-sensor **Ridge** on ``PUMP_1`` regime
   (ON/OFF binary) + time-of-day harmonics for flow channels, fitted ONLY on the
   1–7 January 2018 clean window (``2018_Fixed_Leakages_Report`` gives no starts).
   Residual ``r = observed - predicted``, robust centre/scale (median / MAD).
3. Detection: directional multi-channel **CUSUM** (pressures: drops; flows: rises)
   with an alarm state machine (start at ``S >= h``, release after normal
   residual for ``RELEASE_STEPS``). ``IsolationForest`` is the baseline model
   (same residuals, anomaly threshold from the clean window).
4. Threshold freeze: ``k`` and ``h`` are chosen ONLY on 2018 clean-window
   out-of-fold residuals (smallest ``h`` with zero alarms in 1–7 Jan 2018), written
   to ``configs/frozen_thresholds.json`` and committed BEFORE the 2019 run.
5. Localization: alarm evidence vector matched by cosine similarity against the
   design leak pressure-drop signatures (``src/ml/sensitivity.py``) → top-3
   pipes + 300 m search zone; official evaluation via ``src/ml/scoring.py``.
6. LoRaWAN hook: ``lorawan_eval(df)`` for ``src/ml/lorawan_sim.py``: evaluates
   the frozen pressure-only baseline on delivered data using ONLY
   ``2018_Fixed_Leakages_Report.txt`` (10 repairs; never touches 2019).

Forbidden files (never read here): ``L-TOWN_Real.inp``, ``2018_Leakages.csv``,
``2019_Leakages.csv`` (only read inside :func:`src.ml.scoring.load_leaks_2019`
after the freeze), ``dataset_configuration.yaml``.

CLI::

    HIDROMETRIK_RAW_DIR=... python -m src.ml.detect calibrate       # 2018 only → frozen config
    HIDROMETRIK_RAW_DIR=... python -m src.ml.detect eval-2019       # single 2019 run
    HIDROMETRIK_RAW_DIR=... python -m src.ml.detect sensors         # sensors_2018.csv.gz
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from src.ml import ltown_topology as lt
from src.ml import scoring
from src.ml.guards import assert_allowed_path
from src.ml.sensitivity import load_signatures, localize_pipe

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_RELPATH = Path("configs") / "frozen_thresholds.json"
SENSORS_2018_FILENAME = "sensors_2018.csv.gz"

YEAR_FILES = {
    2018: ("2018_SCADA_Pressures.csv", "2018_SCADA_Flows.csv", "2018_SCADA_Levels.csv"),
    2019: ("2019_SCADA_Pressures.csv", "2019_SCADA_Flows.csv", "2019_SCADA_Levels.csv"),
}
FIXED_REPORT_2018 = "2018_Fixed_Leakages_Report.txt"

CLEAN_START = pd.Timestamp("2018-01-01 00:00:00")
CLEAN_END = pd.Timestamp("2018-01-07 23:55:00")
POST_GAP = pd.Timedelta(hours=6)
POST_LEN = pd.Timedelta(hours=42)

PUMP_ON_THRESHOLD_M3H = 1.0  # PUMP_1 is ~0 or ~43.9 m3/h (bimodal, 2018)
DEFAULT_RIDGE_ALPHA = 1.0
DEFAULT_K = 0.5
RELEASE_STEPS = 12  # 1 h of smoothed-normal residual confirms release
RELEASE_WINDOW = 36  # 3 h rolling mean of evidence (release condition uses the smoothed value)
RELEASE_K = 0.0
MERGE_GAP_STEPS = 12  # same-onset cluster window (1 h)
LOCALIZE_WINDOW = (6, 37)  # steps around alarm start used for the drop pattern
LEVEL_FEATURE = "level_T1"  # tank level T1 from SCADA levels (metres)
H_GRID_STEP = 0.25
H_SAFETY_FACTOR = 2.5  # per-channel h = ceil_grid(H_SAFETY_FACTOR * clean_max_raw_cusum)
H_FLOOR = 16.0  # year-horizon margin: no channel may trigger on short noisy excursions
SCALE_FLOOR = 0.001
IF_N_ESTIMATORS = 200
IF_SEED = 42

THRESHOLD_RULE = (
    "FP = 0 yalnız 1-7 Ocak 2018 temiz penceresinde; tamir sonrası pencereler bilgi amaçlı (#130-#131)"
)


# ---------------------------------------------------------------------------
# SCADA loading (guarded) and 0 != NaN
# ---------------------------------------------------------------------------

@dataclass
class Scada:
    year: int
    pressures: pd.DataFrame
    flows: pd.DataFrame
    levels: pd.DataFrame

    @property
    def pressure_names(self) -> list[str]:
        return [str(c) for c in self.pressures.columns]

    @property
    def flow_names(self) -> list[str]:
        return [str(c) for c in self.flows.columns]


def _read_scada_csv(path: Path, stage: str) -> pd.DataFrame:
    p = assert_allowed_path(path, stage=stage)
    df = pd.read_csv(p, sep=";", decimal=",", index_col=0, parse_dates=True)
    df.index.name = "timestamp"
    if df.isna().all().all():
        raise ValueError(f"{p.name} is empty or unparsable")
    return df


def load_scada(year: int, raw: str | Path | None = None, stage: str | None = None) -> Scada:
    """Load BattLeDIM SCADA pressures/flows/levels for 2018 or 2019 (guarded).

    Missing cells stay ``NaN`` (never zero-filled); 0 is kept as a real value.
    """
    if year not in YEAR_FILES:
        raise ValueError(f"no SCADA mapping for year {year}")
    stage = stage or ("train" if year == 2018 else "eval_2019")
    raw_path = lt.raw_dir(raw)
    f_p, f_f, f_l = YEAR_FILES[year]
    pressures = _read_scada_csv(raw_path / f_p, stage)
    flows = _read_scada_csv(raw_path / f_f, stage)
    levels = _read_scada_csv(raw_path / f_l, stage)
    if not (pressures.index.equals(flows.index) and pressures.index.equals(levels.index)):
        raise ValueError("SCADA pressure/flow/level indexes are not identical")
    return Scada(year=year, pressures=pressures, flows=flows, levels=levels)


def load_fixed_repairs_2018(raw: str | Path | None = None) -> list[dict[str, Any]]:
    """The 10 repaired 2018 leaks: ``linkID, endTime`` (only allowed 2018 labels)."""
    path = assert_allowed_path(lt.raw_dir(raw) / FIXED_REPORT_2018, stage="train")
    out: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        s = s.lstrip("-").strip()
        link, end = [x.strip() for x in s.split(",", 1)]
        out.append({"link_id": link, "end": pd.Timestamp(end)})
    return out


def clean_window_mask(index: pd.DatetimeIndex) -> np.ndarray:
    return np.asarray((index >= CLEAN_START) & (index <= CLEAN_END))


def post_repair_mask(index: pd.DatetimeIndex, repairs: Sequence[dict[str, Any]]) -> np.ndarray:
    mask = np.zeros(len(index), dtype=bool)
    for r in repairs:
        end = r["end"]
        mask |= np.asarray((index >= end + POST_GAP) & (index <= end + POST_LEN))
    return mask


def write_sensors_2018_csv(raw: str | Path | None = None, out: str | Path | None = None) -> dict[str, Any]:
    """Write ``data/processed/sensors_2018.csv.gz`` (33 pressure sensors, long format).

    Columns (CONTRACTS.md §3.1): ``timestamp, sensor_id, kind, value, valid``.
    Only 2018 SCADA pressures are used (guards.py ``stage="train"``); missing
    cell → value empty + ``valid=0`` (never 0-filled).
    """
    scada = load_scada(2018, raw, stage="train")
    out_path = lt.data_dir(out)
    out_path.mkdir(parents=True, exist_ok=True)
    path = out_path / SENSORS_2018_FILENAME
    p_df = scada.pressures
    ts = p_df.index.strftime("%Y-%m-%dT%H:%M:%S").to_numpy()
    cols = list(p_df.columns)
    rows = 0
    with gzip.open(path, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("timestamp,sensor_id,kind,value,valid\n")
        for col in cols:
            vals = p_df[col].to_numpy(dtype=np.float64)
            lines = []
            for t, v in zip(ts, vals):
                if np.isfinite(v):
                    lines.append(f"{t},{col},pressure,{v:.2f},1\n")
                else:
                    lines.append(f"{t},{col},pressure,,0\n")
            fh.write("".join(lines))
            rows += len(lines)
    return {"path": str(path), "rows": rows, "sensors": len(cols), "size_mb": round(path.stat().st_size / 1e6, 2)}


# ---------------------------------------------------------------------------
# Features, Ridge baseline, residuals
# ---------------------------------------------------------------------------

def _fourier(index: pd.DatetimeIndex) -> np.ndarray:
    h = index.hour.to_numpy(dtype=np.float64) + index.minute.to_numpy(dtype=np.float64) / 60.0
    a = 2 * np.pi * h / 24.0
    return np.column_stack([np.sin(a), np.cos(a), np.sin(2 * a), np.cos(2 * a)])


def pump_state(flows: pd.DataFrame) -> np.ndarray:
    """PUMP_1 regime as a binary array (ON when flow > 1 m3/h); NaN-safe ffill."""
    raw = flows["PUMP_1"].to_numpy(dtype=np.float64)
    s = pd.Series(raw).ffill().bfill().fillna(0.0).to_numpy()
    return (s > PUMP_ON_THRESHOLD_M3H).astype(np.float64)


def build_features(
    pressures: pd.DataFrame,
    flows: pd.DataFrame | None = None,
    levels: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Global feature table (input-only; predictions never see their own target)."""
    p = pressures.ffill().bfill().fillna(0.0)
    cols: dict[str, np.ndarray] = {str(c): p[c].to_numpy(dtype=np.float64) for c in p.columns}
    if flows is not None:
        f = flows.ffill().bfill().fillna(0.0)
        for c in f.columns:
            cols[str(c)] = f[c].to_numpy(dtype=np.float64)
        cols["pump_on"] = pump_state(flows)
        fou = _fourier(p.index)
        for name, arr in zip(("sin1", "cos1", "sin2", "cos2"), fou.T):
            cols[name] = arr
    if levels is not None and len(levels.columns) > 0:
        lv = levels.ffill().bfill().fillna(0.0)
        cols[LEVEL_FEATURE] = lv.iloc[:, 0].to_numpy(dtype=np.float64)
    return pd.DataFrame(cols, index=p.index)


@dataclass
class BaselineModel:
    channels: list[str]
    sign: np.ndarray  # -1 pressure (drop = evidence), +1 flow (rise = evidence)
    features: list[str]  # global feature universe
    targets: list[dict[str, Any]]  # {features, mu, sd, coef, intercept}
    center: np.ndarray
    scale: np.ndarray
    k: float
    h: np.ndarray  # per-channel CUSUM threshold (frozen from 2018 clean window)
    ridge_alpha: float

    def to_dict(self) -> dict[str, Any]:
        def r(x: float, nd: int = 6) -> float:
            v = round(float(x), nd)
            return 0.0 if v == -0.0 else v

        h_arr = np.asarray(self.h, dtype=np.float64).reshape(-1)
        if h_arr.size == 1:
            h_arr = np.repeat(h_arr, len(self.channels))
        return {
            "channels": self.channels,
            "sign": {c: int(s) for c, s in zip(self.channels, self.sign)},
            "features": self.features,
            "targets": {
                name: {
                    "features": t["features"],
                    "mu": [r(v) for v in t["mu"]],
                    "sd": [r(v) for v in t["sd"]],
                    "coef": [r(v) for v in t["coef"]],
                    "intercept": r(t["intercept"]),
                }
                for name, t in zip(self.channels, self.targets)
            },
            "center": {c: r(v) for c, v in zip(self.channels, self.center)},
            "scale": {c: r(v, 7) for c, v in zip(self.channels, self.scale)},
            "k": r(self.k, 4),
            "h": {c: r(v, 4) for c, v in zip(self.channels, h_arr)},
            "ridge_alpha": r(self.ridge_alpha, 4),
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "BaselineModel":
        channels = list(d["channels"])
        features = list(d["features"])
        sign = np.array([int(d["sign"][c]) for c in channels], dtype=np.float64)
        targets = []
        for c in channels:
            t = d["targets"][c]
            targets.append(
                {
                    "features": list(t["features"]),
                    "mu": np.array(t["mu"], dtype=np.float64),
                    "sd": np.array(t["sd"], dtype=np.float64),
                    "coef": np.array(t["coef"], dtype=np.float64),
                    "intercept": float(t["intercept"]),
                }
            )
        center = np.array([float(d["center"][c]) for c in channels], dtype=np.float64)
        scale = np.array([float(d["scale"][c]) for c in channels], dtype=np.float64)
        h_raw = d["h"]
        if isinstance(h_raw, dict):
            h = np.array([float(h_raw[c]) for c in channels], dtype=np.float64)
        else:
            h = np.array(float(h_raw), dtype=np.float64)
        return cls(
            channels=channels,
            sign=sign,
            features=features,
            targets=targets,
            center=center,
            scale=scale,
            k=float(d["k"]),
            h=h,
            ridge_alpha=float(d.get("ridge_alpha", DEFAULT_RIDGE_ALPHA)),
        )


def _feature_list_for_pressure(
    target: str,
    pressure_names: Sequence[str],
    include_pump: bool,
    include_level: bool = False,
) -> list[str]:
    feats = [p for p in pressure_names if p != target]
    if include_pump:
        feats.append("pump_on")
    if include_level:
        feats.append(LEVEL_FEATURE)
    return feats


def _feature_list_for_flow(
    target: str,
    pressure_names: Sequence[str],
    flow_names: Sequence[str],
    include_level: bool = False,
) -> list[str]:
    feats = list(pressure_names)
    feats += [f for f in flow_names if f != target]
    feats += ["pump_on", "sin1", "cos1", "sin2", "cos2"]
    if include_level:
        feats.append(LEVEL_FEATURE)
    return feats


def _fit_ridge(X: np.ndarray, y: np.ndarray, alpha: float) -> dict[str, Any]:
    """Closed-form Ridge with intercept on standardised features."""
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd = np.where(sd < 1e-12, 1.0, sd)
    Xs = (X - mu) / sd
    ym = float(y.mean())
    A = Xs.T @ Xs + alpha * np.eye(Xs.shape[1])
    coef = np.linalg.solve(A, Xs.T @ (y - ym))
    return {"mu": mu, "sd": sd, "coef": coef, "intercept": ym}


def _predict_target(target: dict[str, Any], X: np.ndarray) -> np.ndarray:
    Xs = (X - target["mu"]) / target["sd"]
    return Xs @ target["coef"] + float(target["intercept"])


def fit_primary_model(
    pressures: pd.DataFrame,
    flows: pd.DataFrame,
    train_mask: np.ndarray,
    *,
    levels: pd.DataFrame | None = None,
    alpha: float = DEFAULT_RIDGE_ALPHA,
    k: float = DEFAULT_K,
    h: float | np.ndarray = 0.0,
) -> BaselineModel:
    """Fit the 36-channel cross-sensor Ridge baseline on ``train_mask`` rows."""
    feats = build_features(pressures, flows, levels)
    p_names = [str(c) for c in pressures.columns]
    f_names = [str(c) for c in flows.columns]
    channels = p_names + f_names
    sign = np.array([-1.0] * len(p_names) + [1.0] * len(f_names), dtype=np.float64)
    targets = []
    obs_all = {**{c: pressures[c].to_numpy(dtype=np.float64) for c in p_names},
               **{c: flows[c].to_numpy(dtype=np.float64) for c in f_names}}
    has_level = LEVEL_FEATURE in feats.columns
    for ch in channels:
        if ch in p_names:
            fl = _feature_list_for_pressure(ch, p_names, include_pump=True, include_level=has_level)
        else:
            fl = _feature_list_for_flow(ch, p_names, f_names, include_level=has_level)
        X = feats.loc[train_mask, fl].to_numpy(dtype=np.float64)
        y = obs_all[ch][train_mask]
        ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        targets.append(_fit_ridge(X[ok], y[ok], alpha) | {"features": fl})
    h_arr = np.asarray(h, dtype=np.float64)
    if h_arr.ndim == 0:
        h_arr = np.repeat(float(h_arr), len(channels))
    return BaselineModel(
        channels=channels,
        sign=sign,
        features=list(feats.columns),
        targets=targets,
        center=np.zeros(len(channels)),
        scale=np.ones(len(channels)),
        k=k,
        h=h_arr,
        ridge_alpha=alpha,
    )


def fit_pressure_only_model(
    pressures: pd.DataFrame,
    train_mask: np.ndarray,
    *,
    alpha: float = DEFAULT_RIDGE_ALPHA,
    k: float = DEFAULT_K,
    h: float | np.ndarray = 0.0,
) -> BaselineModel:
    """33-channel pressure-only Ridge baseline (used by the LoRaWAN hook)."""
    feats = build_features(pressures, None)
    p_names = [str(c) for c in pressures.columns]
    targets = []
    for ch in p_names:
        fl = _feature_list_for_pressure(ch, p_names, include_pump=False)
        X = feats.loc[train_mask, fl].to_numpy(dtype=np.float64)
        y = pressures[ch].to_numpy(dtype=np.float64)[train_mask]
        ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        targets.append(_fit_ridge(X[ok], y[ok], alpha) | {"features": fl})
    h_arr = np.asarray(h, dtype=np.float64)
    if h_arr.ndim == 0:
        h_arr = np.repeat(float(h_arr), len(p_names))
    return BaselineModel(
        channels=p_names,
        sign=np.full(len(p_names), -1.0),
        features=list(feats.columns),
        targets=targets,
        center=np.zeros(len(p_names)),
        scale=np.ones(len(p_names)),
        k=k,
        h=h_arr,
        ridge_alpha=alpha,
    )


def compute_residuals(
    model: BaselineModel,
    pressures: pd.DataFrame,
    flows: pd.DataFrame | None = None,
    levels: pd.DataFrame | None = None,
) -> np.ndarray:
    """Residual matrix (n_steps x channels): observed - predicted (NaN preserved)."""
    feats = build_features(pressures, flows, levels)
    obs_src = {**{str(c): pressures[c].to_numpy(dtype=np.float64) for c in pressures.columns}}
    if flows is not None:
        obs_src.update({str(c): flows[c].to_numpy(dtype=np.float64) for c in flows.columns})
    n = len(pressures)
    res = np.full((n, len(model.channels)), np.nan, dtype=np.float64)
    for j, (ch, targ) in enumerate(zip(model.channels, model.targets)):
        if ch not in obs_src:
            raise KeyError(f"channel {ch!r} missing from observed data")
        if not all(f in feats.columns for f in targ["features"]):
            raise KeyError(f"feature missing for channel {ch!r} (need flows/pump state/level?)")
        X = feats[targ["features"]].to_numpy(dtype=np.float64)
        res[:, j] = obs_src[ch] - _predict_target(targ, X)
    return res


def _robust_location_scale(R: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Centre = median; scale = max(1.4826*MAD, std) floored at SCALE_FLOOR.

    Heavy-tailed residuals (occasional 6-hour pressure excursions at the inlet
    sensors) make MAD alone too optimistic; taking the larger of robust MAD and
    plain std keeps the evidence of all channels on a comparable footing.
    """
    center = np.nanmedian(R, axis=0)
    center = np.where(np.isfinite(center), center, 0.0)
    mad = 1.4826 * np.nanmedian(np.abs(R - center), axis=0)
    std = np.nanstd(R, axis=0)
    scale = np.maximum(mad, std)
    scale = np.where(np.isfinite(scale), scale, SCALE_FLOOR)
    scale = np.maximum(scale, SCALE_FLOOR)
    return center, scale


def evidence_from_residuals(model: BaselineModel, R: np.ndarray) -> np.ndarray:
    """Directional evidence d: positive = leak-like (pressure drop / flow rise)."""
    return model.sign[None, :] * (R - model.center[None, :]) / model.scale[None, :]


# ---------------------------------------------------------------------------
# CUSUM state machine and episode merging
# ---------------------------------------------------------------------------

def cusum_episodes(
    d: np.ndarray,
    k: float,
    h: float | np.ndarray,
    *,
    release_window: int = RELEASE_WINDOW,
    release_steps: int = RELEASE_STEPS,
    release_k: float = RELEASE_K,
) -> list[dict[str, Any]]:
    """Per-channel directional CUSUM episodes (alarm state machine).

    ``d``: (T, C) evidence (positive = leak-like; NaN = missing → state held).
    ``h`` may be a scalar or a per-channel array (frozen thresholds). An episode
    starts when the CUSUM crosses ``h``. It is released only when the
    ``release_window``-step rolling mean of evidence stays ``<= release_k`` for
    ``release_steps`` consecutive samples (so noisy dips during a long leak do
    not re-trigger the same channel). ``end`` is ``None`` if still active at the
    last sample (e.g. leak active at year end).
    """
    T, C = d.shape
    h_arr = np.asarray(h, dtype=np.float64).reshape(-1)
    if h_arr.size == 1:
        h_arr = np.repeat(h_arr, C)
    if h_arr.size != C:
        raise ValueError(f"h has {h_arr.size} entries, expected {C}")
    episodes: list[dict[str, Any]] = []
    for c in range(C):
        hc = float(h_arr[c])
        col = d[:, c]
        smooth = pd.Series(col).rolling(release_window, min_periods=max(1, release_window // 3)).mean().to_numpy()
        S = 0.0
        active = False
        start = -1
        below = 0
        peak = 0.0
        for t in range(T):
            v = col[t]
            if v != v:  # NaN (missing sample): no update, state held
                continue
            if not active:
                S = S + v - k
                if S < 0.0:
                    S = 0.0
                if S >= hc:
                    active = True
                    start = t
                    below = 0
                    peak = float(v)
                    S = hc
            else:
                if v > peak:
                    peak = float(v)
                sv = smooth[t]
                if sv == sv and sv <= release_k:
                    below += 1
                else:
                    below = 0
                if below >= release_steps:
                    episodes.append({"channel": c, "start": start, "end": t - release_steps + 1, "peak": peak})
                    active = False
                    start = -1
                    below = 0
                    S = 0.0
                    peak = 0.0
        if active:
            episodes.append({"channel": c, "start": start, "end": None, "peak": peak})
    return episodes


def merge_episodes(
    episodes: Sequence[dict[str, Any]],
    channel_names: Sequence[str],
    *,
    merge_gap_steps: int = MERGE_GAP_STEPS,
) -> list[dict[str, Any]]:
    """Merge channel episodes starting within ``merge_gap_steps`` into alarm events."""
    events: list[dict[str, Any]] = []
    for ep in sorted(episodes, key=lambda e: (e["start"], e["channel"])):
        placed = False
        for ev in reversed(events):
            if ep["start"] - ev["start"] <= merge_gap_steps:
                ev["members"].append(ep)
                ev["end"] = None if (ev["end"] is None or ep["end"] is None) else max(ev["end"], ep["end"])
                ev["peak"] = max(ev["peak"], float(ep["peak"]))
                placed = True
                break
        if not placed:
            events.append(
                {
                    "start": int(ep["start"]),
                    "end": None if ep["end"] is None else int(ep["end"]),
                    "peak": float(ep["peak"]),
                    "members": [ep],
                }
            )
    out: list[dict[str, Any]] = []
    for ev in events:
        members = sorted(ev["members"], key=lambda e: -e["peak"])
        ev["channels"] = [channel_names[m["channel"]] for m in members]
        ev["channel_indices"] = [int(m["channel"]) for m in members]
        out.append(ev)
    return out


def _max_raw_cusum(d: np.ndarray, k: float) -> np.ndarray:
    """Per-channel maximum of the uncapped CUSUM S_t = max(0, S_{t-1} + d_t - k).

    An alarm episode exists for threshold ``h`` iff some channel reaches ``h``,
    so the smallest zero-alarm threshold on the given data is ``max(S_max)``.
    """
    T, C = d.shape
    out = np.zeros(C, dtype=np.float64)
    for c in range(C):
        col = d[:, c]
        S = 0.0
        mx = 0.0
        for t in range(T):
            v = col[t]
            if v != v:  # NaN: hold
                continue
            S = S + v - k
            if S < 0.0:
                S = 0.0
            if S > mx:
                mx = S
        out[c] = mx
    return out


def _min_zero_alarm_h(d: np.ndarray, k: float, grid: Sequence[float]) -> float:
    h_min = float(np.max(_max_raw_cusum(d, k)))
    for cand in grid:
        if float(cand) > h_min + 1e-9:
            return float(cand)
    raise RuntimeError(
        f"no CUSUM threshold with zero alarms on data (max raw CUSUM={h_min:.2f}, grid max={grid[-1]}); "
        "widen H_GRID or check residual scale"
    )


def threshold_from_clean_max(
    max_raw: np.ndarray,
    *,
    safety: float = H_SAFETY_FACTOR,
    floor: float = H_FLOOR,
    step: float = H_GRID_STEP,
) -> np.ndarray:
    """Per-channel CUSUM threshold from the clean-window maximum raw CUSUM.

    ``h_c = ceil_grid(max(safety * clean_max_c, floor))`` and strictly larger
    than ``clean_max_c`` so the clean window has zero alarms by construction.
    """
    needed = np.maximum(np.asarray(max_raw, dtype=np.float64) * safety, floor)
    h = np.ceil(needed / step) * step
    h = np.where(h <= np.asarray(max_raw, dtype=np.float64) + 1e-9, h + step, h)
    return np.round(h, 2)


def events_from_evidence(
    d: np.ndarray,
    channel_names: Sequence[str],
    k: float,
    h: float | np.ndarray,
    *,
    method: str = "cusum",
) -> list[dict[str, Any]]:
    eps = cusum_episodes(d, k, h)
    events = merge_episodes(eps, channel_names)
    for ev in events:
        ev["method"] = method
    return events


def iforest_events(
    R_clean: np.ndarray,
    R_all: np.ndarray,
    model: BaselineModel,
    channel_names: Sequence[str],
    *,
    gap_steps: int = MERGE_GAP_STEPS,
) -> list[dict[str, Any]]:
    """IsolationForest baseline on the same standardised residuals.

    Fitted on clean-window residuals; threshold = max anomaly score on the
    clean window (so FP=0 in 1–7 Jan 2018). Contiguous anomaly runs (gaps bridged
    up to ``gap_steps``) become alarm events with ``method="iforest"``.
    """
    Z_clean = model.sign[None, :] * (R_clean - model.center[None, :]) / model.scale[None, :]
    Z_all = model.sign[None, :] * (R_all - model.center[None, :]) / model.scale[None, :]
    Z_clean = np.where(np.isfinite(Z_clean), Z_clean, 0.0)
    Z_all = np.where(np.isfinite(Z_all), Z_all, 0.0)

    iso = IsolationForest(n_estimators=IF_N_ESTIMATORS, random_state=IF_SEED, n_jobs=1)
    iso.fit(Z_clean)
    s_clean = -iso.decision_function(Z_clean)
    s_all = -iso.decision_function(Z_all)
    threshold = float(np.max(s_clean))
    mask = s_all > threshold

    runs: list[tuple[int, int]] = []
    idx = np.flatnonzero(mask)
    if idx.size:
        start = int(idx[0])
        prev = start
        for t in idx[1:]:
            t = int(t)
            if t - prev > gap_steps:
                runs.append((start, prev))
                start = t
            prev = t
        runs.append((start, prev))

    events = []
    for s, e in runs:
        seg = s_all[s : e + 1]
        t_peak = s + int(np.argmax(seg))
        z_at = Z_all[t_peak]
        top = np.argsort(-np.abs(z_at))[:3]
        events.append(
            {
                "start": int(s),
                "end": int(e),
                "peak": float(seg.max()),
                "channels": [channel_names[int(i)] for i in top],
                "channel_indices": [int(i) for i in top],
                "method": "iforest",
            }
        )
    return events


# ---------------------------------------------------------------------------
# Localization and JSON payloads
# ---------------------------------------------------------------------------

def residual_space_signatures(
    model: BaselineModel,
    signatures: dict[str, Any],
    pressure_names: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Map metre pressure-drop signatures into the standardised Ridge-residual space (#208).

    The baseline residual of the pressure sensors is ``r = (I - B) p + const`` with
    ``B[j, f] = coef[j, f] / sd[j, f]`` for the other pressure sensors ``f`` used as
    Ridge features of target ``j`` (pump state / tank level held fixed). The
    directional evidence is ``d_p = -(r - center) / scale``, so a pressure drop
    ``dp`` (metres, positive = drop) maps to the evidence-space signature::

        A = I - B;   ev_sig = (dp @ A.T) / scale[:33]

    Cosine matching in :func:`locate_events` then compares evidence with evidence
    instead of evidence (z-units) with raw metres.
    """
    sensors = [str(s) for s in signatures["sensors"]]
    names = [str(p) for p in (pressure_names if pressure_names is not None else sensors)]
    if names != sensors:
        raise ValueError("pressure channel order does not match signature sensors")
    n = len(sensors)
    if [str(c) for c in model.channels[:n]] != names:
        raise ValueError("pressure prefix of model channels does not match signature sensors")
    A = np.eye(n, dtype=np.float64)
    for j, targ in enumerate(model.targets[:n]):
        for fname, coef, sd in zip(targ["features"], targ["coef"], targ["sd"]):
            if fname in names:
                A[j, names.index(fname)] -= float(coef) / float(sd)
    dp = np.asarray(signatures["dp_m"], dtype=np.float64)
    ev_sig = (dp @ A.T) / np.asarray(model.scale[:n], dtype=np.float64)[None, :]
    return {
        "pipes": list(signatures["pipes"]),
        "sensors": sensors,
        "dp_m": ev_sig,
        "design_rate_m3h": float(signatures.get("design_rate_m3h", 0.0)),
    }


def locate_events(
    events: Sequence[dict[str, Any]],
    d: np.ndarray,
    pressure_names: Sequence[str],
    signatures: dict[str, Any],
    *,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    """Top-3 pipe candidates per alarm event from the observed pressure-drop pattern.

    ``signatures['dp_m']`` must already be in the standardised evidence space
    (see :func:`residual_space_signatures`).
    """
    sensors = signatures["sensors"]
    if list(pressure_names) != list(sensors):
        raise ValueError("pressure channel order does not match sensitivity signature sensors")
    T = d.shape[0]
    locs: list[dict[str, Any]] = []
    for i, ev in enumerate(events):
        s = int(ev["start"])
        a = max(s - LOCALIZE_WINDOW[0], 0)
        b = min(s + LOCALIZE_WINDOW[1], T)
        window = d[a:b, : len(pressure_names)]
        if window.size:
            finite = np.isfinite(window)
            counts = finite.sum(axis=0)
            sums = np.where(finite, window, 0.0).sum(axis=0)
            obs = np.where(counts > 0, sums / np.maximum(counts, 1), 0.0)
        else:
            obs = np.zeros(len(pressure_names))
        loc = localize_pipe(obs, signatures, top_k=top_k)
        locs.append(
            {
                "alarm_id": f"A-{i + 1:03d}",
                "pipe_ids": loc["pipe_ids"],
                "pipe_scores": loc["pipe_scores"],
                "radius_m": int(scoring.SP_XMAX),
                "center_node": loc["center_node"],
            }
        )
    return locs


def _meta(schema: str, stage: str, source: str, assumptions: Sequence[str], *, frozen_commit: str | None = None) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "schema": schema,
        "generated_at": lt.generated_at(),
        "git_commit": lt.git_commit(),
        "data_kind": "benchmark",
        "source": source,
        "stage": stage,
        "assumptions": list(assumptions),
    }
    if frozen_commit is not None:
        meta["frozen_commit"] = frozen_commit
    return meta


def build_alarms_payload(events: Sequence[dict[str, Any]], meta: dict[str, Any], *, method: str = "cusum") -> dict[str, Any]:
    alarms = []
    for i, ev in enumerate(events):
        alarms.append(
            {
                "alarm_id": f"A-{i + 1:03d}",
                "start": scoring.step_to_iso(ev["start"]) if meta.get("_year", 2019) == 2019 else _iso_from_step(ev["start"], 2018),
                "end": None
                if ev["end"] is None
                else (scoring.step_to_iso(ev["end"]) if meta.get("_year", 2019) == 2019 else _iso_from_step(ev["end"], 2018)),
                "score": round(float(ev["peak"]), 2),
                "channels": list(ev["channels"]),
                "method": ev.get("method", method),
            }
        )
    return {"meta": {k: v for k, v in meta.items() if not k.startswith("_")}, "threshold_rule": THRESHOLD_RULE, "alarms": alarms}


def build_locations_payload(locations: Sequence[dict[str, Any]], meta: dict[str, Any]) -> dict[str, Any]:
    return {"meta": {k: v for k, v in meta.items() if not k.startswith("_")}, "locations": list(locations)}


_EPOCH_2018 = pd.Timestamp("2018-01-01 00:00:00")
_EPOCH_2019 = pd.Timestamp("2019-01-01 00:00:00")


def _iso_from_step(step: int, year: int) -> str:
    base = _EPOCH_2018 if year == 2018 else _EPOCH_2019
    return (base + timedelta(minutes=scoring.STEP_MINUTES * int(step))).strftime("%Y-%m-%dT%H:%M:%S")


# ---------------------------------------------------------------------------
# Config helpers
# ---------------------------------------------------------------------------

def config_path(path: str | Path | None = None) -> Path:
    return Path(path) if path is not None else REPO_ROOT / CONFIG_RELPATH


def load_frozen_config(path: str | Path | None = None) -> dict[str, Any]:
    p = config_path(path)
    return json.loads(p.read_text(encoding="utf-8"))


def frozen_commit_hash(path: str | Path | None = None) -> str:
    """Commit hash of the frozen config file; refuses dirty/uncommitted config."""
    p = config_path(path)
    rel = p.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    status = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=REPO_ROOT,
                            capture_output=True, text=True).stdout.strip()
    if status:
        raise RuntimeError(f"{rel} has uncommitted changes; commit the freeze before eval_2019")
    out = subprocess.run(["git", "log", "-1", "--format=%h", "--", rel], cwd=REPO_ROOT,
                         capture_output=True, text=True).stdout.strip()
    if not out:
        raise RuntimeError(f"{rel} is not committed; commit the freeze before eval_2019")
    return out


# ---------------------------------------------------------------------------
# Calibration (2018 only)
# ---------------------------------------------------------------------------

def _oof_residuals_clean(
    pressures: pd.DataFrame,
    flows: pd.DataFrame | None,
    index: pd.DatetimeIndex,
    mask_clean: np.ndarray,
    *,
    pressure_only: bool,
    alpha: float,
    levels: pd.DataFrame | None = None,
) -> np.ndarray:
    """Out-of-fold residuals on the clean window: 7 day-blocks, leave-one-day-out."""
    days = sorted(set(index[mask_clean].normalize()))
    n_ch = len(pressures.columns) if pressure_only else len(pressures.columns) + len(flows.columns)
    R_full = np.full((len(index), n_ch), np.nan, dtype=np.float64)
    for day in days:
        day_mask = mask_clean & np.asarray(index.normalize() == day)
        train_mask = mask_clean & (~day_mask)
        if pressure_only:
            m = fit_pressure_only_model(pressures, train_mask, alpha=alpha)
            r = compute_residuals(m, pressures, None)
        else:
            m = fit_primary_model(pressures, flows, train_mask, levels=levels, alpha=alpha)
            r = compute_residuals(m, pressures, flows, levels)
        R_full[day_mask] = r[day_mask]
    return R_full[mask_clean]


def calibrate_k2(
    raw: str | Path | None = None,
    out: str | Path | None = None,
    cfg_path: str | Path | None = None,
) -> dict[str, Any]:
    """Calibrate K2 on 2018 ONLY, freeze thresholds to config, write 2018 outputs."""
    raw_path = lt.raw_dir(raw)
    out_path = lt.data_dir(out)
    out_path.mkdir(parents=True, exist_ok=True)
    cfg_file = config_path(cfg_path)
    cfg_file.parent.mkdir(parents=True, exist_ok=True)

    scada = load_scada(2018, raw_path, stage="train")
    repairs = load_fixed_repairs_2018(raw_path)
    index = scada.pressures.index
    m_clean = clean_window_mask(index)
    m_post = post_repair_mask(index, repairs)
    n_clean = int(m_clean.sum())

    # --- primary 36-channel OOF residuals on clean window
    R_oof = _oof_residuals_clean(scada.pressures, scada.flows, index, m_clean, pressure_only=False,
                                 alpha=DEFAULT_RIDGE_ALPHA, levels=scada.levels)
    center, scale = _robust_location_scale(R_oof)
    channels = scada.pressure_names + scada.flow_names
    sign = np.array([-1.0] * len(scada.pressure_names) + [1.0] * len(scada.flow_names))

    def _ev(R: np.ndarray) -> np.ndarray:
        return sign[None, :] * (R - center[None, :]) / scale[None, :]

    d_oof = _ev(R_oof)
    max_raw = _max_raw_cusum(d_oof, DEFAULT_K)
    h_primary = threshold_from_clean_max(max_raw)
    audit_candidates = [4.0, 6.0, 8.0, 10.0, 12.0, 15.0, 20.0]
    clean_crossings = {str(c): int((max_raw >= c).sum()) for c in audit_candidates}

    # --- pressure-only (LoRaWAN hook) OOF residuals
    R_oof_p = _oof_residuals_clean(scada.pressures, None, index, m_clean, pressure_only=True,
                                   alpha=DEFAULT_RIDGE_ALPHA)
    center_p, scale_p = _robust_location_scale(R_oof_p)
    sign_p = np.full(len(scada.pressure_names), -1.0)
    d_oof_p = sign_p[None, :] * (R_oof_p - center_p[None, :]) / scale_p[None, :]
    max_raw_p = _max_raw_cusum(d_oof_p, DEFAULT_K)
    h_p = threshold_from_clean_max(max_raw_p)

    # --- final models fitted on the full clean window
    m_final = fit_primary_model(scada.pressures, scada.flows, m_clean, levels=scada.levels,
                                alpha=DEFAULT_RIDGE_ALPHA, k=DEFAULT_K, h=h_primary)
    m_final.center, m_final.scale = center, scale
    m_final_p = fit_pressure_only_model(scada.pressures, m_clean, alpha=DEFAULT_RIDGE_ALPHA,
                                        k=DEFAULT_K, h=h_p)
    m_final_p.center, m_final_p.scale = center_p, scale_p

    # --- apply frozen params to full 2018 (calibration outputs, info only)
    R_all = compute_residuals(m_final, scada.pressures, scada.flows, scada.levels)
    d_all = evidence_from_residuals(m_final, R_all)
    events_2018 = events_from_evidence(d_all, m_final.channels, m_final.k, m_final.h)
    for k_, ev in enumerate(events_2018, start=1):
        ev["alarm_id"] = f"A-{k_:03d}"
    signatures = residual_space_signatures(
        m_final, load_signatures(out_path / "ltown_sensitivity.npz"), scada.pressure_names
    )
    locs_2018 = locate_events(events_2018, d_all, scada.pressure_names, signatures)
    events_2018_clean = [ev for ev in events_2018 if m_clean[ev["start"]]]
    events_2018_post = [ev for ev in events_2018 if m_post[ev["start"]]]
    repairs_stopped = 0
    for r in repairs:
        end_idx = int(np.searchsorted(index, r["end"]))
        if any(
            ev["end"] is not None and end_idx - 1 <= ev["end"] <= end_idx + int(pd.Timedelta(hours=6) / pd.Timedelta(minutes=5))
            for ev in events_2018
        ):
            repairs_stopped += 1

    config = {
        "meta": {
            "schema": "frozen_thresholds/v1",
            "generated_at": lt.generated_at(),
            "git_commit": lt.git_commit(),
            "data_kind": "benchmark",
            "source": "BattLeDIM 2018 SCADA + 2018_Fixed_Leakages_Report.txt (10 repairs)",
            "stage": "calibrate",
            "assumptions": [
                "Eşik seçimi yalnız 2018 üzerindedir; 2019 dosyaları bu aşamada okunmadı",
                "FP=0 kuralı 1-7 Ocak 2018 temiz penceresinde uygulanır; tamir sonrası pencereler bilgi amaçlıdır",
                "Ölçek = max(1.4826*MAD, std) (ağır kuyruklu artıklara karşı); taban 0.001",
                f"Kanal eşiği h_c = 0.25 ızgarasına yukarı yuvarlanmış max({H_SAFETY_FACTOR} * temiz_pencere_maks_CUSUM_c, {H_FLOOR}); temiz pencerede FP=0",
                "2018_Fixed_Leakages_Report yalnız onarım (endTime) içerir; başlangıç zamanı yoktur",
                "Özellikler: diğer basınç ölçerleri + PUMP_1 aç/kapa rejimi + tank seviyesi T1 (akışlar ayrıca gün harmonikleri)",
            ],
        },
        "params": {
            "k": DEFAULT_K,
            "h_safety_factor": H_SAFETY_FACTOR,
            "h_floor": H_FLOOR,
            "h_grid_step": H_GRID_STEP,
            "h_primary_summary": {"min": round(float(np.min(h_primary)), 2),
                                  "median": round(float(np.median(h_primary)), 2),
                                  "max": round(float(np.max(h_primary)), 2)},
            "h_lorawan_summary": {"min": round(float(np.min(h_p)), 2),
                                  "median": round(float(np.median(h_p)), 2),
                                  "max": round(float(np.max(h_p)), 2)},
            "release_k": RELEASE_K,
            "release_steps": RELEASE_STEPS,
            "release_window": RELEASE_WINDOW,
            "merge_gap_steps": MERGE_GAP_STEPS,
            "ridge_alpha": DEFAULT_RIDGE_ALPHA,
            "pump_on_threshold_m3h": PUMP_ON_THRESHOLD_M3H,
            "scale_floor": SCALE_FLOOR,
            "clean_window": [CLEAN_START.strftime("%Y-%m-%dT%H:%M:%S"), CLEAN_END.strftime("%Y-%m-%dT%H:%M:%S")],
            "post_repair_window_h": [6, 48],
            "level_feature": LEVEL_FEATURE,
        },
        "calibration": {
            "n_clean_samples": n_clean,
            "clean_alarm_count": len(events_2018_clean),
            "clean_channels_crossing_by_candidate_h": clean_crossings,
            "max_raw_cusum_clean": round(float(np.max(max_raw)), 4),
            "max_raw_cusum_clean_pressure_only": round(float(np.max(max_raw_p)), 4),
            "h_primary": {c: round(float(v), 2) for c, v in zip(channels, h_primary)},
            "h_lorawan": {c: round(float(v), 2) for c, v in zip(scada.pressure_names, h_p)},
            "post_repair_alarm_count_info": len(events_2018_post),
            "repairs_with_alarm_end_within_6h_info": repairs_stopped,
            "n_repairs": len(repairs),
            "oof_scale_min_max": {"pressure": [round(float(scale[: len(scada.pressure_names)].min()), 4),
                                               round(float(scale[: len(scada.pressure_names)].max()), 4)],
                                  "flow": [round(float(scale[len(scada.pressure_names):].min()), 4),
                                           round(float(scale[len(scada.pressure_names):].max()), 4)]},
        },
        "primary": m_final.to_dict(),
        "lorawan": {
            "model": m_final_p.to_dict(),
            "params": {"k": DEFAULT_K, "release_k": RELEASE_K,
                       "release_steps": RELEASE_STEPS, "release_window": RELEASE_WINDOW,
                       "merge_gap_steps": MERGE_GAP_STEPS},
        },
    }
    cfg_file.write_text(json.dumps(config, ensure_ascii=False, indent=1), encoding="utf-8")

    # outputs for the calibrate stage (2018)
    _write_stage_outputs(
        out_path, stage="calibrate", year=2018, events=events_2018, locations=locs_2018,
        frozen_commit=None,
        source="BattLeDIM 2018 SCADA + nominal L-TOWN.inp signatures",
        assumptions=[
            "2018 kalibrasyon koşusu (bilgi amaçlı); FP=0 kuralı 1-7 Ocak temiz pencerede",
            "Konum: 33 basınç ölçer artık deseni ile artık uzayına çevrilmiş tasarım imzaları (A=I−B, #208) kosinüs benzerliği",
        ],
    )
    # sensors_2018.csv.gz (K2/LoRaWAN input)
    sensors_info = write_sensors_2018_csv(raw_path, out_path)

    summary = {
        "config_path": str(cfg_file),
        "h_primary_summary": config["params"]["h_primary_summary"],
        "h_lorawan_summary": config["params"]["h_lorawan_summary"],
        "events_2018": len(events_2018),
        "clean_alarm_count": len(events_2018_clean),
        "post_repair_alarm_count_info": len(events_2018_post),
        "repairs_with_alarm_end_within_6h_info": repairs_stopped,
        "sensors_2018": sensors_info,
        "scale_min_max_pressure": config["calibration"]["oof_scale_min_max"]["pressure"],
        "scale_min_max_flow": config["calibration"]["oof_scale_min_max"]["flow"],
    }
    return summary


def _write_stage_outputs(
    out_path: Path,
    *,
    stage: str,
    year: int,
    events: Sequence[dict[str, Any]],
    locations: Sequence[dict[str, Any]],
    frozen_commit: str | None,
    source: str,
    assumptions: Sequence[str],
    events_if: Sequence[dict[str, Any]] | None = None,
    locations_if: Sequence[dict[str, Any]] | None = None,
) -> dict[str, str]:
    meta_alarms = _meta("alarm/v1", stage, source, assumptions, frozen_commit=frozen_commit)
    meta_alarms["_year"] = year
    alarms_payload = build_alarms_payload(events, meta_alarms)
    alarms_payload["meta"]["stage"] = stage
    if frozen_commit is not None:
        alarms_payload["meta"]["frozen_commit"] = frozen_commit
    alarms_path = out_path / f"alarms_{stage}.json"
    alarms_path.write_text(json.dumps(alarms_payload, ensure_ascii=False, indent=1), encoding="utf-8")

    meta_loc = _meta("location/v1", stage, source, assumptions, frozen_commit=frozen_commit)
    loc_payload = build_locations_payload(locations, meta_loc)
    loc_path = out_path / f"locations_{stage}.json"
    loc_path.write_text(json.dumps(loc_payload, ensure_ascii=False, indent=1), encoding="utf-8")
    out = {"alarms": str(alarms_path), "locations": str(loc_path)}
    if events_if is not None and locations_if is not None:
        meta_if = _meta("alarm/v1", stage, source + " (IsolationForest baseline)", assumptions, frozen_commit=frozen_commit)
        meta_if["_year"] = year
        if_payload = build_alarms_payload(events_if, meta_if)
        if_payload["meta"]["stage"] = stage
        if_payload["meta"]["method"] = "iforest"
        if frozen_commit is not None:
            if_payload["meta"]["frozen_commit"] = frozen_commit
        if_path = out_path / f"alarms_{stage}_iforest.json"
        if_path.write_text(json.dumps(if_payload, ensure_ascii=False, indent=1), encoding="utf-8")
        out["alarms_iforest"] = str(if_path)
    return out


# ---------------------------------------------------------------------------
# Single 2019 evaluation run
# ---------------------------------------------------------------------------

def eval_2019(
    raw: str | Path | None = None,
    out: str | Path | None = None,
    cfg_path: str | Path | None = None,
) -> dict[str, Any]:
    """Frozen-config single run on 2019 + official scoring (must run after freeze commit)."""
    raw_path = lt.raw_dir(raw)
    out_path = lt.data_dir(out)
    cfg_file = config_path(cfg_path)
    frozen_commit = frozen_commit_hash(cfg_file)
    cfg = load_frozen_config(cfg_file)

    model = BaselineModel.from_dict(cfg["primary"])
    model.k = float(cfg["params"]["k"])

    scada = load_scada(2019, raw_path, stage="eval_2019")
    index = scada.pressures.index
    R = compute_residuals(model, scada.pressures, scada.flows, scada.levels)
    d = evidence_from_residuals(model, R)

    events = events_from_evidence(d, model.channels, model.k, model.h)
    for i, ev in enumerate(events, start=1):
        ev["alarm_id"] = f"A-{i:03d}"
    signatures = residual_space_signatures(
        model, load_signatures(out_path / "ltown_sensitivity.npz"), scada.pressure_names
    )
    locations = locate_events(events, d, scada.pressure_names, signatures)

    # --- IsolationForest baseline on the same residuals (threshold from 2018 clean window)
    scada18 = load_scada(2018, raw_path, stage="train")
    m_clean = clean_window_mask(scada18.pressures.index)
    R18 = compute_residuals(model, scada18.pressures, scada18.flows, scada18.levels)
    # clean-window residuals from the frozen model (in-sample-free? IF threshold = max score on that window)
    R18_clean = R18[m_clean]
    events_if = iforest_events(R18_clean, R, model, model.channels)
    locations_if = locate_events(events_if, d, scada.pressure_names, signatures)

    # --- official scoring (2019_Leakages.csv read only here, stage="eval_2019")
    leaks = scoring.load_leaks_2019(raw_path / "2019_Leakages.csv", stage="eval_2019")
    pipe_ids, topo_dist = scoring.load_default_topo()

    def _detections(evs: Sequence[dict[str, Any]], locs: Sequence[dict[str, Any]]) -> list[scoring.Detection]:
        return [scoring.Detection(loc["pipe_ids"][0], int(ev["start"])) for ev, loc in zip(evs, locs)]

    eval_cusum = scoring.evaluate(_detections(events, locations), leaks, pipe_ids, topo_dist, team="HidroMetrik K2")
    eval_if = scoring.evaluate(_detections(events_if, locations_if), leaks, pipe_ids, topo_dist,
                               team="HidroMetrik K2 (IF)")

    # rows order from build_benchmark_dict: refs, CUSUM official_23, CUSUM new_19, extras
    extra = [
        scoring.benchmark_row(eval_if, team="HidroMetrik K2 (IF)"),
        scoring.benchmark_row(scoring.summarize_subset(eval_if, leaks, scoring.SUBSET_NEW), team="HidroMetrik K2 (IF)"),
    ]
    payload = scoring.build_benchmark_dict(eval_cusum, leaks, frozen_commit=frozen_commit,
                                           team_label="HidroMetrik K2", extra_rows=extra)
    bench_path = out_path / "battledim_2019.json"
    scoring.write_benchmark_json(bench_path, payload)

    src_note = "BattLeDIM 2019 SCADA (single frozen run) + nominal L-TOWN.inp signatures"
    assumptions = [
        f"frozen_commit={frozen_commit} (configs/frozen_thresholds.json)",
        "Eşikler yalnız 2018'de seçildi ve 2019 koşusundan önce commit edildi",
        "Konum: 33 basınç ölçer artık deseni ile artık uzayına çevrilmiş tasarım imzaları (A=I−B, #208) kosinüs benzerliği (300 m topolojik pencere)",
        "IsolationForest kıyas modeli aynı artıklar üzerinde 1-7 Ocak 2018 eşiğiyle çalışır",
    ]
    _write_stage_outputs(
        out_path, stage="eval_2019", year=2019, events=events, locations=locations,
        frozen_commit=frozen_commit, source=src_note, assumptions=assumptions,
        events_if=events_if, locations_if=locations_if,
    )

    return {
        "frozen_commit": frozen_commit,
        "benchmark_path": str(bench_path),
        "cusum": {"alarms": len(events), "tp": eval_cusum["tp"], "fp": eval_cusum["fp"], "fn": eval_cusum["fn"],
                  "tpr": eval_cusum["tpr"], "score_eur": eval_cusum["score_eur"],
                  "delay_h_median": eval_cusum["delay_h_median"]},
        "iforest": {"alarms": len(events_if), "tp": eval_if["tp"], "fp": eval_if["fp"], "fn": eval_if["fn"],
                    "tpr": eval_if["tpr"], "score_eur": eval_if["score_eur"],
                    "delay_h_median": eval_if["delay_h_median"]},
        "rows": payload["rows"],
    }


# ---------------------------------------------------------------------------
# Second 2019 run after the localisation-space fix (#208) — preserves run 1
# ---------------------------------------------------------------------------

POST_LOC_FIX_KEY = "post_loc_fix_run2"


def rerun_loc_fix_2019(
    raw: str | Path | None = None,
    out: str | Path | None = None,
    cfg_path: str | Path | None = None,
) -> dict[str, Any]:
    """Rerun 2019 with residual-space signatures (A = I - B) and KEEP run 1 intact.

    Thresholds are NOT changed (``configs/frozen_thresholds.json`` stays as frozen);
    only the signature space used by :func:`locate_events` changed. The first-run
    rows in ``battledim_2019.json`` are left untouched; the new result is stored
    under ``post_loc_fix_run2`` as a separate "2. koşu" record.
    """
    raw_path = lt.raw_dir(raw)
    out_path = lt.data_dir(out)
    cfg_file = config_path(cfg_path)
    frozen_commit = frozen_commit_hash(cfg_file)
    cfg = load_frozen_config(cfg_file)

    model = BaselineModel.from_dict(cfg["primary"])
    model.k = float(cfg["params"]["k"])

    scada = load_scada(2019, raw_path, stage="eval_2019")
    R = compute_residuals(model, scada.pressures, scada.flows, scada.levels)
    d = evidence_from_residuals(model, R)
    events = events_from_evidence(d, model.channels, model.k, model.h)
    for i, ev in enumerate(events, start=1):
        ev["alarm_id"] = f"A-{i:03d}"

    signatures = residual_space_signatures(
        model, load_signatures(out_path / "ltown_sensitivity.npz"), scada.pressure_names
    )
    locations = locate_events(events, d, scada.pressure_names, signatures)

    scada18 = load_scada(2018, raw_path, stage="train")
    m_clean = clean_window_mask(scada18.pressures.index)
    R18 = compute_residuals(model, scada18.pressures, scada18.flows, scada18.levels)
    events_if = iforest_events(R18[m_clean], R, model, model.channels)
    locations_if = locate_events(events_if, d, scada.pressure_names, signatures)

    leaks = scoring.load_leaks_2019(raw_path / "2019_Leakages.csv", stage="eval_2019")
    pipe_ids, topo_dist = scoring.load_default_topo()

    def _detections(evs: Sequence[dict[str, Any]], locs: Sequence[dict[str, Any]]) -> list[scoring.Detection]:
        return [scoring.Detection(loc["pipe_ids"][0], int(ev["start"])) for ev, loc in zip(evs, locs)]

    eval_cusum = scoring.evaluate(_detections(events, locations), leaks, pipe_ids, topo_dist, team="HidroMetrik K2")
    eval_if = scoring.evaluate(_detections(events_if, locations_if), leaks, pipe_ids, topo_dist,
                               team="HidroMetrik K2 (IF)")

    suffix = " — 2. koşu (konum uzayı düzeltmesi #208; eşikler değiştirilmedi)"
    rows: list[dict[str, Any]] = []
    for ev_res, team in ((eval_cusum, "HidroMetrik K2"), (eval_if, "HidroMetrik K2 (IF)")):
        for res in (ev_res, scoring.summarize_subset(ev_res, leaks, scoring.SUBSET_NEW)):
            row = scoring.benchmark_row(res, team=team)
            row["source"] = str(row.get("source", "")) + suffix
            rows.append(row)

    bench_path = out_path / "battledim_2019.json"
    payload = json.loads(bench_path.read_text(encoding="utf-8")) if bench_path.exists() else {"rows": []}
    payload[POST_LOC_FIX_KEY] = {
        "meta": {
            "schema": "benchmark_run/v1",
            "generated_at": lt.generated_at(),
            "git_commit": lt.git_commit(),
            "data_kind": "benchmark",
            "source": "BattLeDIM 2019 SCADA — 2. koşu: locate_events imzaları Ridge artık uzayına (A=I−B) çevrildi",
            "stage": "eval_2019",
            "assumptions": [
                f"frozen_commit={frozen_commit} (configs/frozen_thresholds.json — eşikler 1. koşu ile aynı, değiştirilmedi)",
                "Tek değişiklik: konum imzaları ev_sig=(dp@A.T)/scale, A=I−B (#208); alarm zamanları/sayısı 1. koşu ile aynıdır",
                "1. koşu satırları (battledim_2019.json rows) silinmedi; bu kayıt ayrı 2. koşudur",
            ],
            "frozen_commit": frozen_commit,
        },
        "rows": rows,
        "note": (
            "Hata düzeltmesi sonrası 2. koşu (#208): locate_events artık ölçekli Ridge artığı ile aynı uzaydaki "
            "imzaları (A=I−B) kosinüsle kıyaslar. Eşikler 0457745'te dondurulmuş haliyle değiştirilmedi."
        ),
    }
    scoring.write_benchmark_json(bench_path, payload)

    _write_stage_outputs(
        out_path, stage="eval_2019", year=2019, events=events, locations=locations,
        frozen_commit=frozen_commit,
        source="BattLeDIM 2019 SCADA (2. koşu: konum uzayı düzeltmesi #208) + nominal L-TOWN.inp imzaları",
        assumptions=[
            f"frozen_commit={frozen_commit}",
            "Konum: residual-space imzalar (A=I−B, #208) + kosinüs benzerliği (300 m topolojik pencere)",
            "Alarm zamanları ve sayısı 1. koşu ile aynıdır (eşikler değiştirilmedi)",
        ],
        events_if=events_if, locations_if=locations_if,
    )

    return {
        "frozen_commit": frozen_commit,
        "benchmark_path": str(bench_path),
        "cusum": {"alarms": len(events), "tp": eval_cusum["tp"], "fp": eval_cusum["fp"], "fn": eval_cusum["fn"],
                  "tpr": eval_cusum["tpr"], "score_eur": eval_cusum["score_eur"],
                  "delay_h_median": eval_cusum["delay_h_median"]},
        "iforest": {"alarms": len(events_if), "tp": eval_if["tp"], "fp": eval_if["fp"], "fn": eval_if["fn"],
                    "tpr": eval_if["tpr"], "score_eur": eval_if["score_eur"],
                    "delay_h_median": eval_if["delay_h_median"]},
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# LoRaWAN hook (Z3): evaluate frozen thresholds on delivered data, 2018 only
# ---------------------------------------------------------------------------

LORAWAN_EVENT_WINDOW_H = 168  # 7 days before the known repair time (assumption)
_LORAWAN_CACHE: dict[str, Any] = {}


def _repair_windows(repairs: Sequence[dict[str, Any]]) -> list[tuple[pd.Timestamp, pd.Timestamp, str]]:
    return [(r["end"] - pd.Timedelta(hours=LORAWAN_EVENT_WINDOW_H), r["end"], r["link_id"]) for r in repairs]


def _events_to_steps(events: Sequence[dict[str, Any]], start_ts: pd.Timestamp) -> list[tuple[int, int | None]]:
    return [(int(ev["start"]), None if ev["end"] is None else int(ev["end"])) for ev in events]


def _repairs_as_steps(repairs: Sequence[dict[str, Any]], start_ts: pd.Timestamp) -> list[tuple[int, int, str]]:
    out = []
    for r in repairs:
        end_step = int(round((r["end"] - start_ts).total_seconds() / (scoring.STEP_MINUTES * 60)))
        w_steps = LORAWAN_EVENT_WINDOW_H * 60 // scoring.STEP_MINUTES
        out.append((end_step - w_steps, end_step, r["link_id"]))
    return out


def _implausible_pos(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.minimum(x, y)


def _upsample_delivered_to_5min(wide: pd.DataFrame) -> pd.DataFrame:
    """Delivered wide table (interval grid, NaN=lost) → 5-min grid, NaN preserved."""
    wide = wide.sort_index()
    n = len(wide)
    if n == 0:
        return wide
    diffs = wide.index.to_series().diff().dropna()
    if len(diffs) == 0:
        k = 1
    else:
        step_min = float(diffs.dt.total_seconds().median()) / 60.0
        k = max(1, int(round(step_min / scoring.STEP_MINUTES)))
    vals = wide.to_numpy(dtype=np.float64)
    rep = np.repeat(vals, k, axis=0)
    grid = pd.date_range(wide.index[0], periods=len(rep), freq=f"{scoring.STEP_MINUTES}min")
    return pd.DataFrame(rep, index=grid, columns=wide.columns)


def _pressure_only_detector(cfg: dict[str, Any]) -> tuple[BaselineModel, int, int]:
    lw = cfg["lorawan"]
    model = BaselineModel.from_dict(lw["model"])
    p = lw["params"]
    model.k = float(p["k"])
    release_steps = int(p.get("release_steps", RELEASE_STEPS))
    release_window = int(p.get("release_window", RELEASE_WINDOW))
    return model, release_steps, release_window


def _run_pressure_detector_on_frame(
    model: BaselineModel,
    release_steps: int,
    release_window: int,
    pressures_5min: pd.DataFrame,
) -> tuple[list[dict[str, Any]], np.ndarray]:
    """Run frozen pressure-only CUSUM on a 5-min pressure frame (NaN preserved)."""
    R = compute_residuals(model, pressures_5min, None)
    d = evidence_from_residuals(model, R)
    eps = cusum_episodes(d, model.k, model.h, release_steps=release_steps, release_window=release_window)
    events = merge_episodes(eps, model.channels)
    for ev in events:
        ev["method"] = "cusum"
    return events, d


def _full_2018_pressures(raw: str | Path | None = None, out: str | Path | None = None) -> pd.DataFrame:
    """The complete 5-min 2018 pressure table (for the lossless reference run)."""
    raw_path = lt.raw_dir(raw)
    out_path = lt.data_dir(out)
    csv_gz = out_path / SENSORS_2018_FILENAME
    if csv_gz.exists():
        long = pd.read_csv(csv_gz, compression="gzip", parse_dates=["timestamp"])
        wide = long.pivot(index="timestamp", columns="sensor_id", values="value").sort_index()
        wide.columns.name = None
        return wide
    scada = load_scada(2018, raw_path, stage="train")
    return scada.pressures


def _lorawan_reference(
    raw: str | Path | None = None,
    out: str | Path | None = None,
    cfg_path: str | Path | None = None,
) -> dict[str, Any]:
    """Lossless 5-min reference events for the pressure-only frozen detector (2018 only)."""
    key = f"{lt.raw_dir(raw)}|{config_path(cfg_path)}"
    if key in _LORAWAN_CACHE:
        return _LORAWAN_CACHE[key]
    cfg = load_frozen_config(cfg_path)
    model, release_steps, release_window = _pressure_only_detector(cfg)
    pressures = _full_2018_pressures(raw, out)
    # columns must match the frozen pressure-only channel order
    pressures = pressures.reindex(columns=model.channels)
    events, d = _run_pressure_detector_on_frame(model, release_steps, release_window, pressures)
    sig = residual_space_signatures(
        model, load_signatures(lt.data_dir(out) / "ltown_sensitivity.npz"), model.channels
    )
    locs = locate_events(events, d, model.channels, sig)
    repairs = load_fixed_repairs_2018(raw)
    ref = {
        "start_ts": pressures.index[0],
        "events": events,
        "locs": locs,
        "repairs": repairs,
        "topo_pipes": scoring.load_default_topo()[0],
        "topo_dist": scoring.load_default_topo()[1],
    }
    _LORAWAN_CACHE[key] = ref
    return ref


def _x_topo_lookup(pipe_a: str, pipe_b: str, pipe_ids: Sequence[str], dist: np.ndarray) -> float:
    if pipe_a == pipe_b:
        return 0.0
    try:
        i = pipe_ids.index(pipe_a)
        j = pipe_ids.index(pipe_b)
    except ValueError:
        return math.inf
    return float(dist[i, j])


def lorawan_eval(
    df: pd.DataFrame,
    *,
    raw: str | Path | None = None,
    out: str | Path | None = None,
    cfg_path: str | Path | None = None,
) -> dict[str, Any]:
    """Evaluate the frozen K2 pressure-only detector on LoRaWAN-delivered data.

    Signature for ``src/ml/lorawan_sim.py::run(sensors, detector=f)``:
    ``df`` columns ``timestamp``, ``sensor_id``, ``value`` (NaN = lost packet),
    ``arrival`` (NaT = lost). Thresholds and model come ONLY from
    ``configs/frozen_thresholds.json`` (2018 calibration); evaluation uses ONLY
    the 2018 repair report ``2018_Fixed_Leakages_Report.txt`` — 2019 is never
    touched.

    Definition (documented in the LoRaWAN table assumptions):
      * Events: the 10 fixed 2018 leaks; known label = repair time ``endTime``
        and pipe ``linkID``. Evaluation window = ``[endTime - 168 h, endTime]``.
      * An event is *detected* if an alarm event starts inside its window and
        the top-1 localized pipe is within 300 m topologically (``x_topo``) of
        the repaired pipe.
      * ``tpr`` = detected / evaluated events.
      * ``delay_h_median`` = median over events detected in BOTH the delivered
        table and the lossless 5-min reference run of
        ``(alarm start in delivered - alarm start in reference)`` hours.
      * ``fp`` = number of delivered alarm events that match none of the 10
        event windows (start outside every window, or localized > 300 m away).
        Note: 2018 also contains unrepaired background leaks, so absolute FP
        is an upper bound; compare scenarios relatively.
    """
    if not {"timestamp", "sensor_id", "value"} <= set(df.columns):
        raise ValueError("lorawan_eval expects columns timestamp, sensor_id, value[, arrival]")
    cfg = load_frozen_config(cfg_path)
    model, release_steps, release_window = _pressure_only_detector(cfg)
    ref = _lorawan_reference(raw, out, cfg_path)
    pipe_ids = ref["topo_pipes"]
    topo_dist = ref["topo_dist"]
    repairs = ref["repairs"]

    sub = df[["timestamp", "sensor_id", "value"]].copy()
    sub["timestamp"] = pd.to_datetime(sub["timestamp"])
    sub["value"] = pd.to_numeric(sub["value"], errors="coerce")
    wide = sub.pivot(index="timestamp", columns="sensor_id", values="value").sort_index()
    wide = wide.reindex(columns=model.channels)
    pressures_5min = _upsample_delivered_to_5min(wide)
    if pressures_5min.index[0] != ref["start_ts"]:
        # keep the reference calendar alignment (first 5-min step of 2018)
        pressures_5min = pressures_5min.copy()
        pressures_5min.index = pd.date_range(ref["start_ts"], periods=len(pressures_5min), freq="5min")

    events, d = _run_pressure_detector_on_frame(model, release_steps, release_window, pressures_5min)
    sig = residual_space_signatures(
        model, load_signatures(lt.data_dir(out) / "ltown_sensitivity.npz"), model.channels
    )
    locs = locate_events(events, d, model.channels, sig)

    T = len(pressures_5min)
    # window steps relative to 2018-01-01 00:00
    windows = _repairs_as_steps(repairs, ref["start_ts"])
    ref_steps = _events_to_steps(ref["events"], ref["start_ts"])
    ref_locs = ref["locs"]
    steps = _events_to_steps(events, ref["start_ts"])
    top_pipes = [loc["pipe_ids"][0] for loc in locs]
    ref_top_pipes = [loc["pipe_ids"][0] for loc in ref_locs]

    def _match_event(ev_steps, ev_pipes, w_start: int, w_end: int, leak_pipe: str) -> tuple[int, float] | None:
        """Earliest alarm with start in [w_start, w_end] and x_topo(top_pipe, leak_pipe) <= 300."""
        best: tuple[int, float] | None = None
        for (s, _e), p in zip(ev_steps, ev_pipes):
            if s < w_start or s > w_end:
                continue
            x = _x_topo_lookup(p, leak_pipe, pipe_ids, topo_dist)
            if x <= scoring.SP_XMAX:
                if best is None or s < best[0]:
                    best = (int(s), x)
        return best

    n_eval = 0
    detected = 0
    delays: list[float] = []
    matched_pairs: list[tuple[int, int, str, float]] = []
    for w_start, w_end, leak_pipe in windows:
        if w_end >= T:
            continue  # repair time outside delivered span (partial table)
        n_eval += 1
        d_hit = _match_event(steps, top_pipes, w_start, w_end, leak_pipe)
        if d_hit is None:
            continue
        detected += 1
        r_hit = _match_event(ref_steps, ref_top_pipes, w_start, w_end, leak_pipe)
        if r_hit is not None:
            delays.append((d_hit[0] - r_hit[0]) * scoring.STEP_MINUTES / 60.0)
        matched_pairs.append((d_hit[0], w_end, leak_pipe, d_hit[1]))

    # FP: delivered alarm events that match none of the evaluated windows
    fp = 0
    for (s, _e), p in zip(steps, top_pipes):
        ok = False
        for w_start, w_end, leak_pipe in windows:
            if w_start <= s <= w_end and _x_topo_lookup(p, leak_pipe, pipe_ids, topo_dist) <= scoring.SP_XMAX:
                ok = True
                break
        if not ok:
            fp += 1

    tpr = (detected / n_eval) if n_eval else 0.0
    delay_med = float(np.median(delays)) if delays else None
    return {
        "tpr": round(float(tpr), 4),
        "delay_h_median": None if delay_med is None else round(delay_med, 4),
        "fp": int(fp),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="HidroMetrik K2 detection pipeline")
    ap.add_argument("action", choices=["calibrate", "eval-2019", "sensors", "rerun-loc-fix"], help="stage to run")
    ap.add_argument("--raw-dir", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--config", default=None)
    args = ap.parse_args(argv)
    if args.action == "calibrate":
        info = calibrate_k2(args.raw_dir, args.out_dir, args.config)
        print(json.dumps(info, ensure_ascii=False, indent=1))
        return 0
    if args.action == "sensors":
        info = write_sensors_2018_csv(args.raw_dir, args.out_dir)
        print(json.dumps(info, ensure_ascii=False, indent=1))
        return 0
    if args.action == "rerun-loc-fix":
        info = rerun_loc_fix_2019(args.raw_dir, args.out_dir, args.config)
        print(json.dumps({k: v for k, v in info.items() if k != "rows"}, ensure_ascii=False, indent=1))
        for r in info["rows"]:
            print(" ", json.dumps(r, ensure_ascii=False))
        return 0
    info = eval_2019(args.raw_dir, args.out_dir, args.config)
    print(json.dumps({k: v for k, v in info.items() if k != "rows"}, ensure_ascii=False, indent=1))
    for r in info["rows"]:
        print(" ", json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
