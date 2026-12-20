"""Build two small, offline map assets for the frontend (served from frontend/assets/).

1. ltown_pipes.json  - per-pipe diameter and roughness from the NOMINAL L-TOWN.inp
                       (never L-TOWN_Real.inp), along-pipe distance of every pipe to the
                       demo leak, and for each demo step the pipes within 300 m along the
                       pipes of the most likely pipe (the real search area behind the circle).
2. izmir_ilce.json   - simplified district outlines of İzmir from OpenStreetMap
                       (Overpass export), projected to km, keyed to the İZSU district names.

Usage:
    HIDROMETRIK_RAW_DIR=/path/to/raw python -m src.web_assets
Raw inputs:
    $RAW/battledim/L-TOWN.inp                    (Zenodo 4017659, nominal model)
    $RAW/izmir_ilce/overpass_izmir_ilce.json     (Overpass "out geom", admin_level=6 in İzmir)
"""
from __future__ import annotations

import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.ml.ltown_topology import parse_inp

REPO = Path(__file__).resolve().parents[1]
ASSETS = REPO / "frontend" / "assets"
PROCESSED = REPO / "data" / "processed"
SEARCH_RADIUS_M = 300

# İZSU tablosunda adı geçmeyen 11 ilçe: MERKEZ satırının bunları kapsadığı VARSAYILIYOR.
MERKEZ_GROUP = ["Balçova", "Bayraklı", "Bornova", "Buca", "Çiğli", "Gaziemir", "Güzelbahçe",
                "Karabağlar", "Karşıyaka", "Konak", "Narlıdere"]


def raw_dir() -> Path:
    return Path(os.environ.get("HIDROMETRIK_RAW_DIR", REPO / "data" / "raw"))


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def tr_upper(s: str) -> str:
    return s.replace("i", "İ").replace("ı", "I").upper()


# --------------------------------------------------------------------------- L-Town pipes

def _roughness(inp_path: Path) -> dict[str, float]:
    text = inp_path.read_text(encoding="utf-8", errors="replace")
    sec = text.split("[PIPES]", 1)[1].split("[", 1)[0]
    out = {}
    for line in sec.splitlines():
        line = line.split(";")[0].strip()
        if line:
            r = line.split()
            out[r[0]] = float(r[5])
    return out


def build_pipes() -> dict:
    inp = raw_dir() / "battledim" / "L-TOWN.inp"
    assert inp.name == "L-TOWN.inp", "only the nominal model may be read"
    parsed = parse_inp(inp)
    rough = _roughness(inp)

    demo = json.loads((PROCESSED / "demo_steps.json").read_text(encoding="utf-8"))
    topo = np.load(PROCESSED / "ltown_topo_dist.npz", allow_pickle=True)
    ids = [str(x) for x in topo["pipe_ids"]]
    idx = {p: i for i, p in enumerate(ids)}
    dist = topo["dist"]
    length = {p["id"]: p["length_m"] for p in parsed["pipes"]}

    leak = demo["leak"]["pipe_id"]
    to_leak = dist[idx[leak]]

    zones = []
    for st in demo["steps"]:
        loc = st.get("location")
        if not loc:
            zones.append(None)
            continue
        best = loc["pipe_ids"][0]
        inside = [ids[j] for j in np.flatnonzero(dist[idx[best]] <= SEARCH_RADIUS_M)]
        total = sum(length[p] for p in inside)
        # sanity: same numbers as the story panel
        assert round(float(dist[idx[best], idx[leak]])) == st["distance_to_leak_m"], st["step"]
        assert abs(total - st["search_pipe_length_m"]) <= 1, (st["step"], total, st["search_pipe_length_m"])
        zones.append({"step": st["step"], "best": best, "pipes": inside, "length_m": round(total)})

    def _m(v: float):
        return round(float(v)) if np.isfinite(v) else None  # bağlantısız boru: boru yolu yok

    pipes = {p["id"]: [p["diameter_mm"], rough[p["id"]], _m(to_leak[idx[p["id"]]])]
             for p in parsed["pipes"]}
    return {
        "meta": {
            "schema": "web_ltown_pipes/v1",
            "generated_at": now(),
            "data_kind": "simulation",
            "source": "nominal L-TOWN.inp (Zenodo 4017659) + data/processed/ltown_topo_dist.npz + demo_steps.json",
            "stage": "demo",
            "assumptions": [
                "çap ve pürüzlülük ayarlanmamış (nominal) modelden; gerçek boru değerleri değildir",
                "pürüzlülük Hazen-Williams C katsayısı: yüksek değer daha düzgün iç yüzey",
                "mesafeler boru boyunca (kuş uçuşu değil), boru ortasından boru ortasına",
                "arama bölgesi: en olası borudan boru boyunca 300 m içindeki borular",
            ],
        },
        "fields": ["diameter_mm", "roughness_c", "to_leak_m"],
        "leak_pipe": leak,
        "pipes": pipes,
        "zones": zones,
    }


