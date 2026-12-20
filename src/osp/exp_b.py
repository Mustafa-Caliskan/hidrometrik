"""Deney B: 8 sabit olcer ile 5 sabit + 3 gezici olcer, 4 haftalik tarama -> osp_exp_b.json.

Gezici olcer her yeni yere takildiginda kalici bir kurulum hatasi tasir (yerin sizintisiz baz degeri tam bilinmez).
Sonuc bu varsayima duyarli oldugu icin 0.02 / 0.05 / 0.10 m ayri ayri raporlanir; ana deger 0.05 bastan secildi.
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from src.osp.common import RATES, meta, sim_path, topo_distance, write_json
from src.osp.exp_a import noise_sd
from src.osp.placement import hybrid, match, whitener

WEEKS, DAYS, N_FIXED, N_MOBILE = 4, 7, 5, 3
NOISE, FIXED_BIAS, MOBILE_BIAS, MAIN_BIAS = 0.05, 0.02, (0.02, 0.05, 0.10), 0.05
FALSE_ALARM = 0.05  # 4 haftalik taramanin tamaminda, sizintisiz nominal model
N_REP, N_RANDOM, N_HEALTHY = 5, 50, 4000


def plan_cov(day_cov, sd, weekly, biases):
    """Haftalik ortalamalarin kovaryansi; ayni yerde kalan olcerin kalici hatasi haftalar arasi ortaktir."""
    idx, bias = np.concatenate(weekly), np.concatenate(biases)
    week = np.repeat(np.arange(len(weekly)), [len(w) for w in weekly])
    same_week, same_place = week[:, None] == week[None], idx[:, None] == idx[None]
    return same_week * (day_cov[np.ix_(idx, idx)] + sd**2 * same_place) / DAYS + same_place * np.outer(bias, bias)


def observe(r, days, sd, weekly, biases, n, signal=None):
    """n gozlem; her hafta 7 gunun ortalamasi, kalici kurulum hatasi yer basina bir kez cekilir."""
    place, cols = {}, []
    for w, b in zip(weekly, biases):
        x = days[:, w][r.integers(0, len(days), (n, DAYS))].mean(1) + r.normal(0, sd / np.sqrt(DAYS), (n, len(w)))
        for j, (node, bias) in enumerate(zip(w, b)):
            if node not in place:
                place[node] = r.normal(0, bias, n)
            x[:, j] += place[node]
        cols.append(x if signal is None else x + signal[:, w])
    return np.concatenate(cols, 1)


def evaluate(d, weekly, biases, sd, dist, seed):
    """Debi basina [1. hafta yakalanan, 4 haftada yakalanan, 300 m isabet, ortalama alarm haftasi]."""
    r, n = np.random.default_rng(seed), len(d["design"])
    day_cov = np.cov(d["days"][0], rowvar=False)
    sizes = np.cumsum([len(w) for w in weekly])
    W = [whitener(plan_cov(day_cov, sd, weekly[: i + 1], biases[: i + 1])) for i in range(WEEKS)]
    sig = np.concatenate([d["design"][:, w] for w in weekly], 1)

    def score(x):
        return [match(x[:, :c], sig[:, :c], W[i]) for i, c in enumerate(sizes)]

    def top(x):
        return np.stack([p.max(1) for p in score(x)], 1).max(1)

    thr = np.quantile(top(observe(r, d["days"][0], sd, weekly, biases, N_HEALTHY)), 1 - FALSE_ALARM)
    res, fa = np.zeros((len(RATES), 4)), []
    for k in range(d["test"].shape[0]):
        fa.append((top(observe(r, d["days"][k + 1], sd, weekly, biases, 1000)) > thr).mean())
        for q in range(len(RATES)):
            P = score(observe(r, d["days"][k + 1], sd, weekly, biases, n, d["test"][k, q]))
            hit = np.stack([p.max(1) > thr for p in P], 1)
            caught = hit.any(1)
            near = dist[np.arange(n), P[-1].argmax(1)] <= 300
            week = hit.argmax(1)[caught].mean() + 1 if caught.any() else np.nan
            res[q] += [hit[:, 0].mean(), caught.mean(), (caught & near).mean(), week]
    return res / d["test"].shape[0], float(np.mean(fa))


def load(wi=0):
    z = np.load(sim_path())
    d = {k: z[k][wi] for k in ("days", "design", "test")}
    d["design"] = d["design"].reshape(len(z["pipes"]), -1)
    return d, list(z["nodes"]), list(z["pipes"])


def make_plan(d, dist, sd, mobile_bias):
    """(8 sabit, 5 sabit, hafta hafta 3 gezici yeri); iki duzen de ayni yontemle ve 4 haftalik bilgiyle secilir."""
    var, far = d["days"][0].var(0) + sd**2, dist > 300
    S_fixed = d["design"] / np.sqrt(var / (DAYS * WEEKS) + FIXED_BIAS**2)
    S_mobile = d["design"] / np.sqrt(var / DAYS + mobile_bias**2)
    fixed8 = hybrid(S_fixed, far, N_FIXED + N_MOBILE)
    f5 = fixed8[:N_FIXED]
    S_mobile[:, f5] = 0  # sabit olcerin yerine gezici konmaz
    tour = hybrid(S_mobile, far, N_MOBILE * WEEKS, fixed=S_fixed[:, f5])
    return fixed8, f5, [tour[N_MOBILE * w: N_MOBILE * (w + 1)] for w in range(WEEKS)]


def _init(dist):
    global _DIST
    _DIST = dist


def _plan(bias):
    return make_plan(load()[0], _DIST, noise_sd("daily", NOISE), bias)


def _run(a):
    weekly, biases, seed = a
    return evaluate(load()[0], weekly, biases, noise_sd("daily", NOISE), _DIST, seed)


def main():
    _, nodes, pipes = load()
    dist = topo_distance(pipes)
    r = np.random.default_rng(3)

    def static(s):
        return [list(s)] * WEEKS, [[FIXED_BIAS] * len(s)] * WEEKS

    with ProcessPoolExecutor(10, initializer=_init, initargs=(dist,)) as ex:
        plans = dict(zip(MOBILE_BIAS, ex.map(_plan, MOBILE_BIAS)))
        cases = [("fixed8", None, *static(plans[MAIN_BIAS][0])), ("fixed5_only", None, *static(plans[MAIN_BIAS][1]))]
        for b, (_, f5, tour) in plans.items():
            cases.append(("fixed5_mobile3", b, [f5 + t for t in tour], [[FIXED_BIAS] * N_FIXED + [b] * N_MOBILE] * WEEKS))
        jobs = [(w, b, [11, i]) for _, _, w, b in cases for i in range(N_REP)]
        jobs += [(*static(r.choice(len(nodes), 8, False).tolist()), [12, i]) for i in range(N_RANDOM)]
        R = list(ex.map(_run, jobs))
    groups = [(m, b, w, R[i * N_REP: (i + 1) * N_REP]) for i, (m, b, w, _) in enumerate(cases)]
    groups.append(("random", None, None, R[len(cases) * N_REP:]))
    runs = []
    for mode, b, weekly, res in groups:
        M, fa = np.array([x[0] for x in res]), float(np.mean([x[1] for x in res]))
        for q, rate in enumerate(RATES):
            m = M[:, q].mean(0)
            band = {"mean": round(float(m[1]), 3), "p10": round(float(np.quantile(M[:, q, 1], .1)), 3),
                    "p90": round(float(np.quantile(M[:, q, 1], .9)), 3), "n_runs": len(res)} if mode == "random" else None
            runs.append({"k": 5 if mode == "fixed5_only" else 8, "mode": mode,
                         "sensors": [nodes[i] for i in weekly[0]] if weekly else None,
                         "detect_rate": round(float(m[1]), 3), "isolate_300m_rate": round(float(m[2]), 3),
                         "detect_rate_week1": round(float(m[0]), 3),
                         "mean_detect_week": round(float(m[3]), 2) if np.isfinite(m[3]) else None,
                         "random_band": band, "noise_m": NOISE, "window": "daily", "rate_m3h": rate,
                         "mobile_bias_m": b, "fixed_bias_m": FIXED_BIAS, "false_alarm_rate_4w": round(fa, 4)})
    _, f5, tour = plans[MAIN_BIAS]
    write_json("osp_exp_b.json", {"meta": meta("placement/v1", [
        f"4 haftalık tarama, geziciler haftada bir yer değiştirir; gezici kurulum hatası {MAIN_BIAS} m std (varsayım)",
        "sızıntı taramanın ilk gününde başlar ve sürer", "alarm eşiği: 4 haftada %5 yanlış alarm (nominal model)",
        "taşıma yolu ve araç süresi hesaba katılmadı"]), "runs": runs,
        "roving": [{"week": w + 1, "fixed": [nodes[i] for i in f5], "mobile": [nodes[i] for i in t]} for w, t in enumerate(tour)]})
    for x in runs:
        print(x["mode"], x["mobile_bias_m"], x["rate_m3h"], x["detect_rate_week1"], x["detect_rate"],
              x["isolate_300m_rate"], x["mean_detect_week"], x["false_alarm_rate_4w"])


if __name__ == "__main__":
    main()
