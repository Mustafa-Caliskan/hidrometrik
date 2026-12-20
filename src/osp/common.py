"""Ortak yollar, meta alani ve nominal model yardimcilari (K3 yerlesim)."""
from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

import networkx as nx
import numpy as np
import wntr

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
    """Boru merkezleri arasi en kisa boru yolu (m); vana ve pompa 0 m sayilir."""
    wn = wntr.network.WaterNetworkModel(str(inp_path()))
    g = nx.Graph()
    for _, l in wn.links():
        w = l.length if l.link_type == "Pipe" else 0.0
        a, b = l.start_node_name, l.end_node_name
        if not g.has_edge(a, b) or g[a][b]["weight"] > w:
            g.add_edge(a, b, weight=w)
    ix = {n: i for i, n in enumerate(g)}
    D = np.full((len(ix), len(ix)), np.inf)
    for s, row in nx.all_pairs_dijkstra_path_length(g):
        for t, v in row.items():
            D[ix[s], ix[t]] = v
    L = np.array([wn.get_link(p).length for p in pipes])
    ends = [np.array([ix[getattr(wn.get_link(p), e)] for p in pipes]) for e in ("start_node_name", "end_node_name")]
    r = np.min([D[np.ix_(u, v)] for u in ends for v in ends], axis=0) + L[:, None] / 2 + L[None] / 2
    np.fill_diagonal(r, 0)
    return r


def meta(schema: str, extra: list[str] = ()) -> dict:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"schema": schema, "generated_at": datetime.now().isoformat(timespec="seconds"), "git_commit": commit,
            "data_kind": "simulation", "source": "nominal L-TOWN.inp (Zenodo 4017659) + WNTR/EPANET",
            "stage": "osp", "assumptions": ASSUMPTIONS + list(extra)}


def write_json(name: str, obj: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8")
