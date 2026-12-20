"""Olcer yerlesimi: yalniz kapsama ve kapsama + 300 m ayirt etme (acgozlu secim).

Girdi S: boru x dugum, sizinti izi / gunluk gurultu std. Yalniz nominal model kullanilir.
Ayirt etme + tespit fikri yeni degil: ECOPS (Basnet 2025). Hibrit amac icin (1-1/e) garantisi iddia edilmez.
"""
from __future__ import annotations

import numpy as np

DETECT_Z = 3.0   # tek olcerde 3 std ustu iz "goruldu" sayilir
LAMBDA = 0.5     # bastan sabitlendi, sonuca bakilarak ayarlanmadi
SEPARATE = 9.0   # iki borunun izi arasindaki uzaklik^2 icin doygunluk


def coverage(S: np.ndarray, k: int) -> list[int]:
    """Once gorulen boru sayisi, esitlikte toplam duyarlilik."""
    seen_by, chosen, seen = S > DETECT_Z, [], np.zeros(len(S), bool)
    tie = 1e-6 * S.clip(0, 10).mean(0)
    for _ in range(k):
        gain = (seen_by & ~seen[:, None]).sum(0) + tie
        gain[chosen] = -1
        chosen.append(int(gain.argmax()))
        seen |= seen_by[:, chosen[-1]]
    return chosen


def hybrid(S: np.ndarray, far: np.ndarray, k: int, fixed: np.ndarray | None = None) -> list[int]:
    """Kapsama + 300 m'den uzak borularin izlerini (sizinti buyuklugu bilinmeden) ayirma.

    fixed: onceden kurulu olcerlerin izleri (boru x olcer); varsa secim onlarin ustune yapilir.
    """
    S = S.astype("f4")
    n, m = S.shape
    seen_by, chosen, seen = S > DETECT_Z, [], np.zeros(n, bool)
    weight = far.astype("f4") / far.sum()
    C, buf = np.zeros((n, n), "f4"), np.empty((n, n), "f4")
    if fixed is not None:
        seen |= (fixed > DETECT_Z).any(1)
        C += (fixed @ fixed.T).astype("f4")
    for _ in range(k):
        best, best_j = -1.0, -1
        for j in range(m):
            if j in chosen:
                continue
            np.multiply(S[:, j, None], S[None, :, j], out=buf)
            buf += C
            e = np.maximum(buf.diagonal(), 1e-9).copy()
            np.maximum(buf, 0, out=buf)
            np.square(buf, out=buf)
            buf /= -e[None]
            buf += e[:, None]
            buf /= SEPARATE
            np.minimum(buf, 1, out=buf)
            score = (1 - LAMBDA) * (seen | seen_by[:, j]).mean() + LAMBDA * float(np.vdot(buf, weight))
            if score > best:
                best, best_j = score, j
        chosen.append(best_j)
        seen |= seen_by[:, best_j]
        C += np.outer(S[:, best_j], S[:, best_j])
    return chosen


def whitener(cov: np.ndarray) -> np.ndarray:
    return np.linalg.inv(np.linalg.cholesky(cov))


def match(obs: np.ndarray, signatures: np.ndarray, W: np.ndarray) -> np.ndarray:
    """Her gozlem icin her borunun eslesme puani (buyuklukten bagimsiz, negatif = basinc artisi)."""
    T = signatures @ W.T
    return (obs @ W.T) @ (T / (np.linalg.norm(T, axis=1, keepdims=True) + 1e-9)).T
