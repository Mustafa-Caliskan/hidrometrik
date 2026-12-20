"""Tests for the nominal L-TOWN topology builder (``src/ml/ltown_topology.py``)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pytest

from src.ml import ltown_topology as lt
from src.ml.guards import assert_allowed_path

REPO_ROOT = Path(__file__).resolve().parents[1]
PROCESSED = REPO_ROOT / "data" / "processed"

MINI_INP = """
[JUNCTIONS]
;ID  Elev  Demand  Pattern
 n1  10.0  0.0  P1
 n2  12.0  0.0  P1

[RESERVOIRS]
;ID  Head  Pattern
 R1  50.0

[TANKS]
;ID  Elevation  InitLevel  MinLevel  MaxLevel  Diameter  MinVol  VolCurve
 T1  40.0  3.5  0.0  4.0  16.0  0.0

[PIPES]
;ID  Node1  Node2  Length  Diameter  Roughness  MinorLoss  Status
 p1  n1  n2  10.0  100.0  130.0  0.0  Open
 p2  n2  R1  20.0  100.0  130.0  0.0  Open

[VALVES]
;ID  Node1  Node2  Diameter  Type  Setting  MinorLoss
 V1  n1  n2  100.0  TCV  1.0  0.0

[PUMPS]
;ID  Node1  Node2  Parameters
 PUMP_1  n1  T1  HEAD 1

[COORDINATES]
;Node  X-Coord  Y-Coord
 n1  0.0  0.0
 n2  30.0  40.0
 R1  100.0  100.0
 T1  50.0  80.0
