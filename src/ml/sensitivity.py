"""Design leak pressure-drop signatures on the nominal L-TOWN.inp (WNTR/EPANET).

Gate G1 helper for K2/K3 localization ("300 m search zone + top-3 pipes").

Method
------
* Nominal ``L-TOWN.inp`` only (never ``L-TOWN_Real.inp``; guarded by
  :mod:`src.ml.guards`).
* One single-period steady-state snapshot (EPANET ``Duration 0``) at the model
  start (midnight demand pattern, tank T1 at its initial level). The baseline
  snapshot matches the 2018-01-01 00:00 SCADA pressure at n1 within ~0.04 m.
* For every one of the 905 pipes a virtual junction is inserted at the pipe
  midpoint (two half-length pipes) with a demand of ``DESIGN_RATE_M3H = 6.0``
  m3/h (the design leak size used in BattLeDIM-type studies). The pressure
  drop ``dp = p_baseline - p_leak`` is recorded at the 33 pressure sensors.
* Output ``data/processed/ltown_sensitivity.npz``: ``pipes`` (905), ``sensors``
  (33), ``dp_m`` (905 x 33, metres per 6 m3/h leak), ``design_rate_m3h``.

Workers run EPANET in isolated temporary directories (WNTR parallel temp-file
collision warning from Nazire's experiment: every process gets its own TMP).

CLI::

    HIDROMETRIK_RAW_DIR=/path/to/battledim python -m src.ml.sensitivity
"""
from __future__ import annotations

import argparse
import os
import tempfile
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from src.ml import ltown_topology as lt
from src.ml.guards import assert_allowed_path

SIGNATURE_FILENAME = "ltown_sensitivity.npz"
DESIGN_RATE_M3H = 6.0

_INP_PATH: str = ""
_SENSOR_IDS: list[str] = []
_TMP_DIR: str = ""


def _init_worker(inp_path: str, sensor_ids: list[str]) -> None:
    global _INP_PATH, _SENSOR_IDS, _TMP_DIR
    warnings.filterwarnings("ignore")
    _INP_PATH = inp_path
    _SENSOR_IDS = list(sensor_ids)
    base = tempfile.gettempdir()
    tmp = Path(base) / f"hidrometrik_epanet_{os.getpid()}"
    tmp.mkdir(parents=True, exist_ok=True)
    _TMP_DIR = str(tmp)
    os.environ["TMP"] = os.environ["TEMP"] = _TMP_DIR
    tempfile.tempdir = _TMP_DIR


def _run_snapshot(inp_path: str, pipe_id: str | None, rate_m3h: float, sensor_ids: list[str]) -> np.ndarray:
    """One single-period EPANET snapshot; optional virtual leak at a pipe midpoint.

    ``run_sim(file_prefix=...)`` must be a unique path per call: WNTR's default
    prefix 'temp' writes ``temp.inp/.bin/.rpt`` into the shared working
    directory, which collides between processes (Nazire's WNTR parallel warning).
    """
    import wntr

    tmp_dir = _TMP_DIR or tempfile.gettempdir()
    prefix = os.path.join(tmp_dir, f"run_{os.getpid()}_{pipe_id or 'base'}")
    wn = wntr.network.WaterNetworkModel(inp_path)
    wn.options.time.duration = 0
    if pipe_id is not None:
        pipe = wn.get_link(pipe_id)
        u, v = pipe.start_node_name, pipe.end_node_name
        nu, nv = wn.get_node(u), wn.get_node(v)
        mid = f"LEAK_{pipe_id}"

        def _node_elev(nd: Any) -> float:
            # reservoirs: .elevation is None and .head carries the hydraulic head
            e = getattr(nd, "elevation", None)
            if e is None:
                e = getattr(nd, "head", None)
            return float(e) if e is not None else 0.0

        elev = 0.5 * (_node_elev(nu) + _node_elev(nv))
        cx = 0.5 * (nu.coordinates[0] + nv.coordinates[0])
        cy = 0.5 * (nu.coordinates[1] + nv.coordinates[1])
        length = float(pipe.length)
        diameter = float(pipe.diameter)
        roughness = float(pipe.roughness)
        minor_loss = float(pipe.minor_loss)
        status = str(pipe.initial_status).upper()
        wn.remove_link(pipe_id)
        wn.add_junction(mid, base_demand=rate_m3h / 3600.0, elevation=float(elev), coordinates=(float(cx), float(cy)))
        wn.add_pipe(f"{pipe_id}_a", u, mid, length=length / 2, diameter=diameter, roughness=roughness,
                    minor_loss=minor_loss, initial_status=status)
        wn.add_pipe(f"{pipe_id}_b", mid, v, length=length / 2, diameter=diameter, roughness=roughness,
                    minor_loss=minor_loss, initial_status=status)
    res = wntr.sim.EpanetSimulator(wn).run_sim(file_prefix=prefix)
    p = res.node["pressure"].iloc[0]
    return p.loc[sensor_ids].to_numpy(dtype=np.float64)


def _leak_job(pipe_id: str) -> tuple[str, np.ndarray]:
    warnings.filterwarnings("ignore")
    try:
        p = _run_snapshot(_INP_PATH, pipe_id, DESIGN_RATE_M3H, _SENSOR_IDS)
        return pipe_id, p
    except Exception:  # pragma: no cover - defensive per-pipe failure marker
        return pipe_id, np.full(len(_SENSOR_IDS), np.nan)


