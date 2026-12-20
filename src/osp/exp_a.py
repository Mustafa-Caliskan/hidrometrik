"""Deney A: 33/16/8 olcer x rastgele / kapsama / kapsama + ayirt etme -> osp_exp_a.json."""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from src.osp.common import DRIFT, N_SAMPLES, RATES, WINDOWS, meta, official_sensors, sim_path, topo_distance, write_json
from src.osp.placement import coverage, hybrid, match, whitener

KS, NOISES, N_RANDOM, N_REP = (8, 16, 33), (0.01, 0.02, 0.05, 0.1, 0.25), 100, 10
MAIN = ("daily", 0.05)  # ana tablo: bastan secildi
FALSE_ALARM = 0.01      # sizintisiz nominal gunlerde gunluk oran
# Mustafa'nin gurultusuz on deneyinden gelen yerlesimler (#143), kiyas satiri
EXTERNAL = {"external_hyb8": "n9 n641 n126 n275 n459 n108 n738 n670".split(),
            "external_det8": "n218 n486 n275 n130 n738 n306 n670 n502".split()}


def noise_sd(window: str, noise_m: float) -> float:
    return float(np.hypot(DRIFT, noise_m / np.sqrt(N_SAMPLES[window])))


def evaluate(d, sensors, sd, dist, seed, lost=0):
    """Debi basina [yakalanan, 300 m isabet, 300 m top-3] ve oynatilmis modelde yanlis alarm."""
    r = np.random.default_rng(seed)
    s = list(r.permutation(sensors)[: len(sensors) - lost])
    sig, n = d["design"][:, s], len(d["design"])
    W = whitener(np.cov(d["days"][0][:, s], rowvar=False).reshape(len(s), -1) + sd**2 * np.eye(len(s)))
    score = lambda x: match(x + r.normal(0, sd, x.shape), sig, W)
    thr = np.quantile(score(np.repeat(d["days"][0][:, s], 10, 0)).max(1), 1 - FALSE_ALARM)
    out, fa = np.zeros((len(RATES), 3)), []
    for k in range(d["test"].shape[0]):
        day = d["days"][k + 1][:, s]
        fa.append((score(np.repeat(day, 10, 0)).max(1) > thr).mean())
        for q in range(len(RATES)):
            P = score(d["test"][k, q][:, s] + day[r.integers(0, len(day), n)])
            top = np.argpartition(-P, 3, axis=1)[:, :3]
            hit = P.max(1) > thr
            near = dist[np.arange(n), P.argmax(1)] <= 300
            out[q] += [hit.mean(), (hit & near).mean(), (hit & (dist[np.arange(n)[:, None], top] <= 300).any(1)).mean()]
    return out / d["test"].shape[0], float(np.mean(fa))


def config(a):
    wi, noise = a
    window = WINDOWS[wi]
    z = np.load(sim_path())
    d = {k: z[k][wi] for k in ("days", "design", "test")}
    d["design"] = d["design"].reshape(len(z["pipes"]), -1)
    nodes, dist = list(z["nodes"]), topo_distance(z["pipes"])
    sd = noise_sd(window, noise)
    S = d["design"] / np.sqrt(d["days"][0].var(0) + sd**2)
    cov, hyb = coverage(S, max(KS)), hybrid(S, dist > 300, max(KS))
    r = np.random.default_rng(1)
    sets = [(k, "random", [list(r.choice(len(nodes), k, False)) for _ in range(N_RANDOM)]) for k in KS]
    sets += [(k, m, [c[:k]] * N_REP) for k in KS for m, c in (("coverage", cov), ("hybrid", hyb))]
    sets += [(33, "official33", [[nodes.index(x) for x in official_sensors()]] * N_REP)]
    sets += [(8, m, [[nodes.index(x) for x in v]] * N_REP) for m, v in EXTERNAL.items()]
    runs = []
    for k, mode, groups in sets:
        for lost in (0, 1, 2) if (window, noise) == MAIN and k < 33 else (0,):
            R = [evaluate(d, g, sd, dist, [5, i], lost) for i, g in enumerate(groups)]
            M, fa = np.array([x[0] for x in R]), float(np.mean([x[1] for x in R]))
            for q, rate in enumerate(RATES):
                band = lambda c: {"mean": round(float(M[:, q, c].mean()), 3), "p10": round(float(np.quantile(M[:, q, c], .1)), 3),
                                  "p90": round(float(np.quantile(M[:, q, c], .9)), 3), "n_runs": len(groups)}
                runs.append({"k": k, "mode": mode, "sensors": [nodes[i] for i in groups[0]] if mode != "random" else None,
                             "detect_rate": band(0)["mean"], "isolate_300m_rate": band(1)["mean"], "top3_300m_rate": band(2)["mean"],
                             "random_band": band(0) if mode == "random" else None,
                             "random_band_300m": band(1) if mode == "random" else None,
                             "noise_m": noise, "window": window, "rate_m3h": rate, "lost_sensors": lost,
                             "false_alarm_rate": round(fa, 4)})
    return runs, (window, noise, [nodes[i] for i in cov], [nodes[i] for i in hyb])


def main():
    jobs = [(w, n) for w in range(2) for n in NOISES]
    with ProcessPoolExecutor(len(jobs)) as ex:
        res = list(ex.map(config, jobs))
    runs = [r for x in res for r in x[0]]
    orders = [{"window": w, "noise_m": n, "coverage": c, "hybrid": h} for _, (w, n, c, h) in res]
    write_json("osp_exp_a.json", {"meta": meta("placement/v1", [
        "alarm eşiği: sızıntısız nominal günlerde %1/gün yanlış alarm; isabet oranı bütün sızıntılara göre",
        "external_*: gürültüsüz ön deneyden gelen yerleşim (#143)"]),
        "main_config": {"window": MAIN[0], "noise_m": MAIN[1], "drift_m": DRIFT}, "runs": runs, "orders": orders})
    for r in runs:
        if r["rate_m3h"] == 6 and not r["lost_sensors"]:
            print(r["window"], r["noise_m"], r["k"], r["mode"], r["detect_rate"], r["isolate_300m_rate"], r["top3_300m_rate"], r["false_alarm_rate"])


if __name__ == "__main__":
    main()
