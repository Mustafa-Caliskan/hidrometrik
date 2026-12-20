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
from src.osp.placement import SEPARATE, hybrid, match, whitener

WEEKS, DAYS, N_FIXED, N_MOBILE = 4, 7, 5, 3
NOISE, FIXED_BIAS, MOBILE_BIAS, MAIN_BIAS = 0.05, 0.02, (0.02, 0.05, 0.10), 0.05
FALSE_ALARM = 0.05  # 4 haftalik taramanin tamaminda, sizintisiz nominal model
N_REP, N_RANDOM, N_HEALTHY = 5, 50, 4000
MAX_SUSPECTS, SUSPECT_LL = 40, 3.0  # alarm sonrasi ayirt edilecek borular: log-olabilirlik farki 3'ten az olanlar


def active_days(weekly):
    """Haftadaki olcum gunu: yeni yere tasinan olcer tasima gunu veri vermez (1 gun, varsayim)."""
    return [np.array([DAYS - (w > 0 and n not in weekly[w - 1]) for n in nodes]) for w, nodes in enumerate(weekly)]


def plan_cov(day_cov, sd, weekly, biases):
    """Haftalik ortalamalarin kovaryansi; ayni yerde kalan olcerin kalici hatasi haftalar arasi ortaktir."""
    idx, bias, n = np.concatenate(weekly), np.concatenate(biases), np.concatenate(active_days(weekly))
    week = np.repeat(np.arange(len(weekly)), [len(w) for w in weekly])
    same_week, same_place = week[:, None] == week[None], idx[:, None] == idx[None]
    shared = np.maximum(n[:, None], n[None])  # kisa ortalama uzun olanin gunlerinin alt kumesi
    return same_week * (day_cov[np.ix_(idx, idx)] + sd**2 * same_place) / shared + same_place * np.outer(bias, bias)


def observe(r, days, sd, weekly, biases, n, signal=None):
    """n gozlem; haftalik ortalamalar, kalici kurulum hatasi yer basina bir kez cekilir."""
    place, cols = {}, []
    for w, b, cnt in zip(weekly, biases, active_days(weekly)):
        x = days[:, w][r.integers(0, len(days), (n, DAYS))]
        x = np.where(cnt == DAYS, x.mean(1), x[:, 1:].mean(1)) + r.normal(0, 1, (n, len(w))) * sd / np.sqrt(cnt)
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


def pick_separating(S, far, C, k, banned=()):
    """Supheli borulari (S satirlari) birbirinden en iyi ayiran k yer; C simdiye kadarki bilgi."""
    C, chosen = C.copy(), []
    for _ in range(k):
        G = C[None] + S.T[:, :, None] * S.T[:, None, :]
        e = np.maximum(np.einsum("nii->ni", G), 1e-9)
        sep = np.minimum(e[:, :, None] - np.maximum(G, 0) ** 2 / e[:, None, :], SEPARATE)
        gain = (sep * far).sum((1, 2))
        gain[chosen + list(banned)] = -np.inf
        chosen.append(int(gain.argmax()))
        C += np.outer(S[:, chosen[-1]], S[:, chosen[-1]])
    return chosen


def suspects(score):
    """En olasi borudan ayirt edilemeyen borular, olasilik sirasiyla."""
    order = np.argsort(-score)[:MAX_SUSPECTS]
    return order[(score[order[0]] ** 2 - np.maximum(score[order], 0) ** 2) / 2 < SUSPECT_LL]


def follow_up(d, base, x, week_days, fixed_off, alarm, mobile_bias, sd, dist, day_cov, S_new, r):
    """Alarmdan sonra her hafta: suphelileri en iyi ayiran 3 yeni yere tasi, yeniden eslestir."""
    m, D = len(base), d["design"]
    weekly, biases = [base] * (alarm + 1), [[FIXED_BIAS] * m] * (alarm + 1)
    obs, rounds = list(x[: m * (alarm + 1)]), []

    def infer():
        W, sig = whitener(plan_cov(day_cov, sd, weekly, biases)), D[:, np.concatenate(weekly)]
        return match(np.array(obs)[None], sig, W)[0], sig, W

    score, sig, W = infer()
    for w in range(alarm + 1, WEEKS):
        sus = suspects(score)
        far = dist[np.ix_(sus, sus)] > 300
        if not far.any():  # supheliler zaten tek bolgede, tasimaya gerek yok
            break
        T = sig[sus] @ W.T
        new = pick_separating(S_new[sus], far, T @ T.T, N_MOBILE, np.concatenate(weekly).tolist())  # yalniz yeni yerler
        obs += list(week_days[w][:, base[:N_FIXED]].mean(0) + fixed_off[base[:N_FIXED]])
        obs += list(week_days[w][1:, new].mean(0) + r.normal(0, mobile_bias, N_MOBILE))
        weekly = weekly + [base[:N_FIXED] + new]
        biases = biases + [[FIXED_BIAS] * N_FIXED + [mobile_bias] * N_MOBILE]
        score, sig, W = infer()
        rounds.append({"week": w, "mobile": new, "score": score})
    return rounds


