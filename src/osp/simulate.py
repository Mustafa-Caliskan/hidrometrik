"""Sizinti ve sizintisiz gun simulasyonlari (yalniz nominal L-TOWN.inp).

design : nominal model, her borunun ORTASINDA 6 m3/sa sizinti -> yerlesim ve konum bulma yalniz bunu gorur
test_k : puruzluluk ve talebi +-%10 oynatilmis model, boruda RASTGELE nokta -> yalniz sinav
Calistir: HIDROMETRIK_RAW_DIR=... python -m src.osp.simulate
"""
from __future__ import annotations

import os
import tempfile
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import wntr

from src.osp.common import RATES, inp_path, sim_path

DESIGN_RATE, N_TEST, N_DAYS = 6.0, 3, 300
NODE_SD, COMMON_SD = 0.10, 0.02


def init_worker() -> None:
    """EPANET gecici dosyalarini TMP'ye yaziyor; ortak TMP paralel kosularda sonucu sessizce bozuyor."""
    d = tempfile.mkdtemp(prefix="epanet_")
    os.environ["TMP"] = os.environ["TEMP"] = os.environ["TMPDIR"] = d
    tempfile.tempdir = d


def build(seed: int):
    wn = wntr.network.WaterNetworkModel(str(inp_path()))
    wn.options.time.duration = 24 * 3600 - 300
    wn.options.hydraulic.accuracy = 1e-4
    wn.options.hydraulic.trials = 500
    if seed:
        r = np.random.default_rng(seed)
        for _, p in wn.pipes():
            p.roughness *= r.uniform(0.9, 1.1)
        for _, j in wn.junctions():
            c = r.uniform(0.9, 1.1)
            for d in j.demand_timeseries_list:
                d.base_value *= c
    return wn


def add_leak(wn, pipe: str, at: float, rate_m3h: float):
    wn = wntr.morph.split_pipe(wn, pipe, "LEAK_PIPE", "LEAK_NODE", split_at_point=at)
    wn.add_pattern("leak_const", [1.0])
    d = wn.get_node("LEAK_NODE").demand_timeseries_list
    d.clear()
    d.append((rate_m3h / 3600, "leak_const", "leak"))
    return wn


def perturb_day(wn, seed):
    r = np.random.default_rng(seed)
    common = r.normal(1, COMMON_SD)
    for _, j in wn.junctions():
        c = max(0, common * r.normal(1, NODE_SD))
        for d in j.demand_timeseries_list:
            d.base_value *= c
    return wn


def run_series(wn, nodes) -> np.ndarray:
    """288 x dugum basinc (m). Yakinsamayan kosu NaN doner."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t, warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try:
            s = wntr.sim.EpanetSimulator(wn).run_sim(file_prefix=os.path.join(t, "s"))
        except Exception:
            return np.full((288, len(nodes)), np.nan)
    if any("converge" in str(x.message) for x in w):
        return np.full((288, len(nodes)), np.nan)
    return s.node["pressure"][nodes].to_numpy()


def _job(a):
    kind, seed, x, y, z = a
    wn = build(seed)
    nodes = wn.junction_name_list
    if kind == "leak":
        wn = add_leak(wn, x, y, z)
    elif kind == "day":
        wn = perturb_day(wn, [seed, x])
    p = run_series(wn, nodes)
    return np.stack([p.mean(0), p[24:60].mean(0)]).astype("f4")  # gunluk, 02:00-05:00


def main() -> None:
    wn = build(0)
    pipes, nk = wn.pipe_name_list, N_TEST + 1
    at = np.random.default_rng(7).uniform(0.05, 0.95, (N_TEST, len(pipes)))
    jobs = [("base", k, 0, 0, 0) for k in range(nk)]
    jobs += [("day", k, g, 0, 0) for k in range(nk) for g in range(N_DAYS)]
    jobs += [("leak", 0, p, 0.5, DESIGN_RATE) for p in pipes]
    jobs += [("leak", k + 1, p, at[k, i], q) for k in range(N_TEST) for q in RATES for i, p in enumerate(pipes)]
    with ProcessPoolExecutor(16, initializer=init_worker) as ex:
        P = np.array(list(ex.map(_job, jobs, chunksize=20)))
    bad = int(np.isnan(P).any((1, 2)).sum())
    print(len(jobs), "kosu, gecersiz", bad)
    assert bad == 0
    P = P.transpose(1, 0, 2)  # pencere, kosu, dugum
    base, i = P[:, :nk], nk + nk * N_DAYS
    days = base[:, :, None] - P[:, nk:i].reshape(2, nk, N_DAYS, -1)
    design = base[:, :1] - P[:, i:i + len(pipes)]
    test = base[:, 1:, None, None] - P[:, i + len(pipes):].reshape(2, N_TEST, len(RATES), len(pipes), -1)
    np.savez_compressed(sim_path(), days=days, design=design, test=test, pipes=pipes, nodes=wn.junction_name_list)


if __name__ == "__main__":
    main()
