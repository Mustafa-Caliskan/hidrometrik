"""Nominal L-TOWN topology builder — Gate G0 (HidroMetrik).

Reads ONLY the nominal ``L-TOWN.inp`` (never ``L-TOWN_Real.inp``) plus the
header of the historical pressure SCADA file (for the 33 sensor node IDs) and
writes the two shared artefacts defined in CONTRACTS.md v1.1:

  * ``data/processed/ltown_graph.json``
      785 nodes (782 junction + 2 reservoir + 1 tank; ``kind`` field),
      905 pipes, 33 pressure sensors, 3 valves, 1 pump.
  * ``data/processed/ltown_topo_dist.npz``
      905 x 905 pipe-centre topological distance matrix (metres), keys
      ``dist`` and ``pipe_ids``.

Distance definition (identical to the official KIOS BattLeDIM scoring code,
``nodeTopologicalDistance.m`` + ``scoring_function.m``):

  * ``D_node`` = shortest path over **pipe edges only** (``Length`` as weight).
    Valves and pumps carry length 0 in EPANET; in the official MATLAB sparse
    adjacency matrix those zero entries vanish, so they are NOT edges here.
    Verified against the official ``D_Mat_L-TOWN.mat`` (785x785): identical
    Inf pattern (174 958 entries) and max abs diff 2.8e-5 m on all finite pairs.
  * ``x(i, k) = 0`` if ``i == k``, else
    ``min_{a in {u_i, v_i}, b in {u_k, v_k}} D_node[a, b] + L_i/2 + L_k/2``.

Node order inside ``D_node`` follows EPANET: junctions, then reservoirs, then
tanks (matches the row/column order of the official ``D_Mat_L-TOWN.mat``).

CLI::

    HIDROMETRIK_RAW_DIR=/path/to/battledim python -m src.ml.ltown_topology
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from src.ml.guards import assert_allowed_path

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR_ENV = "HIDROMETRIK_RAW_DIR"
DATA_DIR_ENV = "DATA_DIR"
DEFAULT_RAW_DIR = REPO_ROOT / "data" / "raw"
DEFAULT_DATA_DIR = REPO_ROOT / "data" / "processed"

GRAPH_FILENAME = "ltown_graph.json"
TOPO_DIST_FILENAME = "ltown_topo_dist.npz"
NOMINAL_INP = "L-TOWN.inp"
PRESSURE_SCADA_2018 = "2018_SCADA_Pressures.csv"

EXPECTED_COUNTS = {
    "nodes": 785,
    "junction": 782,
    "reservoir": 2,
    "tank": 1,
    "pipes": 905,
    "sensors": 33,
}


def raw_dir(path: str | Path | None = None) -> Path:
    """Directory holding the raw BattLeDIM files (``HIDROMETRIK_RAW_DIR``)."""
    if path is not None:
        return Path(path)
    env = os.environ.get(RAW_DIR_ENV)
    return Path(env) if env else DEFAULT_RAW_DIR


def data_dir(path: str | Path | None = None) -> Path:
    """Directory holding frozen ``data/processed`` artefacts (``DATA_DIR``)."""
    if path is not None:
        return Path(path)
    env = os.environ.get(DATA_DIR_ENV)
    return Path(env) if env else DEFAULT_DATA_DIR


def git_commit() -> str:
    """Short git commit hash of the repo (``unknown`` outside git)."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return out.stdout.strip() or "unknown"
    except Exception:  # pragma: no cover - defensive
        return "unknown"


def generated_at() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


# ---------------------------------------------------------------------------
# INP parsing
# ---------------------------------------------------------------------------

def _split_sections(text: str) -> dict[str, str]:
    parts = re.split(r"\[([A-Z]+)\]", text)
    return {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}


def _rows(section_text: str) -> list[list[str]]:
    out: list[list[str]] = []
    for line in section_text.splitlines():
        line = line.split(";")[0].strip()
        if line:
            out.append(line.split())
    return out


