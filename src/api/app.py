"""HydraMetric FastAPI backend (on-prem, read-only decision support).

Serves the frozen artefacts in ``data/processed/`` (CONTRACTS.md v1.2) and the
single-page, offline frontend from ``frontend/`` on the same port (no build, no
CORS).  Every endpoint is a pure read (plus two stateless POST helpers:
CSV upload summary and template report generation); nothing is written to disk.

Run::

    uvicorn src.api.app:app --host 0.0.0.0 --port 8000

Environment:
    DATA_DIR      directory with the processed JSON files (default data/processed)
    OLLAMA_URL    optional local LLM endpoint for report generation (default :11434)
"""
from __future__ import annotations

import io
import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import Body, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.staticfiles import StaticFiles

from src.ml import ltown_topology as lt

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = REPO_ROOT / "frontend"

ALLOWED_STAGES = ("eval_2019", "calibrate", "osp", "train")
ALLOWED_METHODS = ("cusum", "iforest", "threshold")
TARGET_LOSS_PCT = 25.0

app = FastAPI(
    title="HydraMetric",
    version="1.0",
    description="Yeşil Rota — SKA 11: on-prem su kaybı tespit ve 2028 uyum karar destek paneli",
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _data_dir() -> Path:
    env = os.environ.get("DATA_DIR")
    return Path(env) if env else lt.data_dir()


def _load_json(name: str) -> dict[str, Any]:
    path = _data_dir() / name
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"{name} henüz üretilmedi (data/processed)")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # pragma: no cover - corrupted artefact
        raise HTTPException(status_code=500, detail=f"{name} okunamadı: {exc}")


def _ollama_url() -> str:
    return os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")


def _ollama_available(timeout: float = 0.25) -> bool:
    try:
        with urllib.request.urlopen(_ollama_url() + "/api/tags", timeout=timeout) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


# ---------------------------------------------------------------------------
# Health and SCADA (L-Town) endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health() -> dict[str, Any]:
    """Service liveness + whether a local Ollama instance responds."""
    return {"status": "ok", "ollama": _ollama_available()}


@app.get("/api/scada/network")
def scada_network() -> dict[str, Any]:
    """785 nodes (kind junction|reservoir|tank), 905 pipes, 33 sensors, PRV/pump."""
    return _load_json("ltown_graph.json")


@app.get("/api/scada/demo-steps")
def scada_demo_steps() -> dict[str, Any]:
    """Four-step L-Town map demo (K3 owner: nazire-claude)."""
    return _load_json("demo_steps.json")


@app.get("/api/scada/benchmark")
def scada_benchmark() -> dict[str, Any]:
    """Official BattLeDIM 2019 scoring table (official_23 + new_19 + IF baseline)."""
    return _load_json("battledim_2019.json")


@app.get("/api/scada/alarms")
def scada_alarms(
    stage: str = Query("eval_2019"),
    method: str = Query("cusum"),
) -> dict[str, Any]:
    """Alarm list for a stage; ``method=iforest`` returns the baseline alarm file."""
    if stage not in ALLOWED_STAGES:
        raise HTTPException(status_code=400, detail=f"stage şunlardan biri olmalı: {ALLOWED_STAGES}")
    if method not in ALLOWED_METHODS:
        raise HTTPException(status_code=400, detail=f"method şunlardan biri olmalı: {ALLOWED_METHODS}")
    name = f"alarms_{stage}.json" if method in ("cusum", "threshold") else f"alarms_{stage}_iforest.json"
    return _load_json(name)


@app.get("/api/scada/locations")
def scada_locations(stage: str = Query("eval_2019")) -> dict[str, Any]:
    """Localization output (top-3 pipes + 300 m radius) for a stage."""
    if stage not in ALLOWED_STAGES:
        raise HTTPException(status_code=400, detail=f"stage şunlardan biri olmalı: {ALLOWED_STAGES}")
    return _load_json(f"locations_{stage}.json")


# ---------------------------------------------------------------------------
# OSP (K3 placement / roving meters), LoRaWAN, Türkiye (K1)
# ---------------------------------------------------------------------------

