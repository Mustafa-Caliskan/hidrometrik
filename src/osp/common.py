"""Ortak yollar, meta alani ve nominal model yardimcilari (K3 yerlesim)."""
from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np

from src.ml.guards import assert_allowed_path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed"
RATES = (3.0, 6.0, 12.0)  # m3/sa, varsayim
WINDOWS = ("daily", "night_02_05")
N_SAMPLES = {"daily": 288, "night_02_05": 36}
DRIFT = 0.02  # olcer basina gunluk ortak hata (m, std); ortalamayla azalmaz, varsayim
ASSUMPTIONS = [
    "sızıntı 3/6/12 m3/sa, sabit debi (varsayım)",
    "günlük talep oynaması: düğüm başına %10, ortak %2 (varsayım)",
    "sınav modelleri: pürüzlülük ve talep ±%10 oynatılmış 3 model",
    "ölçer başına günlük ortak hata 0.02 m std (varsayım), ayrıca 5 dk ölçüm gürültüsü",
    "ölçerin yeri için sızıntısız dönemden baz değer var",
]


def raw_dir() -> Path:
    return Path(os.environ["HIDROMETRIK_RAW_DIR"])


def inp_path() -> Path:
    return assert_allowed_path(raw_dir() / "L-TOWN.inp", stage="osp")


def sim_path() -> Path:
    return raw_dir() / "osp_sim.npz"  # buyuk ara dosya, git'e girmez


def official_sensors() -> list[str]:
    lines = inp_path().read_text(errors="ignore").splitlines()
    return [s.split()[0] for s in lines if re.search(r";.*PRESSURE SENSOR", s)]


def topo_distance(pipes) -> np.ndarray:
    """Ekibin ortak boru merkezi mesafesi (x_topo, m); vana ve pompanin otesi erisilemez (inf) sayilir."""
    z = np.load(OUT / "ltown_topo_dist.npz")
    ix = {p: i for i, p in enumerate(z["pipe_ids"])}
    order = [ix[p] for p in pipes]
    return z["dist"][np.ix_(order, order)]


def meta(schema: str, extra: list[str] = ()) -> dict:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"schema": schema, "generated_at": datetime.now().isoformat(timespec="seconds"), "git_commit": commit,
            "data_kind": "simulation", "source": "nominal L-TOWN.inp (Zenodo 4017659) + WNTR/EPANET",
            "stage": "osp", "assumptions": ASSUMPTIONS + list(extra)}


def write_json(name: str, obj: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8")
