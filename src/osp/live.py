"""Canli simulasyon: secilen boruda sizinti, 28 gunluk gunluk karar ve alarm sonrasi tasima. WNTR gerektirmez.

Basinc izleri onceden WNTR ile hesaplandi (osp_sim.npz); burada yalniz gurultu, alarm ve konum karari kosulur.
Sizinti, nominal modelin degil +-%10 oynatilmis sinav modelinin izidir. Kucuk veri dosyasini uretmek icin:
  HIDROMETRIK_RAW_DIR=... python -m src.osp.live
"""
from __future__ import annotations

import json
from functools import lru_cache

import numpy as np

from src.osp.common import OUT, RATES, sim_path, topo_distance
from src.osp.exp_a import noise_sd
from src.osp.exp_b import DAYS, FIXED_BIAS, MAIN_BIAS, N_FIXED, NOISE, WEEKS, follow_up
from src.osp.placement import DETECT_Z
from src.osp.plan import HORIZON, Plan

LAYOUTS = ("fixed8", "random8")
N_EXPECT = 100  # ayni boru ve yerlesim, farkli gunler ve gurultu
FILE = "osp_live.npz"


def build() -> None:
    z = np.load(sim_path())
    half = lambda x: x.astype("f2")  # yuvarlama en fazla ~0,5 mm
    np.savez_compressed(OUT / FILE, pipes=z["pipes"], nodes=z["nodes"], days=half(z["days"][0, :2]),
                        design=half(z["design"][0].reshape(len(z["pipes"]), -1)), test=half(z["test"][0, 0]))


@lru_cache(1)
def _data():
    z = np.load(OUT / FILE)
    d = {k: z[k].astype("f8") for k in ("days", "design", "test")}
    sd = noise_sd("daily", NOISE)
    var = d["days"][0].var(0) + sd**2
    b = json.loads((OUT / "osp_exp_b.json").read_text(encoding="utf-8"))
    steps = json.loads((OUT / "demo_steps.json").read_text(encoding="utf-8"))["steps"]
    sensors = {"fixed8": next(r["sensors"] for r in b["runs"] if r["mode"] == "fixed8"),
               "random8": next(s["sensors"] for s in steps if s.get("random_band"))}
    return {"d": d, "sd": sd, "dist": topo_distance(z["pipes"]), "pipes": z["pipes"].tolist(), "nodes": z["nodes"].tolist(),
            "day_cov": np.cov(d["days"][0], rowvar=False), "S_new": d["design"] / np.sqrt(var / (DAYS - 1) + MAIN_BIAS**2),
            "sensors": sensors, "exp_b": b,
            "den_fixed": np.sqrt(var / (DAYS * WEEKS) + FIXED_BIAS**2), "den_mobile": np.sqrt(var / DAYS + MAIN_BIAS**2)}


@lru_cache(len(LAYOUTS))
def _plan(layout: str):
    c = _data()
    idx = [c["nodes"].index(n) for n in c["sensors"][layout]]
    return idx, Plan(c["d"], [idx] * WEEKS, [[FIXED_BIAS] * len(idx)] * WEEKS, c["sd"], np.random.default_rng(21))


def _average(layout: str, rate: float) -> dict:
    """Deney B: butun borular, 4 hafta. random8 satiri 50 rastgele yerlesimin ortalamasidir."""
    b, mode = _data()["exp_b"], {"fixed8": "fixed8", "random8": "random"}[layout]
    run = next(r for r in b["runs"] if r["mode"] == mode and r["rate_m3h"] == rate)
    out = {"detect_rate": run["detect_rate"], "isolate_300m_rate": run["isolate_300m_rate"]}
    if layout == "fixed8":
        f = next(r for r in b["follow_up"] if r["rate_m3h"] == rate and r["mobile_bias_m"] == MAIN_BIAS)
        out.update(isolate_300m_rate_at_alarm=f["isolate_300m_at_alarm"], isolate_300m_rate_after_moves=f["isolate_300m_rate"])
    return out


def _reach(idx: list[int], n_fixed: int, rate_i: int) -> dict:
    """Her boru icin izini en guclu goren olcerin sirasi ve gorme duzeyi.

    level: 2 = tek olcer 3 std ustunde goruyor (net), 1 = 1-3 std (zayif), 0 = gurultu altinda.

    Yerlesimdeki kapsama tanimiyla ayni (placement.DETECT_Z): sabit olcer 4 haftalik, tasinan olcer
    1 haftalik ortalamayla gurultuye bolunur.
    """
    c = _data()
    den = np.r_[c["den_fixed"][idx[:n_fixed]], c["den_mobile"][idx[n_fixed:]]]
    z = np.abs(c["d"]["test"][rate_i][:, idx]) / den
    top = z.max(1)
    return {"meter": z.argmax(1).tolist(), "level": np.where(top > DETECT_Z, 2, np.where(top > 1, 1, 0)).tolist()}