# --------------------------------------------------------------------------- İzmir districts

LAT0, LON0 = 38.42, 27.14
KX = math.cos(math.radians(LAT0)) * 111.32
KY = 110.57


def proj(lat: float, lon: float) -> tuple[float, float]:
    return (lon - LON0) * KX, -(lat - LAT0) * KY


def _rings(ways: list[list[tuple[float, float]]]) -> list[list[tuple[float, float]]]:
    """Join way pieces end to end into closed rings."""
    pieces = [w[:] for w in ways if len(w) > 1]
    rings = []
    while pieces:
        ring = pieces.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for k, w in enumerate(pieces):
                if w[0] == ring[-1]:
                    ring += w[1:]
                elif w[-1] == ring[-1]:
                    ring += w[-2::-1]
                elif w[-1] == ring[0]:
                    ring = w[:-1] + ring
                elif w[0] == ring[0]:
                    ring = w[:0:-1] + ring
                else:
                    continue
                pieces.pop(k)
                changed = True
                break
        rings.append(ring)
    return rings


def _dp(pts: list[tuple[float, float]], tol: float) -> list[tuple[float, float]]:
    """Douglas-Peucker (iterative)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1e-9
        best, bi = -1.0, -1
        for i in range(a + 1, b):
            d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / n
            if d > best:
                best, bi = d, i
        if best > tol:
            keep[bi] = True
            stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def _area_centroid(r: list[tuple[float, float]]) -> tuple[float, float, float]:
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
        c = x1 * y2 - x2 * y1
        a += c
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    a /= 2
    if abs(a) < 1e-12:
        return 0.0, r[0][0], r[0][1]
    return abs(a), cx / (6 * a), cy / (6 * a)


def build_izmir(tol_km: float = 0.12) -> dict:
    src = raw_dir() / "izmir_ilce" / "overpass_izmir_ilce.json"
    osm = json.loads(src.read_text(encoding="utf-8"))
    izsu = json.loads((PROCESSED / "turkey_izsu.json").read_text(encoding="utf-8"))
    izsu_names = {d["district"] for d in izsu["districts"]}

    districts = []
    for el in osm["elements"]:
        name = el["tags"]["name"]
        outer = [[proj(g["lat"], g["lon"]) for g in m["geometry"]]
                 for m in el.get("members", []) if m.get("type") == "way" and m.get("role") == "outer"
                 and m.get("geometry")]
        # kapalı halkada uçlar aynı nokta: ikiye bölüp sadeleştir
        rings = [_dp(r[: len(r) // 2 + 1], tol_km) + _dp(r[len(r) // 2:], tol_km)[1:] for r in _rings(outer)]
        rings = [r for r in rings if len(r) >= 4]
        d = " ".join("M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in r[:-1]) + "Z" for r in rings)
        big = max(rings, key=lambda r: _area_centroid(r)[0])
        _, lx, ly = _area_centroid(big)
        key = tr_upper(name)
        if name in MERKEZ_GROUP:
            key = "MERKEZ"
        assert key in izsu_names, f"İZSU tablosunda karşılığı yok: {name} -> {key}"
        districts.append({"name": name, "izsu": key, "label": [round(lx, 2), round(ly, 2)], "d": d})
    assert len(districts) == 30, len(districts)

    xs = [float(v) for d in districts for v in d["d"].replace("M", " ").replace("L", " ").replace("Z", " ").split()[0::2]]
    ys = [float(v) for d in districts for v in d["d"].replace("M", " ").replace("L", " ").replace("Z", " ").split()[1::2]]
    return {
        "meta": {
            "schema": "web_izmir_ilce/v1",
            "generated_at": now(),
            "data_kind": "real",
            "source": "© OpenStreetMap katkıcıları (ODbL), Overpass API, admin_level=6, İzmir",
            "stage": "demo",
            "assumptions": [
                "sınırlar sadeleştirildi (~120 m); harita gösterim içindir, resmî sınır değildir",
                "İZSU'nun MERKEZ satırının kapsadığı ilçeler kaynakta yazmıyor; tabloda adı geçmeyen "
                "11 ilçe (" + ", ".join(MERKEZ_GROUP) + ") olduğu varsayıldı",
                "SEFERİHİSAR-MENDERES satırı (2022+) ayrı bir şebeke; haritada yeri yok, yalnız tabloda",
                "koordinatlar km, (38,42 K; 27,14 D) merkezli eşdikdörtgen izdüşüm",
            ],
        },
        "bbox_km": [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)],
        "merkez_group": MERKEZ_GROUP,
        "districts": districts,
    }


def write(name: str, obj: dict) -> Path:
    path = ASSETS / name
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return path


def main() -> None:
    for name, obj in (("ltown_pipes.json", build_pipes()), ("izmir_ilce.json", build_izmir())):
        p = write(name, obj)
        print(f"{p.relative_to(REPO)}  {p.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
