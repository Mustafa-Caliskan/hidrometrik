"""Harita ekraninin 4 adimi -> demo_steps.json.

Tek bir sizinti 28 gun boyunca WNTR'de 5 dk adimla yeniden kosulur; uc yerlesim AYNI olcumleri gorur ve her gun karar verir.
Ornek temsili degil, anlatim icin kuralla secilir; kural, boyle borularin orani ve kacirilan bir sizinti dosyaya yazilir.
"""
from __future__ import annotations

import json
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta

import numpy as np

from src.osp.common import DRIFT, OUT, RATES, meta, topo_distance, write_json
from src.osp.exp_a import noise_sd
from src.osp.exp_b import DAYS, FALSE_ALARM, FIXED_BIAS, MAIN_BIAS, N_FIXED, N_MOBILE, NOISE, WEEKS, load
from src.osp.placement import match, whitener
from src.osp.simulate import N_TEST, add_leak, build, init_worker, perturb_day, run_series

MODEL, RATE, HORIZON, N_HEALTHY = 1, 6.0, DAYS * WEEKS, 2000
START = datetime(2026, 1, 5)


class Plan:
    """Gunluk karar: her takili yerin o ana kadarki ortalamasi, sizinti izleriyle eslestirilir."""

    def __init__(self, d, weekly, biases, sd, r):
        self.weekly, self.biases, self.sd = weekly, biases, sd
        self.idx, self.bias = np.concatenate(weekly), np.concatenate(biases)
        self.sizes = np.cumsum([len(w) for w in weekly])
        self.sig = d["design"][:, self.idx]
        cov = np.cov(d["days"][0], rowvar=False)
        week = np.repeat(np.arange(len(weekly)), [len(w) for w in weekly])
        same_w, same_p = week[:, None] == week[None], self.idx[:, None] == self.idx[None]
        day = same_w * (cov[np.ix_(self.idx, self.idx)] + sd**2 * same_p)
        offset = same_p * np.outer(self.bias, self.bias)
        self.W = []
        for t in range(HORIZON):
            c = self.sizes[t // DAYS]
            n = np.where(week[:c] < t // DAYS, DAYS, t % DAYS + 1)
            self.W.append(whitener(day[:c, :c] / n[:, None] + offset[:c, :c]))
        healthy = self.scores(d["days"][0][r.integers(0, len(d["days"][0]), (N_HEALTHY, HORIZON))], r)
        self.thr = float(np.quantile(healthy.max(2).max(1), 1 - FALSE_ALARM))

    def scores(self, days, r):
        """days: ornek x gun x dugum -> ornek x gun x boru"""
        place = {n: r.normal(0, b, len(days)) for n, b in zip(self.idx, self.bias)}
        blocks = []
        for w, nodes in enumerate(self.weekly):
            x = days[:, w * DAYS: (w + 1) * DAYS][:, :, nodes]
            x = x + r.normal(0, self.sd, x.shape)
            x = np.cumsum(x, 1) / np.arange(1, DAYS + 1)[None, :, None]
            blocks.append(x + np.stack([place[n] for n in nodes], 1)[:, None])
        out = np.empty((len(days), HORIZON, len(self.sig)), "f4")
        for t in range(HORIZON):
            w = t // DAYS
            obs = np.concatenate([b[:, -1] for b in blocks[:w]] + [blocks[w][:, t % DAYS]], 1)
            out[:, t] = match(obs, self.sig[:, : self.sizes[w]], self.W[t])
        return out

    def decide(self, days, r):
        """(alarm gunu ya da -1, alarm anindaki boru puanlari, alarm yoksa son gun)"""
        P = self.scores(days, r)
        hit = P.max(2) > self.thr
        day = np.where(hit.any(1), hit.argmax(1), -1)
        return day, P[np.arange(len(P)), day]


def _series(a):
    day, pipe, at = a
    wn = perturb_day(build(MODEL), [99, day])
    nodes = wn.junction_name_list
    healthy = run_series(wn, nodes)
    if pipe is None:
        return healthy, healthy
    return healthy, run_series(add_leak(wn, pipe, at, RATE), nodes)


def main():
    d, nodes, pipes = load()
    dist, sd, r = topo_distance(pipes), noise_sd("daily", NOISE), np.random.default_rng(21)
    b = json.loads((OUT / "osp_exp_b.json").read_text(encoding="utf-8"))
    ix = nodes.index
    fixed8 = [ix(n) for n in next(x for x in b["runs"] if x["mode"] == "fixed8")["sensors"]]
    tour = [[ix(n) for n in w["fixed"] + w["mobile"]] for w in b["roving"]]
    rand = r.choice(len(nodes), 8, False).tolist()
    layouts = {"random": ([rand] * WEEKS, [[FIXED_BIAS] * 8] * WEEKS),
               "fixed8": ([fixed8] * WEEKS, [[FIXED_BIAS] * 8] * WEEKS),
               "mobile": (tour, [[FIXED_BIAS] * N_FIXED + [MAIN_BIAS] * N_MOBILE] * WEEKS)}
    plans = {k: Plan(d, *v, sd, r) for k, v in layouts.items()}

    # Ornek secimi: hizli benzetim (gunluk ortalamalar)
    q, n = RATES.index(RATE), len(pipes)
    bank = d["days"][MODEL]
    quick = bank[r.integers(0, len(bank), (n, HORIZON))] + d["test"][MODEL - 1, q][:, None]
    res = {k: p.decide(quick, r) for k, p in plans.items()}
    near = {k: (v[0] >= 0) & (dist[np.arange(n), v[1].argmax(1)] <= 300) for k, v in res.items()}
    wanted = (res["random"][0] >= 0) & ~near["random"] & near["fixed8"] & near["mobile"]
    missed = (res["random"][0] < 0) & (res["fixed8"][0] < 0) & (res["mobile"][0] < 0)
    print("ornek kuralina uyan", wanted.mean(), "hicbirinin yakalayamadigi", missed.mean())
    print({k: (round(float((v[0] >= 0).mean()), 3), round(float(near[k].mean()), 3)) for k, v in res.items()})
    at = np.random.default_rng(7).uniform(0.05, 0.95, (N_TEST, n))[MODEL - 1]

    with ProcessPoolExecutor(16, initializer=init_worker) as ex:
        base = np.mean([x[0] for x in ex.map(_series, [(1000 + g, None, 0) for g in range(60)])], 0)  # gunun saatine gore normal
        for i in np.flatnonzero(wanted):
            S = list(ex.map(_series, [(g, pipes[i], at[i]) for g in range(HORIZON)]))
            healthy, leak = (np.array([x[j] for x in S]) for j in (0, 1))
            if np.isnan(leak).any() or np.isnan(healthy).any():
                continue
            daily = (base.mean(0) - leak.mean(1))[None]
            out = {k: p.decide(daily, r) for k, p in plans.items()}
            ok = {k: v[0][0] >= 0 and dist[i, v[1][0].argmax()] <= 300 for k, v in out.items()}
            if out["random"][0][0] >= 0 and not ok["random"] and ok["fixed8"] and ok["mobile"]:
                break
        else:
            raise SystemExit("kurala uyan ornek dogrulanamadi")
    i = int(i)
    print("secilen", pipes[i], {k: (int(v[0][0]), round(float(dist[i, v[1][0].argmax()]))) for k, v in out.items()})

    length = [p.length for _, p in build(0).pipes()]

    def step(no, title, key, sensors):
        day, P = int(out[key][0][0]), out[key][1][0]
        found = day >= 0
        hours = (day + 1) * 24 if found else HORIZON * 24
        s = {"step": no, "title": title, "sensors": [nodes[x] for x in sensors], "detected": found,
             "detect_delay_h": hours if found else None, "search_area_m": 300 if found else None, "lost_m3": RATE * hours}
        if found:
            best = int(P.argmax())
            s["location"] = {"pipe_ids": [pipes[x] for x in np.argsort(-P)[:3]], "radius_m": 300}
            s["distance_to_leak_m"] = round(float(dist[i, best]))
            s["hit_300m"] = bool(dist[i, best] <= 300)
            s["search_pipe_length_m"] = round(float(np.sum(np.array(length)[dist[best] <= 300])))
        return s

    week = max(int(out["mobile"][0][0]), 0) // DAYS
    band = {x["rate_m3h"]: x for x in b["runs"] if x["mode"] == "random"}[RATE]["random_band"]
    drop = (healthy - leak).mean((0, 1))
    steps = [{"step": 1, "title": "Sızıntı başlar", "sensors": [], "detected": None, "search_area_m": None, "lost_m3": 0,
              "pressure_drop_m": {nodes[x]: round(float(drop[x]), 3) for x in range(len(nodes))}},
             {**step(2, "8 ölçer, rastgele", "random", rand), "random_band": band},
             step(3, "8 ölçer, bizim yerleşim", "fixed8", fixed8),
             {**step(4, "5 sabit + 3 gezici ölçer", "mobile", tour[week]), "week": week + 1, "roving": b["roving"]}]

    # Ornek tek bir sizinti; ekranda ortalama sonuc da gorunsun diye Deney B ozeti eklenir
    average = [{k: x[k] for k in ("mode", "mobile_bias_m", "detect_rate", "isolate_300m_rate", "mean_detect_week")}
               for x in b["runs"] if x["rate_m3h"] == RATE]

    # Grafikler: bizim yerlesimde izi en guclu olcer. CUSUM yalniz gosterim; alarm karari yukaridaki eslestirmeden gelir.
    show = max(fixed8, key=lambda x: drop[x] / np.sqrt(d["days"][0][:, x].var() + sd**2))
    pre = 7
    before = np.array([x[0] for x in map(_series, [(500 + g, None, 0) for g in range(pre)])])
    raw = np.concatenate([before, leak])[:, :, show]
    raw = raw + r.normal(0, NOISE, raw.shape) + r.normal(0, DRIFT, (len(raw), 1))
    z = (base[:, show].mean() - raw.mean(1)) / np.sqrt(d["days"][0][:, show].var() + sd**2)
    c, cusum = 0.0, []
    for v in z:
        c = max(0.0, c + float(v) - 0.5)
        cusum.append(round(c, 2))
    t0 = START - timedelta(days=pre)
    part = raw[pre - 1: pre + 2].ravel()  # sizintidan 1 gun once, 2 gun sonra
    write_json("demo_steps.json", {
        "meta": meta("demo/v1", [f"5 dk ölçüm gürültüsü {NOISE} m, gezici kurulum hatası {MAIN_BIAS} m std (varsayım)",
                                 "karar günde bir verilir; tamir süresi hesaba katılmadı"]),
        "leak": {"pipe_id": pipes[i], "rate_m3h": RATE, "injected": True, "start": START.isoformat()},
        "steps": steps,
        "average_over_all_pipes": average,
        "cusum_series": {"sensor_id": nodes[show], "timestamps": [(t0 + timedelta(days=x + 1)).isoformat() for x in range(len(z))],
                         "values": cusum, "threshold": 5.0, "note": "günlük; gösterim amaçlı, alarm kararı iz eşleştirmesinden gelir"},
        "pressure_series": {"sensor_id": nodes[show], "unit": "m",
                            "timestamps": [(START + timedelta(days=-1, minutes=5 * x)).isoformat() for x in range(len(part))],
                            "values": [round(float(x), 3) for x in part],
                            "expected": [round(float(x), 3) for x in np.tile(base[:, show], 3)]},
        "example_selection": {"rule": "rastgele yerleşim yakalar ama yanlış yeri gösterir; bizim yerleşim ve gezici plan 300 m içinde bulur",
                              "share_of_pipes": round(float(wanted.mean()), 3), "representative": False},
        "failure_example": {"pipe_id": pipes[int(np.flatnonzero(missed)[0])], "why": "sinyal gürültü altında: üç yerleşim de 4 haftada yakalayamadı",
                            "share_of_pipes": round(float(missed.mean()), 3)}})


if __name__ == "__main__":
    main()