def parse_inp(inp_path: str | Path) -> dict[str, Any]:
    """Parse the sections of a nominal EPANET ``.inp`` file we need."""
    sections = _split_sections(Path(inp_path).read_text(encoding="utf-8", errors="replace"))

    nodes: list[dict[str, Any]] = []
    for r in _rows(sections.get("JUNCTIONS", "")):
        nodes.append({"id": r[0], "kind": "junction", "elev": float(r[1])})
    for r in _rows(sections.get("RESERVOIRS", "")):
        nodes.append({"id": r[0], "kind": "reservoir", "elev": float(r[1])})
    for r in _rows(sections.get("TANKS", "")):
        nodes.append({"id": r[0], "kind": "tank", "elev": float(r[1])})

    coords: dict[str, tuple[float, float]] = {}
    for r in _rows(sections.get("COORDINATES", "")):
        coords[r[0]] = (float(r[1]), float(r[2]))

    pipes = [
        {
            "id": r[0],
            "from": r[1],
            "to": r[2],
            "length_m": float(r[3]),
            "diameter_mm": float(r[4]),
        }
        for r in _rows(sections.get("PIPES", ""))
    ]
    valves = [
        {
            "id": r[0],
            "from": r[1],
            "to": r[2],
            "diameter_mm": float(r[3]),
            "type": r[4],
            "setting": float(r[5]),
        }
        for r in _rows(sections.get("VALVES", ""))
    ]
    pumps = [{"id": r[0], "from": r[1], "to": r[2]} for r in _rows(sections.get("PUMPS", ""))]

    return {"nodes": nodes, "coords": coords, "pipes": pipes, "valves": valves, "pumps": pumps}


def load_pressure_sensor_ids(raw: str | Path | None = None) -> list[str]:
    """33 pressure-sensor node IDs from the header of ``2018_SCADA_Pressures.csv``.

    Reading the SCADA header is allowed in every stage (it is not a forbidden
    ground-truth file); ``assert_allowed_path`` is still applied.
    """
    path = assert_allowed_path(raw_dir(raw) / PRESSURE_SCADA_2018, stage="osp")
    with path.open(encoding="utf-8", errors="replace") as fh:
        header = fh.readline().strip().split(";")
    return [h.strip() for h in header[1:] if h.strip()]


# ---------------------------------------------------------------------------
# Graph and distance matrices
# ---------------------------------------------------------------------------

def _node_index(nodes: list[dict[str, Any]]) -> dict[str, int]:
    return {n["id"]: i for i, n in enumerate(nodes)}


def compute_node_distances(parsed: dict[str, Any]) -> tuple[list[str], np.ndarray]:
    """All-pairs shortest path over PIPE edges only (official KIOS rule)."""
    node_ids = [n["id"] for n in parsed["nodes"]]
    index = _node_index(parsed["nodes"])
    n = len(node_ids)
    adj = np.full((n, n), np.inf)
    np.fill_diagonal(adj, 0.0)
    for p in parsed["pipes"]:
        iu, iv = index[p["from"]], index[p["to"]]
        w = p["length_m"]
        if w < adj[iu, iv]:
            adj[iu, iv] = w
            adj[iv, iu] = w
    dist = dijkstra(csr_matrix(adj), directed=False)
    return node_ids, dist


def compute_pipe_center_distances(
    parsed: dict[str, Any], node_dist: np.ndarray
) -> tuple[list[str], np.ndarray]:
    """905 x 905 pipe-centre topological distance (metres), official formula."""
    index = _node_index(parsed["nodes"])
    pipes = parsed["pipes"]
    u = np.array([index[p["from"]] for p in pipes], dtype=int)
    v = np.array([index[p["to"]] for p in pipes], dtype=int)
    length = np.array([p["length_m"] for p in pipes], dtype=np.float64)

    nearest_nodes = np.minimum.reduce(
        [
            node_dist[np.ix_(u, u)],
            node_dist[np.ix_(u, v)],
            node_dist[np.ix_(v, u)],
            node_dist[np.ix_(v, v)],
        ]
    )
    dist = nearest_nodes + (length[:, None] + length[None, :]) / 2.0
    np.fill_diagonal(dist, 0.0)
    return [p["id"] for p in pipes], dist


def build_graph_dict(
    parsed: dict[str, Any],
    sensor_ids: list[str],
    *,
    commit: str | None = None,
) -> dict[str, Any]:
    """Assemble ``ltown_graph.json`` (``meta`` first, CONTRACTS.md §4)."""
    coords = parsed["coords"]
    nodes = []
    for n in parsed["nodes"]:
        x, y = coords[n["id"]]
        nodes.append(
            {
                "id": n["id"],
                "kind": n["kind"],
                "x": round(x, 4),
                "y": round(y, 4),
                "elev": round(n["elev"], 4),
            }
        )
    pipes = [
        {"id": p["id"], "from": p["from"], "to": p["to"], "length_m": round(p["length_m"], 4)}
        for p in parsed["pipes"]
    ]
    valves = [
        {
            "id": v["id"],
            "from": v["from"],
            "to": v["to"],
            "type": v["type"],
            "diameter_mm": v["diameter_mm"],
            "setting": v["setting"],
        }
        for v in parsed["valves"]
    ]
    pumps = [{"id": p["id"], "from": p["from"], "to": p["to"]} for p in parsed["pumps"]]

    meta = {
        "schema": "graph/v1",
        "generated_at": generated_at(),
        "git_commit": commit or git_commit(),
        "data_kind": "benchmark",
        "source": "BattLeDIM nominal L-TOWN.inp (Zenodo 4017659) + 2018 SCADA pressure header",
        "stage": "osp",
        "assumptions": [
            "Topolojik mesafe yalnız boru kenarlarıyla hesaplanır; vana/pompa EPANET'te uzunluğu 0 olduğu için resmi D_Mat_L-TOWN.mat ile aynı şekilde kenar sayılmaz.",
            "Rezervuar yüksekliği (head) nodes[].elev alanına yazılmıştır.",
        ],
    }
    return {
        "meta": meta,
        "nodes": nodes,
        "pipes": pipes,
        "sensors": list(sensor_ids),
        "valves": valves,
        "pumps": pumps,
    }