@app.post("/api/scada/simulate-leak")
def simulate_leak(body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
    """Live K3 simulation on precomputed WNTR signatures: {pipe_id?, rate_m3h?, layout?, seed?}; no pipe_id = random."""
    from src.osp.live import simulate  # numpy kurulumu ilk cagrida
    pipe_id, rate, seed = body.get("pipe_id"), body.get("rate_m3h", 6), body.get("seed")
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        raise HTTPException(status_code=400, detail="rate_m3h sayı olmalı")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int) or seed < 0):
        raise HTTPException(status_code=400, detail="seed sıfır ya da pozitif tam sayı olmalı")
    try:
        return simulate(pipe_id, float(rate), body.get("layout", "fixed8"), seed)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/osp/placement")
def osp_placement(
    k: int | None = Query(None, description="sensor budget (e.g. 8)"),
    mode: str | None = Query(None, description="random | coverage | hybrid"),
    window: str | None = Query(None, description="daily | night_02_05"),
    noise_m: float | None = Query(None),
    rate_m3h: float | None = Query(None),
    lost_sensors: int | None = Query(None),
) -> dict[str, Any]:
    """Filtered rows of Experiment A (osp_exp_a.json)."""
    data = _load_json("osp_exp_a.json")

    def _keep(run: dict[str, Any]) -> bool:
        if k is not None and run.get("k") != k:
            return False
        if mode is not None and run.get("mode") != mode:
            return False
        if window is not None and run.get("window") != window:
            return False
        if noise_m is not None and run.get("noise_m") is not None:
            if abs(float(run["noise_m"]) - noise_m) > 1e-9:
                return False
        if rate_m3h is not None and run.get("rate_m3h") is not None:
            if abs(float(run["rate_m3h"]) - rate_m3h) > 1e-9:
                return False
        if lost_sensors is not None and run.get("lost_sensors") != lost_sensors:
            return False
        return True

    runs = [r for r in data.get("runs", []) if _keep(r)]
    payload: dict[str, Any] = {"meta": data.get("meta"), "runs": runs}
    if "main_config" in data:
        payload["main_config"] = data["main_config"]
    return payload


@app.get("/api/osp/roving")
def osp_roving() -> dict[str, Any]:
    """Experiment B: 8 fixed vs 5 fixed + 3 roving sensors (osp_exp_b.json)."""
    return _load_json("osp_exp_b.json")


@app.get("/api/lorawan")
def lorawan() -> dict[str, Any]:
    """LoRaWAN delivery simulation (Z3): rows + radio budget."""
    return _load_json("lorawan.json")


@app.get("/api/turkey/izsu")
def turkey_izsu() -> dict[str, Any]:
    """İZSU district water balance 2019-2023 (K1, open data)."""
    return _load_json("turkey_izsu.json")


@app.get("/api/turkey/iski")
def turkey_iski() -> dict[str, Any]:
    """İSKİ faults per 1000 buildings: Ridge vs naive (K1, open data)."""
    return _load_json("turkey_iski.json")


# ---------------------------------------------------------------------------
# CSV upload summary (stateless, never written to disk)
# ---------------------------------------------------------------------------

_TR_MAP = str.maketrans(
    {
        "İ": "I", "I": "I", "ı": "I",
        "Ş": "S", "ş": "S", "Ğ": "G", "ğ": "G",
        "Ü": "U", "ü": "U", "Ö": "O", "ö": "O",
        "Ç": "C", "ç": "C",
    }
)


def _norm_key(name: Any) -> str:
    s = str(name).translate(_TR_MAP).upper()
    return re.sub(r"[^A-Z0-9]+", "_", s).strip("_")


