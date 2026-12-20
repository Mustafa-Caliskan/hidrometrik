"""Shared helpers for the K1 Türkiye module (CONTRACTS.md §2, §3.7)."""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = REPO_ROOT / "data" / "processed"

_TR_UPPER = str.maketrans({"i": "İ", "ı": "I"})


def raw_dir() -> Path:
    """Raw data root from HIDROMETRIK_RAW_DIR (CONTRACTS.md §1)."""
    value = os.environ.get("HIDROMETRIK_RAW_DIR")
    if not value:
        raise RuntimeError("HIDROMETRIK_RAW_DIR is not set")
    return Path(value).expanduser()


def norm_tr(text: Any) -> str | None:
    """Turkish-aware key for matching place names across sources."""
    if not isinstance(text, str) or not text.strip():
        return None
    s = text.translate(_TR_UPPER).upper().strip()
    s = re.sub(r"\s+(MAHALLESİ|MAH\.?|MH\.?)$", "", s)
    return re.sub(r"[^0-9A-ZÇĞİÖŞÜ]", "", s) or None


def git_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT, capture_output=True, text=True, check=True,
        )
        return out.stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def make_meta(schema: str, source: str, assumptions: list[str]) -> dict:
    return {
        "schema": schema,
        "generated_at": datetime.now().replace(microsecond=0).isoformat(),
        "git_commit": git_commit(),
        "data_kind": "open_data",
        "source": source,
        "stage": None,
        "assumptions": assumptions,
    }


def clean(value: Any) -> Any:
    """Recursively turn NaN/inf/numpy scalars into JSON-safe values (NaN -> None)."""
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def write_json(payload: dict, name: str, out_dir: Path | None = None) -> Path:
    out = (out_dir or PROCESSED_DIR) / name
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(clean(payload), ensure_ascii=False, indent=2, allow_nan=False)
    out.write_text(text + "\n", encoding="utf-8")
    return out