def build_outputs(
    raw: str | Path | None = None,
    out: str | Path | None = None,
    *,
    commit: str | None = None,
) -> dict[str, Any]:
    """Build and write both G0 artefacts; returns a small summary dict."""
    raw_path = raw_dir(raw)
    out_path = data_dir(out)
    out_path.mkdir(parents=True, exist_ok=True)

    inp_path = assert_allowed_path(raw_path / NOMINAL_INP, stage="osp")
    parsed = parse_inp(inp_path)
    sensor_ids = load_pressure_sensor_ids(raw_path)

    kinds = {
        "junction": sum(1 for n in parsed["nodes"] if n["kind"] == "junction"),
        "reservoir": sum(1 for n in parsed["nodes"] if n["kind"] == "reservoir"),
        "tank": sum(1 for n in parsed["nodes"] if n["kind"] == "tank"),
    }
    counts = {
        "nodes": len(parsed["nodes"]),
        **kinds,
        "pipes": len(parsed["pipes"]),
        "sensors": len(sensor_ids),
    }
    missing = [k for k, v in EXPECTED_COUNTS.items() if counts.get(k, 0) != v]
    if missing:  # pragma: no cover - hard sanity gate
        raise ValueError(f"L-TOWN.inp counts mismatch: {counts} (off: {missing})")
    unknown_sensors = [s for s in sensor_ids if s not in parsed["coords"]]
    if unknown_sensors:
        raise ValueError(f"SCADA pressure header has unknown nodes: {unknown_sensors[:5]}")

    graph = build_graph_dict(parsed, sensor_ids, commit=commit)
    node_ids, node_dist = compute_node_distances(parsed)
    pipe_ids, pipe_dist = compute_pipe_center_distances(parsed, node_dist)

    graph_path = out_path / GRAPH_FILENAME
    graph_path.write_text(json.dumps(graph, ensure_ascii=False, indent=1), encoding="utf-8")

    npz_path = out_path / TOPO_DIST_FILENAME
    np.savez_compressed(
        npz_path,
        dist=pipe_dist.astype(np.float64),
        pipe_ids=np.array(pipe_ids, dtype="<U8"),
    )
    return {
        "graph_path": str(graph_path),
        "topo_dist_path": str(npz_path),
        "counts": counts,
        "node_ids": node_ids,
        "node_dist": node_dist,
        "pipe_ids": pipe_ids,
        "pipe_dist": pipe_dist,
    }


# ---------------------------------------------------------------------------
# Loaders for downstream modules (scoring.py, detect.py, localize.py, API)
# ---------------------------------------------------------------------------

def load_graph(path: str | Path | None = None) -> dict[str, Any]:
    p = Path(path) if path is not None else data_dir() / GRAPH_FILENAME
    return json.loads(p.read_text(encoding="utf-8"))


def load_topo_dist(
    path: str | Path | None = None,
) -> tuple[list[str], np.ndarray]:
    p = Path(path) if path is not None else data_dir() / TOPO_DIST_FILENAME
    with np.load(p, allow_pickle=False) as z:
        return [str(x) for x in z["pipe_ids"]], z["dist"].astype(np.float64)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build L-TOWN graph and pipe-centre topo distances")
    parser.add_argument("--raw-dir", default=None, help="Defaults to $HIDROMETRIK_RAW_DIR")
    parser.add_argument("--out-dir", default=None, help="Defaults to $DATA_DIR or data/processed")
    args = parser.parse_args(argv)
    result = build_outputs(args.raw_dir, args.out_dir)
    print("wrote", result["graph_path"])
    print("wrote", result["topo_dist_path"])
    print("counts", json.dumps(result["counts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
