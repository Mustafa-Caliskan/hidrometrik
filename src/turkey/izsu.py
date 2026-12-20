"""İZSU district water balance (IWA) → turkey_izsu.json (CONTRACTS.md §3.7).

Source: İzmir Açık Veri, "Su Kayıpları Yıllık Raporları" (su-kayiplari.xlsx),
21 district rows per year, 2019-2023.

Data-quality rules:
- 0 is a value, a missing cell is null; no fillna(0).
- 2019 and 2020 rows that are identical in every numeric column are flagged
  "duplicate_row_2019_2020" (both years). They are kept, not dropped.
- IWA identities are checked per row; failures go to `balance_issues`.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .common import make_meta, raw_dir

TARGET_LOSS_PCT = 25.0
DUPLICATE_FLAG = "duplicate_row_2019_2020"

COLS = {
    "system_input_m3": "SISTEME_GIREN_SU_MIKTARI",
    "authorized_m3": "IZINLI_TUKETIM",
    "billed_authorized_m3": "FATURALANAN_IZINLI_SU_TUKETIMI",
    "unbilled_authorized_m3": "FATURALANMAYAN_IZINLI_TUKETIM",
    "revenue_m3": "GELIR_GETIREN_SU_MIKTARI",
    "non_revenue_m3": "GELIR_GETIRMEYEN_SU_MIKTARI",
    "loss_m3": "SU_KAYIPLARI",
    "physical_m3": "FIZIKI_KAYIPLAR",
    "apparent_m3": "IDARI_KAYIPLAR",
}

# (name, left column, right columns): left == sum(right)
IDENTITIES = [
    ("input=authorized+loss", "system_input_m3", ["authorized_m3", "loss_m3"]),
    ("loss=physical+apparent", "loss_m3", ["physical_m3", "apparent_m3"]),
    ("authorized=billed+unbilled", "authorized_m3",
     ["billed_authorized_m3", "unbilled_authorized_m3"]),
    ("input=revenue+non_revenue", "system_input_m3", ["revenue_m3", "non_revenue_m3"]),
]
TOLERANCE_M3 = 1.0


def default_path() -> Path:
    return raw_dir() / "izsu" / "su-kayiplari.xlsx"


def load(path: Path | None = None) -> pd.DataFrame:
    raw = pd.read_excel(path or default_path())
    missing = [c for c in ["YIL", "ILCE", *COLS.values()] if c not in raw.columns]
    if missing:
        raise ValueError(f"İZSU file is missing columns: {missing}")
    df = pd.DataFrame({"district": raw["ILCE"].astype(str).str.strip(),
                       "year": raw["YIL"].astype(int)})
    for key, col in COLS.items():
        df[key] = pd.to_numeric(raw[col], errors="coerce")
    df["_raw_numeric"] = raw.drop(columns=["YIL", "ILCE"]).apply(
        lambda r: tuple(r.tolist()), axis=1)
    return df


def flag_duplicates(df: pd.DataFrame) -> pd.Series:
    """True where a district's 2019 and 2020 rows are identical in all raw columns."""
    flags = pd.Series(False, index=df.index)
    y19 = df[df.year == 2019].set_index("district")["_raw_numeric"]
    y20 = df[df.year == 2020].set_index("district")["_raw_numeric"]
    dup = {d for d in y19.index.intersection(y20.index) if y19[d] == y20[d]}
    flags[df.year.isin([2019, 2020]) & df.district.isin(dup)] = True
    return flags


def balance_issues(row: pd.Series) -> list[dict]:
    issues = []
    for name, left, rights in IDENTITIES:
        values = [row[left], *(row[r] for r in rights)]
        if any(pd.isna(v) for v in values):
            continue
        gap = row[left] - sum(row[r] for r in rights)
        if abs(gap) > TOLERANCE_M3:
            issues.append({"identity": name, "gap_m3": float(gap)})
    return issues


def loss_pct(loss_m3: float, system_input_m3: float) -> float | None:
    if pd.isna(loss_m3) or pd.isna(system_input_m3) or system_input_m3 <= 0:
        return None
    return round(100.0 * loss_m3 / system_input_m3, 2)


def build(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["dup"] = flag_duplicates(df)
    rows = []
    for _, r in df.sort_values(["year", "district"]).iterrows():
        pct = loss_pct(r.loss_m3, r.system_input_m3)
        rows.append({
            "district": r.district,
            "year": int(r.year),
            "system_input_m3": r.system_input_m3,
            "revenue_m3": r.revenue_m3,
            "unbilled_authorized_m3": r.unbilled_authorized_m3,
            "loss_m3": r.loss_m3,
            "loss_pct": pct,
            "physical_m3": r.physical_m3,
            "apparent_m3": r.apparent_m3,
            "gap_to_25pct": None if pct is None else round(pct - TARGET_LOSS_PCT, 2),
            "quality_flag": DUPLICATE_FLAG if r.dup else None,
            "balance_issues": balance_issues(r),
        })

    totals = []
    for year, g in df.groupby("year"):
        clean_g = g[~g.dup]
        totals.append({
            "year": int(year),
            "system_input_m3": float(g.system_input_m3.sum()),
            "loss_m3": float(g.loss_m3.sum()),
            "loss_pct": loss_pct(g.loss_m3.sum(), g.system_input_m3.sum()),
            "districts": int(len(g)),
            "duplicate_rows": int(g.dup.sum()),
            "loss_pct_without_duplicates": loss_pct(
                clean_g.loss_m3.sum(), clean_g.system_input_m3.sum()),
        })

    latest = int(df.year.max())
    above = sorted(
        (r for r in rows if r["year"] == latest and (r["gap_to_25pct"] or 0) > 0),
        key=lambda r: -r["gap_to_25pct"])
    return {
        "meta": make_meta(
            schema="turkey_izsu/v1",
            source="İzmir Açık Veri — İZSU Su Kayıpları Yıllık Raporları "
                   "(su-kayiplari.xlsx, 2019-2023)",
            assumptions=[
                "loss_pct = SU_KAYIPLARI / SISTEME_GIREN_SU_MIKTARI × 100",
                "gap_to_25pct = loss_pct − 25 (pozitif: hedefin üstünde)",
                "2019-2020 birebir aynı satırlar silinmedi, bayraklandı",
                "SEFERİHİSAR-MENDERES 2022'den itibaren ayrı satır; kaynaktaki gibi bırakıldı",
            ],
        ),
        "target_loss_pct": TARGET_LOSS_PCT,
        "districts": rows,
        "totals": totals,
        "summary": {
            "latest_year": latest,
            "districts_above_target": [r["district"] for r in above],
            "duplicate_districts": sorted(
                df[df.dup & (df.year == 2019)].district.tolist()),
            "rows_with_balance_issues": sum(1 for r in rows if r["balance_issues"]),
        },
    }