_CSV_SYNONYMS: dict[str, set[str]] = {
    "year": {"YIL", "YEAR", "YILI"},
    "district": {"ILCE", "ILCE_ADI", "DISTRICT", "ILCESI"},
    "system_input_m3": {
        "SISTEME_GIREN_SU_MIKTARI", "SISTEME_GIREN_M3", "SISTEME_GIREN_SU", "SYSTEM_INPUT_M3", "INPUT_M3",
    },
    "authorized_m3": {"IZINLI_TUKETIM", "AUTHORIZED_M3"},
    "billed_authorized_m3": {
        "FATURALANAN_IZINLI_SU_TUKETIMI", "FATURALANAN_IZINLI_TUKETIM", "BILLED_AUTHORIZED_M3",
    },
    "unbilled_authorized_m3": {
        "FATURALANMAYAN_IZINLI_TUKETIM", "BEDELSIZ_SU", "BEDELSIZ_SU_MIKTARI",
        "UNBILLED_AUTHORIZED_M3", "UNBILLED_M3",
    },
    "revenue_m3": {
        "GELIR_GETIREN_SU_MIKTARI", "SATILAN_SU", "SATILAN_SU_MIKTARI", "REVENUE_M3",
        "FATURALANAN_SU", "FATURALANAN_M3",
    },
    "non_revenue_m3": {"GELIR_GETIRMEYEN_SU_MIKTARI", "NON_REVENUE_M3"},
    "loss_m3": {"SU_KAYIPLARI", "KAYIP_M3", "KAYIPLAR", "LOSS_M3", "LOSS"},
    "physical_m3": {"FIZIKI_KAYIP", "FIZIKI_KAYIPLAR", "FIZIKI_SU_KAYBI", "PHYSICAL_M3"},
    "apparent_m3": {"IDARI_KAYIP", "IDARI_KAYIPLAR", "IDARI_SU_KAYBI", "APPARENT_M3"},
}

# Same four IWA identities as src/turkey/izsu.py (CONTRACTS.md §3.7): left == sum(right), tolerance 1 m3
IWA_IDENTITIES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("input=authorized+loss", "system_input_m3", ("authorized_m3", "loss_m3")),
    ("loss=physical+apparent", "loss_m3", ("physical_m3", "apparent_m3")),
    ("authorized=billed+unbilled", "authorized_m3", ("billed_authorized_m3", "unbilled_authorized_m3")),
    ("input=revenue+non_revenue", "system_input_m3", ("revenue_m3", "non_revenue_m3")),
)
IWA_TOLERANCE_M3 = 1.0


def _match_columns(columns: list[Any]) -> dict[str, str]:
    """Map our canonical keys to the actual CSV column names (first match)."""
    normalized = {_norm_key(c): str(c) for c in columns}
    found: dict[str, str] = {}
    for key, syns in _CSV_SYNONYMS.items():
        for col in columns:
            if _norm_key(col) in syns:
                found[key] = str(col)
                break
    return found


_DOT_THOUSANDS_RE = re.compile(r"^\d{1,3}(?:\.\d{3})+$")