def evaluate_follow_up(d, sensors, mobile_bias, sd, dist, seed):
    """Alarma kadar 8 sabit; alarmdan sonra 3 olcer her hafta supheli bolgeye tasinir.

    Alarm aninda iki kol ayni gozlemden ayrilir: yerinde kalan 8 olcer ve tasinan 3 olcer. Yalniz konum bulma kiyaslanir.
    Donus: debi basina [yakalanan, 300 m isabet (yerinde), 300 m isabet (tasinan), ortalama tasima sayisi,
            300 m isabet (alarm aninda), 300 m isabet (ilk tasimadan bir hafta sonra)]
    """
    r, n, base = np.random.default_rng(seed), len(d["design"]), list(sensors)
    stay, stay_b = [base] * WEEKS, [[FIXED_BIAS] * len(base)] * WEEKS
    D, day_cov, var = d["design"], np.cov(d["days"][0], rowvar=False), d["days"][0].var(0) + sd**2
    Ws = [whitener(plan_cov(day_cov, sd, stay[: i + 1], stay_b[: i + 1])) for i in range(WEEKS)]
    tile = np.concatenate([D[:, base]] * WEEKS, 1)
    m = len(base)
    all_scores = lambda x: [match(x[:, : m * (i + 1)], tile[:, : m * (i + 1)], Ws[i]) for i in range(WEEKS)]
    thr = np.quantile(np.stack([p.max(1) for p in all_scores(observe(r, d["days"][0], sd, stay, stay_b, N_HEALTHY))], 1).max(1),
                      1 - FALSE_ALARM)
    S_new, res = D / np.sqrt(var / (DAYS - 1) + mobile_bias**2), np.zeros((d["test"].shape[1], 6))
    for k in range(d["test"].shape[0]):
        bank = d["days"][d.get("model", k) + 1]
        for q in range(d["test"].shape[1]):
            for i in range(n):
                week_days = bank[r.integers(0, len(bank), (WEEKS, DAYS))] + r.normal(0, sd, (WEEKS, DAYS, bank.shape[1])) + d["test"][k, q, i]
                fixed_off = r.normal(0, FIXED_BIAS, bank.shape[1])
                x = np.concatenate([week_days[w][:, base].mean(0) + fixed_off[base] for w in range(WEEKS)])
                P = [p[0] for p in all_scores(x[None])]
                alarm = next((w for w in range(WEEKS) if P[w].max() > thr), None)
                if alarm is None:
                    continue
                res[q, 0] += 1
                res[q, 1] += dist[i, P[-1].argmax()] <= 300
                rounds = follow_up(d, base, x, week_days, fixed_off, alarm, mobile_bias, sd, dist, day_cov, S_new, r)
                res[q, 3] += N_MOBILE * len(rounds)
                score = rounds[-1]["score"] if rounds else P[-1]
                res[q, 4] += dist[i, P[alarm].argmax()] <= 300
                res[q, 5] += dist[i, (rounds[0]["score"] if rounds else P[alarm]).argmax()] <= 300
                res[q, 2] += dist[i, score.argmax()] <= 300
    out = res / (n * d["test"].shape[0])
    out[:, 3] = res[:, 3] / np.maximum(res[:, 0], 1)
    return out


def _follow(a):
    sensors, bias, k, q = a
    d = load()[0]
    d.update(test=d["test"][k: k + 1, q: q + 1], model=k)
    return evaluate_follow_up(d, sensors, bias, noise_sd("daily", NOISE), _DIST, [13, k, q])[0]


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
        F = list(ex.map(_follow, [(plans[MAIN_BIAS][0], x, k, q) for x in MOBILE_BIAS for q in range(len(RATES)) for k in range(3)]))
    follow = []
    for j, x in enumerate(MOBILE_BIAS):
        M = np.reshape(F[9 * j: 9 * j + 9], (len(RATES), 3, 6)).mean(1)
        follow += [{"mode": "follow_up_mobile3", "rate_m3h": q, "mobile_bias_m": x, "detect_rate": round(float(v[0]), 3),
                    "isolate_300m_stay": round(float(v[1]), 3), "isolate_300m_rate": round(float(v[2]), 3),
                    "moves_per_alarm": round(float(v[3]), 1),
                    "isolate_300m_at_alarm": round(float(v[4]), 3), "isolate_300m_after_first_move": round(float(v[5]), 3)} for q, v in zip(RATES, M)]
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
        "taşınan ölçer taşıma günü veri vermez (1 gün, varsayım)",
        "follow_up: alarma kadar 8 sabit, sonra 3 ölçer her hafta şüpheli bölgeye taşınır; stay = aynı ölçerler yerinde kalır",
        "taşıma yolu ve araç süresi hesaba katılmadı"]), "runs": runs, "follow_up": follow,
        "roving": [{"week": w + 1, "fixed": [nodes[i] for i in f5], "mobile": [nodes[i] for i in t]} for w, t in enumerate(tour)]})
    for x in runs:
        print(x["mode"], x["mobile_bias_m"], x["rate_m3h"], x["detect_rate_week1"], x["detect_rate"],
              x["isolate_300m_rate"], x["mean_detect_week"], x["false_alarm_rate_4w"])

    for x in follow:
        print(*x.values())


if __name__ == "__main__":
    main()