"""


def _write_mini(tmp_path: Path) -> Path:
    inp = tmp_path / "mini.inp"
    inp.write_text(MINI_INP, encoding="utf-8")
    return inp


def test_parse_inp_and_node_distances_pipes_only(tmp_path):
    parsed = lt.parse_inp(_write_mini(tmp_path))
    assert [n["id"] for n in parsed["nodes"]] == ["n1", "n2", "R1", "T1"]
    kinds = {n["id"]: n["kind"] for n in parsed["nodes"]}
    assert kinds == {"n1": "junction", "n2": "junction", "R1": "reservoir", "T1": "tank"}
    assert len(parsed["pipes"]) == 2
    assert parsed["valves"][0]["id"] == "V1"
    assert parsed["pumps"][0]["id"] == "PUMP_1"

    node_ids, d = lt.compute_node_distances(parsed)
    assert node_ids == ["n1", "n2", "R1", "T1"]
    i = {n: k for k, n in enumerate(node_ids)}
    # pipe edges only: n1-n2 10 m, n2-R1 20 m, n1-R1 30 m
    assert d[i["n1"], i["n2"]] == pytest.approx(10.0)
    assert d[i["n2"], i["R1"]] == pytest.approx(20.0)
    assert d[i["n1"], i["R1"]] == pytest.approx(30.0)
    # valves/pumps carry length 0 in EPANET and are NOT edges (official rule)
    assert np.isinf(d[i["n1"], i["T1"]])
    assert np.isinf(d[i["n2"], i["T1"]])
    assert np.allclose(np.diag(d), 0.0)


def test_pipe_center_distances_formula(tmp_path):
    parsed = lt.parse_inp(_write_mini(tmp_path))
    _, dnode = lt.compute_node_distances(parsed)
    pipe_ids, dp = lt.compute_pipe_center_distances(parsed, dnode)
    assert pipe_ids == ["p1", "p2"]
    # p1 (n1-n2, 10 m) vs p2 (n2-R1, 20 m):
    # min node dist = D[n2,n2] = 0, + L1/2 + L2/2 = 5 + 10 = 15
    assert dp[0, 0] == 0.0 and dp[1, 1] == 0.0
    assert dp[0, 1] == pytest.approx(15.0)
    assert dp[1, 0] == pytest.approx(15.0)


def test_build_graph_dict_meta_first_and_kinds(tmp_path):
    parsed = lt.parse_inp(_write_mini(tmp_path))
    graph = lt.build_graph_dict(parsed, ["n1", "n2"], commit="abc1234")
    assert list(graph.keys()) == ["meta", "nodes", "pipes", "sensors", "valves", "pumps"]
    assert graph["meta"]["schema"] == "graph/v1"
    assert graph["meta"]["git_commit"] == "abc1234"
    assert graph["meta"]["data_kind"] == "benchmark"
    assert graph["sensors"] == ["n1", "n2"]
    for node in graph["nodes"]:
        assert set(node.keys()) == {"id", "kind", "x", "y", "elev"}
        assert node["kind"] in {"junction", "reservoir", "tank"}
    r1 = next(n for n in graph["nodes"] if n["id"] == "R1")
    assert r1["elev"] == 50.0 and r1["x"] == 100.0 and r1["y"] == 100.0
    assert graph["pipes"][0] == {"id": "p1", "from": "n1", "to": "n2", "length_m": 10.0}
    assert graph["pumps"] == [{"id": "PUMP_1", "from": "n1", "to": "T1"}]


def test_build_outputs_on_synthetic_raw_dir(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    out = tmp_path / "processed"
    raw.mkdir()
    (raw / "L-TOWN.inp").write_text(MINI_INP, encoding="utf-8")
    (raw / "2018_SCADA_Pressures.csv").write_text(
        "Timestamp;n1;n2\n2018-01-01 00:00:00;28,92;33,87\n", encoding="utf-8"
    )
    # a forbidden file present in the folder must never be opened by the builder
    (raw / "L-TOWN_Real.inp").write_text(MINI_INP, encoding="utf-8")
    monkeypatch.setattr(
        lt,
        "EXPECTED_COUNTS",
        {"nodes": 4, "junction": 2, "reservoir": 1, "tank": 1, "pipes": 2, "sensors": 2},
    )
    result = lt.build_outputs(raw, out, commit="deadbeef")
    assert Path(result["graph_path"]).exists()
    assert Path(result["topo_dist_path"]).exists()

    graph = json.loads(Path(result["graph_path"]).read_text(encoding="utf-8"))
    assert list(graph.keys())[0] == "meta"
    assert graph["meta"]["git_commit"] == "deadbeef"
    assert graph["sensors"] == ["n1", "n2"]
    assert len(graph["nodes"]) == 4

    pipe_ids, dist = lt.load_topo_dist(result["topo_dist_path"])
    assert pipe_ids == ["p1", "p2"]
    assert dist.shape == (2, 2)
    assert dist[0, 1] == pytest.approx(15.0)

    # guard still refuses the real model in every stage
    with pytest.raises(PermissionError):
        assert_allowed_path(raw / "L-TOWN_Real.inp", stage="osp")


def _raw_or_skip() -> Path:
    env = os.environ.get("HIDROMETRIK_RAW_DIR")
    if not env or not (Path(env) / "L-TOWN.inp").exists():
        pytest.skip("HIDROMETRIK_RAW_DIR (with L-TOWN.inp) not set")
    return Path(env)


def test_real_ltown_counts_and_exports():
    raw = _raw_or_skip()
    parsed = lt.parse_inp(raw / "L-TOWN.inp")
    assert len(parsed["nodes"]) == 785
    kinds = {k: sum(1 for n in parsed["nodes"] if n["kind"] == k) for k in ("junction", "reservoir", "tank")}
    assert kinds == {"junction": 782, "reservoir": 2, "tank": 1}
    assert len(parsed["pipes"]) == 905
    assert len(parsed["valves"]) == 3
    assert len(parsed["pumps"]) == 1
    assert len(parsed["coords"]) == 785

    sensors = lt.load_pressure_sensor_ids(raw)
    assert len(sensors) == 33
    assert all(s in parsed["coords"] for s in sensors)

    # frozen artefacts committed in data/processed (G0)
    graph_path = PROCESSED / "ltown_graph.json"
    npz_path = PROCESSED / "ltown_topo_dist.npz"
    if not (graph_path.exists() and npz_path.exists()):
        pytest.skip("processed G0 artefacts not built")
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    assert list(graph.keys())[0] == "meta"
    assert len(graph["nodes"]) == 785 and len(graph["pipes"]) == 905 and len(graph["sensors"]) == 33
    assert {n["kind"] for n in graph["nodes"]} == {"junction", "reservoir", "tank"}

    pipe_ids, dist = lt.load_topo_dist(npz_path)
    assert len(pipe_ids) == 905 and dist.shape == (905, 905)
    assert np.allclose(np.diag(dist), 0.0)
    assert np.allclose(dist, dist.T, equal_nan=True)
    # official D_Mat_L-TOWN.mat cross-check (pipes-only graph → disconnected Area C / R nodes)
    assert int((~np.isfinite(dist)).sum()) == 225474
    p = {pid: i for i, pid in enumerate(pipe_ids)}
    assert dist[p["p257"], p["p257"]] == 0.0
    assert dist[p["p257"], p["p277"]] == pytest.approx(269.6846, abs=1e-3)