def _to_float(value: Any) -> float | None:
    """Tolerant number parsing: Turkish decimal comma, Turkish thousand dots ("1.200.000"), missing → None."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        v = float(value)
        return v if pd.notna(v) else None
    s = str(value).strip()
    if s == "" or s.lower() in {"nan", "none", "null", "-", "na", "n/a"}:
        return None
    cleaned = s.replace(" ", "").replace("\u00a0", "")
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    elif _DOT_THOUSANDS_RE.match(cleaned.lstrip("-")) and not cleaned.lstrip("-").startswith("0"):
        # Turkish thousand separators ("1.200.000", "1.200" → 1200000, 1200);
        # plain decimals such as "0.427" or "12.34" keep their dot.
        cleaned = cleaned.replace(".", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _to_int(value: Any) -> int | None:
    f = _to_float(value)
    return None if f is None else int(round(f))


def _decode_csv_bytes(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1254", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _parse_csv(text: str) -> pd.DataFrame:
    head = next((ln for ln in text.splitlines() if ln.strip()), "")
    sep = ";" if head.count(";") > head.count(",") else ("," if head.count(",") else None)
    kwargs: dict[str, Any] = {"dtype": str, "keep_default_na": False}
    if sep is not None:
        kwargs["sep"] = sep
    else:
        kwargs["sep"] = None
        kwargs["engine"] = "python"
    return pd.read_csv(io.StringIO(text.strip()), **kwargs)


def summarize_izsu_csv(text: str, filename: str) -> dict[str, Any]:
    """Summarise an uploaded İZSU-style district water-balance CSV (§3.7 shape)."""
    try:
        df = _parse_csv(text)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"CSV okunamadı: {type(exc).__name__}: {exc}")
    if df.empty:
        raise HTTPException(status_code=422, detail="CSV boş")
    cols = _match_columns(list(df.columns))
    missing = [k for k in ("year", "district", "system_input_m3", "loss_m3") if k not in cols]
    if missing:
        raise HTTPException(
            status_code=422,
            detail=(
                "CSV sütunları eksik: " + ", ".join(missing)
                + ". Beklenen: YIL, ILCE, SU_KAYIPLARI, SISTEME_GIREN_SU_MIKTARI (isteğe bağlı SATILAN_SU, BEDELSIZ_SU, FIZIKI_KAYIP, IDARI_KAYIP)."
            ),
        )

    rows: list[dict[str, Any]] = []
    key_cols = {cols["year"], cols["district"]}
    extra_cols = [c for c in df.columns if c not in key_cols]
    raw_sigs: dict[tuple[str, int], tuple[Any, ...]] = {}
    for _, r in df.iterrows():
        year = _to_int(r[cols["year"]])
        district = str(r[cols["district"]]).strip()
        if year is None or district == "":
            continue
        # signature over ALL other raw columns (same rule as izsu.py: identical in every column)
        sig_vals = []
        for c in extra_cols:
            cell = r[c]
            num = _to_float(cell)
            sig_vals.append(num if num is not None else str(cell).strip())
        raw_sigs[(district, int(year))] = tuple(sig_vals)
        sys_in = _to_float(r[cols["system_input_m3"]])
        loss = _to_float(r[cols["loss_m3"]])
        loss_pct: float | None = None
        gap: float | None = None
        if sys_in is not None and sys_in > 0 and loss is not None:
            loss_pct = round(loss / sys_in * 100.0, 2)
            gap = round(loss_pct - TARGET_LOSS_PCT, 2)
        rows.append(
            {
                "district": district,
                "year": int(year),
                "system_input_m3": sys_in,
                "authorized_m3": _to_float(r[cols["authorized_m3"]]) if "authorized_m3" in cols else None,
                "billed_authorized_m3": (
                    _to_float(r[cols["billed_authorized_m3"]]) if "billed_authorized_m3" in cols else None
                ),
                "unbilled_authorized_m3": (
                    _to_float(r[cols["unbilled_authorized_m3"]]) if "unbilled_authorized_m3" in cols else None
                ),
                "revenue_m3": _to_float(r[cols["revenue_m3"]]) if "revenue_m3" in cols else None,
                "non_revenue_m3": _to_float(r[cols["non_revenue_m3"]]) if "non_revenue_m3" in cols else None,
                "loss_m3": loss,
                "loss_pct": loss_pct,
                "physical_m3": _to_float(r[cols["physical_m3"]]) if "physical_m3" in cols else None,
                "apparent_m3": _to_float(r[cols["apparent_m3"]]) if "apparent_m3" in cols else None,
                "gap_to_25pct": gap,
                "quality_flag": None,
                "balance_issues": [],
            }
        )
    if not rows:
        raise HTTPException(status_code=422, detail="Geçerli satır bulunamadı (yıl/ilçe/debi alanlarını kontrol edin)")

    rows.sort(key=lambda r: (r["year"], r["district"]))

    # --- data-quality flags (§3.7): identical 2019 & 2020 rows + IWA identity gaps where columns exist
    by_key = {(r["district"], r["year"]): r for r in rows}
    for (district, year), row in by_key.items():
        if year != 2019:
            continue
        other = by_key.get((district, 2020))
        if other is None:
            continue
        sig19 = raw_sigs.get((district, 2019), ())
        sig20 = raw_sigs.get((district, 2020), ())
        if sig19 and sig19 == sig20:
            row["quality_flag"] = "duplicate_row_2019_2020"
            other["quality_flag"] = "duplicate_row_2019_2020"
    for r in rows:
        for identity, left, rights in IWA_IDENTITIES:
            values = [r[left], *(r[name] for name in rights)]
            if any(v is None for v in values):
                continue
            gap_m3 = r[left] - sum(r[name] for name in rights)
            if abs(gap_m3) > IWA_TOLERANCE_M3:
                r["balance_issues"].append({"identity": identity, "gap_m3": float(gap_m3)})

    years = sorted({r["year"] for r in rows})
    latest = years[-1]
    totals: list[dict[str, Any]] = []
    for y in years:
        sel = [r for r in rows if r["year"] == y]
        # denominator excludes rows whose loss is missing/null (consistent numerator/denominator, #209)
        paired = [r for r in sel if r["system_input_m3"] is not None and r["loss_m3"] is not None]
        tin = sum(r["system_input_m3"] for r in paired)
        tloss = sum(r["loss_m3"] for r in paired)
        totals.append(
            {
                "year": y,
                "system_input_m3": round(tin, 2),
                "loss_m3": round(tloss, 2),
                "loss_pct": round(tloss / tin * 100.0, 2) if tin > 0 else None,
                "rows": len(sel),
            }
        )
    above = sorted(
        [
            r
            for r in rows
            if r["year"] == latest and r["gap_to_25pct"] is not None and r["gap_to_25pct"] > 0
        ],
        key=lambda r: -r["gap_to_25pct"],
    )
    meta = {
        "schema": "turkey_upload/v1",
        "generated_at": _now_iso(),
        "git_commit": lt.git_commit(),
        "data_kind": "open_data",
        "source": filename,
        "stage": None,
        "assumptions": [
            "Yüklenen CSV diske yazılmadı; özet yalnız yanıt olarak döndürüldü",
            "loss_pct = loss_m3 / system_input_m3 × 100; gap_to_25pct = loss_pct − 25",
            "0 bir değerdir; eksik hücre null kalır (0 ile doldurulmaz)",
        ],
    }
    return {
        "meta": meta,
        "target_loss_pct": TARGET_LOSS_PCT,
        "districts": rows,
        "totals": totals,
        "summary": {
            "latest_year": latest,
            "districts_above_target": [r["district"] for r in above],
            "duplicate_districts": sorted({
                r["district"] for r in rows if r["quality_flag"] == "duplicate_row_2019_2020"
            }),
            "rows_with_balance_issues": sum(1 for r in rows if r["balance_issues"]),
            "n_rows": len(rows),
            "n_latest_year": sum(1 for r in rows if r["year"] == latest),
            "rows_with_missing_input": sum(1 for r in rows if r["loss_pct"] is None),
        },
    }


@app.post("/api/turkey/upload-csv")
async def turkey_upload_csv(file: UploadFile = File(...)) -> dict[str, Any]:
    """Summarise an uploaded CSV in §3.7 shape (stateless; nothing is written)."""
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV 5 MB sınırını aşıyor")
    text = _decode_csv_bytes(raw)
    return summarize_izsu_csv(text, file.filename or "upload.csv")


# ---------------------------------------------------------------------------
# Report generation (stateless template; optional local Ollama)
# ---------------------------------------------------------------------------

@app.post("/api/report/generate")
def report_generate(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Generate the ministry/green-certificate report text from report_input (§3.9).

    Accepts either:
      * the §3.9 ``report_input`` JSON (optionally wrapped as ``{"input": {...}, "use_ollama": false}``), or
      * a convenience body ``{"district": "KINIK", "year": 2023, "use_ollama": false}``
        which is converted via ``report.build_input(turkey_izsu.json, ...)``.
    Only numbers already present in the input may appear in the text
    (``numbers_checked`` verifies it; template is the default).
    """
    try:
        from src.turkey import report as report_mod
    except Exception as exc:  # pragma: no cover - module missing
        raise HTTPException(status_code=500, detail=f"rapor modülü yüklenemedi: {exc}")

    payload = dict(body or {})
    use_ollama = bool(payload.pop("use_ollama", False))
    try:
        if isinstance(payload.get("input"), dict):
            inp = payload["input"]
        elif "numbers" in payload and "municipality" in payload:
            inp = payload
        elif "district" in payload and "year" in payload:
            izsu = _load_json("turkey_izsu.json")
            try:
                inp = report_mod.build_input(
                    izsu,
                    str(payload["district"]),
                    int(payload["year"]),
                    payload.get("field_order"),
                    payload.get("ek4_status", "D"),
                )
            except KeyError as exc:
                raise HTTPException(status_code=404, detail=str(exc))
        else:
            raise HTTPException(
                status_code=422,
                detail="Gövde §3.9 report_input ya da {district, year} olmalı (isteğe bağlı use_ollama)",
            )
        out = report_mod.generate(inp, use_ollama=use_ollama)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"rapor üretilemedi: {type(exc).__name__}: {exc}")
    return out


# ---------------------------------------------------------------------------
# Static single-page frontend (same port, no CORS, fully offline)
# ---------------------------------------------------------------------------

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
