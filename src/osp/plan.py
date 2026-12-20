"""Gunluk alarm karari: demo (4 adim) ve canli simulasyon ayni karari kullanir. WNTR gerektirmez."""
from __future__ import annotations

import numpy as np

from src.osp.exp_b import DAYS, FALSE_ALARM, WEEKS
from src.osp.placement import match, whitener

HORIZON, N_HEALTHY = DAYS * WEEKS, 2000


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