def build_signatures(
    raw: str | Path | None = None,
    out: str | Path | None = None,
    *,
    rate_m3h: float = DESIGN_RATE_M3H,
    workers: int | None = None,
) -> dict[str, Any]:
    """Compute the 905 x 33 design pressure-drop signature matrix."""
    raw_path = lt.raw_dir(raw)
    out_path = lt.data_dir(out)
    out_path.mkdir(parents=True, exist_ok=True)
    inp = assert_allowed_path(raw_path / lt.NOMINAL_INP, stage="osp")
    sensors = lt.load_pressure_sensor_ids(raw_path)
    parsed = lt.parse_inp(inp)
    pipes = [p["id"] for p in parsed["pipes"]]

    base = _run_snapshot(str(inp), None, 0.0, sensors)
    if not np.all(np.isfinite(base)):
        raise RuntimeError("baseline snapshot has non-finite pressures")

    workers = workers or max(1, min((os.cpu_count() or 2) - 2, 10))
    t0 = time.perf_counter()
    dp = np.empty((len(pipes), len(sensors)), dtype=np.float64)
    failures: list[str] = []
    if workers <= 1:
        _init_worker(str(inp), sensors)
        results = [_leak_job(pid) for pid in pipes]
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker,
                                 initargs=(str(inp), sensors)) as ex:
            results = list(ex.map(_leak_job, pipes, chunksize=16))
    for k, (pid, p_leak) in enumerate(results):
        if not np.all(np.isfinite(p_leak)):
            failures.append(pid)
            dp[k, :] = np.nan
        else:
            dp[k, :] = base - p_leak
    elapsed = time.perf_counter() - t0
    if failures:
        raise RuntimeError(f"EPANET snapshot failed for {len(failures)} pipes: {failures[:5]}")

    npz_path = out_path / SIGNATURE_FILENAME
    np.savez_compressed(
        npz_path,
        pipes=np.array(pipes, dtype="<U8"),
        sensors=np.array(sensors, dtype="<U8"),
        dp_m=dp.astype(np.float64),
        design_rate_m3h=np.array(rate_m3h, dtype=np.float64),
    )
    return {
        "npz_path": str(npz_path),
        "pipes": pipes,
        "sensors": sensors,
        "dp_m": dp,
        "design_rate_m3h": rate_m3h,
        "elapsed_s": round(elapsed, 2),
        "workers": workers,
    }


def load_signatures(path: str | Path | None = None) -> dict[str, Any]:
    p = Path(path) if path is not None else lt.data_dir() / SIGNATURE_FILENAME
    with np.load(p, allow_pickle=False) as z:
        return {
            "pipes": [str(x) for x in z["pipes"]],
            "sensors": [str(x) for x in z["sensors"]],
            "dp_m": z["dp_m"].astype(np.float64),
            "design_rate_m3h": float(z["design_rate_m3h"]),
        }


def localize_pipe(
    evidence_pressure: np.ndarray,
    signatures: dict[str, Any],
    *,
    top_k: int = 3,
) -> dict[str, Any]:
    """Rank candidate pipes by cosine similarity of the observed pressure-drop pattern.

    ``evidence_pressure`` is a vector aligned with ``signatures["sensors"]``;
    positive values mean "observed pressure lower than predicted".
    Returns ``{pipe_ids, pipe_scores, center_node}``; ``pipe_scores`` are cosine
    similarities in [-1, 1] (higher = better).
    """
    sensors = signatures["sensors"]
    pipes = signatures["pipes"]
    dp = signatures["dp_m"]
    obs = np.asarray(evidence_pressure, dtype=np.float64).reshape(-1)
    if obs.shape[0] != len(sensors):
        raise ValueError(f"evidence vector has {obs.shape[0]} entries, expected {len(sensors)} sensors")
    obs_filled = np.where(np.isfinite(obs), obs, 0.0)
    obs_norm = float(np.linalg.norm(obs_filled))
    if obs_norm <= 1e-12:
        top_idx = np.arange(min(top_k, len(pipes)))
        scores = np.zeros(len(pipes))
    else:
        sig_norms = np.linalg.norm(dp, axis=1)
        denom = np.where(sig_norms > 1e-12, sig_norms * obs_norm, np.inf)
        scores = (dp @ obs_filled) / denom
        scores = np.where(np.isfinite(scores), scores, -1.0)
        top_idx = np.argsort(-scores)[:top_k]
    positive = np.where(np.isfinite(obs), obs, -np.inf)
    center_idx = int(np.argmax(positive))
    return {
        "pipe_ids": [pipes[int(i)] for i in top_idx],
        "pipe_scores": [round(float(scores[int(i)]), 4) for i in top_idx],
        "center_node": sensors[center_idx],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build L-TOWN design leak pressure-drop signatures")
    ap.add_argument("--raw-dir", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--workers", type=int, default=None)
    args = ap.parse_args(argv)
    res = build_signatures(args.raw_dir, args.out_dir, workers=args.workers)
    print("wrote", res["npz_path"], f"({res['elapsed_s']} s, {res['workers']} workers)")
    print("dp_m shape", res["dp_m"].shape, "median max drop per pipe (m):",
          round(float(np.median(res["dp_m"].max(axis=1))), 4))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