def simulate(pipe_id: str | None = None, rate_m3h: float = 6.0, layout: str = "fixed8", seed: int | None = None) -> dict:
    """Bilinmeyen boru, debi ya da yerlesim icin ValueError."""
    c = _data()
    if rate_m3h not in RATES:
        raise ValueError(f"rate_m3h şunlardan biri olmalı: {RATES}")
    if layout not in LAYOUTS:
        raise ValueError(f"layout şunlardan biri olmalı: {LAYOUTS}")
    if pipe_id is not None and pipe_id not in c["pipes"]:
        raise ValueError(f"boru bulunamadı: {pipe_id}")
    seed = int(np.random.default_rng().integers(2**31)) if seed is None else seed
    r, d, dist, pipes, nodes = np.random.default_rng(seed), c["d"], c["dist"], c["pipes"], c["nodes"]
    i = pipes.index(pipe_id) if pipe_id is not None else int(r.integers(len(pipes)))
    idx, plan = _plan(layout)
    leak, bank = d["test"][RATES.index(rate_m3h), i], d["days"][1]

    def place(score):
        top = np.argsort(-score)[:3]
        m = float(dist[i, top[0]])
        zone = [pipes[x] for x in np.flatnonzero(dist[top[0]] <= 300)]  # ekibin dinleyecegi borular
        return {"location": {"pipe_ids": [pipes[x] for x in top], "radius_m": 300, "zone_pipe_ids": zone},
                "distance_to_leak_m": round(m) if np.isfinite(m) else None, "hit_300m": m <= 300}

    def draw(n):
        return bank[r.integers(0, len(bank), (n, HORIZON))] + leak

    days = draw(1)
    P = plan.scores(days, r)[0]
    signal = P.max(1) / plan.thr
    alarm = next((t for t in range(HORIZON) if signal[t] > 1), None)
    out = {"pipe_id": pipes[i], "rate_m3h": rate_m3h, "layout": layout, "seed": seed, "sensors": [nodes[x] for x in idx],
           "days": HORIZON, "signal": [round(max(0.0, float(x)), 3) for x in signal],
           "detected": alarm is not None, "alarm_day": None if alarm is None else alarm + 1,
           "lost_m3": rate_m3h * 24 * (HORIZON if alarm is None else alarm + 1),
           "reach": {"pipe_ids": pipes, **_reach(idx, len(idx), RATES.index(rate_m3h))},
           # her borunun sizan boruya boru boyunca uzakligi (reach.pipe_ids sirasinda); vana/pompa otesi None
           "pipe_dist_m": [round(float(x)) if np.isfinite(x) else None for x in dist[i]]}
    out.update(place(P[alarm]) if alarm is not None else {"location": None, "distance_to_leak_m": None, "hit_300m": False})

    out["follow_up"] = []
    if alarm is not None and layout == "fixed8":
        week_days = (days[0] + r.normal(0, c["sd"], days[0].shape)).reshape(WEEKS, DAYS, -1)
        offset = r.normal(0, FIXED_BIAS, len(nodes))
        x = np.concatenate([w[:, idx].mean(0) + offset[idx] for w in week_days])
        rounds = follow_up(d, idx, x, week_days, offset, alarm // DAYS, MAIN_BIAS, c["sd"], dist, c["day_cov"], c["S_new"], r)
        at = idx[N_FIXED:]
        for q in rounds:
            day = (int(q["week"]) + 1) * DAYS
            out["follow_up"].append({"day": day, "moved_from": [nodes[x] for x in at], "moved_to": [nodes[x] for x in q["mobile"]],
                                     "sensors": [nodes[x] for x in idx[:N_FIXED] + q["mobile"]], "lost_m3": rate_m3h * 24 * day,
                                     "reach": _reach(idx[:N_FIXED] + list(q["mobile"]), N_FIXED, RATES.index(rate_m3h)),
                                     **place(q["score"])})
            at = q["mobile"]

    day, score = plan.decide(draw(N_EXPECT), r)
    hit = day >= 0
    out["expected"] = {"n_runs": N_EXPECT, "detect_rate": round(float(hit.mean()), 2),
                       "median_alarm_day": int(np.median(day[hit])) + 1 if hit.any() else None,
                       "isolate_300m_rate": round(float((hit & (dist[i, score.argmax(1)] <= 300)).mean()), 2)}
    out["average_over_all_pipes"] = _average(layout, rate_m3h)
    out["pressure_drop_m"] = {n: round(float(v), 4) for n, v in zip(nodes, leak)}
    out["data_kind"] = "simulation"
    return out


if __name__ == "__main__":
    build()
