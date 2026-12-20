"""İSKİ water faults per 1000 buildings, Ridge vs naive → turkey_iski.json (CONTRACTS.md §3.7).

Sources (İBB Açık Veri):
- "İSKİ İlçe ve Mahalle Bazlı Gelen ve Cevaplanan Su Arıza Sayısı", 2020-2023 (one xlsx per year).
- "Mahalle Bazlı Bina Sayıları" 2017 (building counts by age band and floors).

Task: predict each mahalle's 2023 fault density from 2020-2022 data.
- naive: 2023 density = 2022 density.
- ridge: RidgeCV on 2020-2022 densities + building age/height shares + log(buildings).
Both are scored out-of-fold (5-fold, shuffled, seed 42) on the same mahalle set.

Data rules: a mahalle missing in any year is dropped, never filled with 0.
"Standart dışı adres" rows and rows without a mahalle are excluded.
"""
from __future__ import annotations

import difflib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .common import make_meta, norm_tr, raw_dir

TRAIN_YEARS = (2020, 2021, 2022)
TARGET_YEAR = 2023
YEARS = (*TRAIN_YEARS, TARGET_YEAR)
SEED = 42
N_FOLDS = 5
ALPHAS = np.logspace(-3, 3, 25)
FUZZY_CUTOFF = 0.85

# İSKİ abbreviations → names used in the building file (after norm_tr)
DISTRICT_ALIASES = {
    "BÇEKMECE": "BÜYÜKÇEKMECE",
    "KÇEKMECE": "KÜÇÜKÇEKMECE",
    "GOPAŞA": "GAZİOSMANPAŞA",
    "EYÜPSULTAN": "EYÜP",
}

AGE_COLS = ["1980_oncesi", "1980-2000_arasi", "2000_sonrasi"]
FLOOR_COLS = ["1-4 kat_arasi", "5-9 kat_arasi", "9-19 kat_arasi"]
FEATURES = [*(f"density_{y}" for y in TRAIN_YEARS),
            "pre1980_share", "y1980_2000_share", "floors_5_9_share",
            "floors_9_19_share", "log_buildings"]


def district_key(name) -> str | None:
    key = norm_tr(name)
    return DISTRICT_ALIASES.get(key, key)


def load_faults(year: int, path: Path | None = None) -> pd.DataFrame:
    path = path or raw_dir() / "iski_su_ariza" / f"{year}.xlsx"
    raw = pd.read_excel(path, sheet_name=-1)
    raw = raw[raw["Mahalle"].notna()]
    raw = raw[~raw["Mahalle"].astype(str).str.upper().str.contains("STANDART")]
    df = pd.DataFrame({
        "district": raw["İlçe"].astype(str).str.strip(),
        "mahalle": raw["Mahalle"].astype(str).str.strip(),
        "faults": pd.to_numeric(raw["Gelen Arıza"], errors="coerce"),
    })
    df["dkey"] = df.district.map(district_key)
    df["mkey"] = df.mahalle.map(norm_tr)
    return df.groupby(["dkey", "mkey"], as_index=False).agg(
        district=("district", "first"), mahalle=("mahalle", "first"),
        faults=("faults", lambda s: s.sum(min_count=1)))


def load_buildings(path: Path | None = None) -> pd.DataFrame:
    path = path or raw_dir() / "ibb_bina" / "2017_mahalle_bina.csv"
    df = pd.read_csv(path, sep=";", encoding="cp1254")
    df["dkey"] = df["ilce_adi"].map(district_key)
    df["mkey"] = df["mahalle_adi"].map(norm_tr)
    df["buildings"] = df[AGE_COLS].sum(axis=1, min_count=len(AGE_COLS))
    return df


_FOLD = str.maketrans("ÇĞİÖŞÜ", "CGIOSU")


def match_keys(fault_keys: pd.DataFrame, buildings: pd.DataFrame) -> dict:
    """Map (dkey, mkey) of the fault file to the building file.

    Order: exact key, then same key without Turkish diacritics (unique only),
    then difflib within the same district.
    """
    known = set(zip(buildings.dkey, buildings.mkey))
    by_district: dict[str, list[str]] = {}
    for d, m in known:
        by_district.setdefault(d, []).append(m)
    mapping = {}
    for d, m in fault_keys[["dkey", "mkey"]].drop_duplicates().itertuples(index=False):
        if (d, m) in known:
            mapping[(d, m)] = ((d, m), "exact")
            continue
        folded = [c for c in by_district.get(d, []) if c.translate(_FOLD) == m.translate(_FOLD)]
        if len(folded) == 1:
            mapping[(d, m)] = ((d, folded[0]), "fuzzy")
            continue
        close = difflib.get_close_matches(m, by_district.get(d, []), n=1, cutoff=FUZZY_CUTOFF)
        if close:
            mapping[(d, m)] = ((d, close[0]), "fuzzy")
    return mapping


def build_table(faults: dict[int, pd.DataFrame], buildings: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    all_keys = pd.concat([f[["dkey", "mkey"]] for f in faults.values()])
    mapping = match_keys(all_keys, buildings)
    b = buildings.set_index(["dkey", "mkey"])

    table = None
    for year, f in faults.items():
        f = f.copy()
        f["bkey"] = [mapping.get((d, m), (None, None))[0] for d, m in zip(f.dkey, f.mkey)]
        f = f[f.bkey.notna()]
        # several fault rows may land on one building mahalle (renames): sum, keep NaN if all NaN
        f = f.groupby("bkey").agg(district=("district", "first"), mahalle=("mahalle", "first"),
                                  faults=("faults", lambda s: s.sum(min_count=1)))
        f = f.rename(columns={"faults": f"faults_{year}"})
        table = f if table is None else table.join(f[[f"faults_{year}"]], how="outer")
    table = table.dropna(subset=[f"faults_{y}" for y in faults])  # 0 ≠ NaN: drop, never fill

    bt = b.loc[list(table.index)]
    table["buildings"] = bt["buildings"].to_numpy()
    for y in faults:
        table[f"density_{y}"] = 1000.0 * table[f"faults_{y}"] / table["buildings"]
    table["pre1980_share"] = (bt["1980_oncesi"] / bt["buildings"]).to_numpy()
    table["y1980_2000_share"] = (bt["1980-2000_arasi"] / bt["buildings"]).to_numpy()
    table["floors_5_9_share"] = (bt["5-9 kat_arasi"] / bt["buildings"]).to_numpy()
    table["floors_9_19_share"] = (bt["9-19 kat_arasi"] / bt["buildings"]).to_numpy()
    table["log_buildings"] = np.log(table["buildings"])
    table = table[table.buildings > 0]

    stats = {
        "fault_keys": len(set(zip(all_keys.dkey, all_keys.mkey))),
        "unmatched": len(set(zip(all_keys.dkey, all_keys.mkey)) - set(mapping)),
        "matched_exact": sum(1 for _, how in mapping.values() if how == "exact"),
        "matched_fuzzy": sum(1 for _, how in mapping.values() if how == "fuzzy"),
        "rows_all_years": int(len(table)),
    }
    return table.reset_index(drop=True), stats


def evaluate(table: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    y = table[f"density_{TARGET_YEAR}"].to_numpy()
    X = table[FEATURES].to_numpy()
    naive = table[f"density_{TRAIN_YEARS[-1]}"].to_numpy()
    oof = np.full(len(y), np.nan)
    alphas = []
    for tr, te in KFold(N_FOLDS, shuffle=True, random_state=SEED).split(X):
        model = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS))
        model.fit(X[tr], y[tr])
        oof[te] = model.predict(X[te])
        alphas.append(float(model[-1].alpha_))
    out = table.copy()
    out["pred_ridge"] = oof
    out["pred_naive"] = naive
    metrics = {
        "r2_naive": round(float(r2_score(y, naive)), 4),
        "r2_ridge": round(float(r2_score(y, oof)), 4),
        "mae_naive": round(float(mean_absolute_error(y, naive)), 2),
        "mae_ridge": round(float(mean_absolute_error(y, oof)), 2),
        "n": int(len(y)),
        "cv": f"{N_FOLDS}-fold KFold(shuffle, seed={SEED}), out-of-fold",
        "ridge_alphas": alphas,
        "target": f"faults_per_1000_buildings_{TARGET_YEAR}",
        "features": FEATURES,
    }
    return out, metrics


def build(faults: dict[int, pd.DataFrame], buildings: pd.DataFrame) -> dict:
    table, match_stats = build_table(faults, buildings)
    out, metrics = evaluate(table)
    rows = [{
        "district": r.district,
        "mahalle": r.mahalle,
        "year": TARGET_YEAR,
        "buildings": int(r.buildings),
        "faults": getattr(r, f"faults_{TARGET_YEAR}"),
        "faults_per_1000_buildings": round(getattr(r, f"density_{TARGET_YEAR}"), 2),
        "pred_ridge": round(r.pred_ridge, 2),
        "pred_naive": round(r.pred_naive, 2),
        "pre1980_share": round(r.pre1980_share, 4),
    } for r in out.sort_values(["district", "mahalle"]).itertuples(index=False)]
    return {
        "meta": make_meta(
            schema="turkey_iski/v1",
            source="İBB Açık Veri — İSKİ ilçe ve mahalle bazlı su arıza sayısı 2020-2023; "
                   "Mahalle bazlı bina sayıları 2017",
            assumptions=[
                "Bina sayıları 2017 yılına ait; 2020-2023 arası değişmediği varsayıldı",
                "Arıza = 'Gelen Arıza' (çağrı merkezine gelen), giderilen değil",
                "Bir yılda eksik olan mahalle atıldı; 0 ile doldurulmadı",
                "Standart dışı adres ve mahallesi boş satırlar atıldı",
                f"Ad eşleştirme: birebir, olmazsa aynı ilçede difflib ≥ {FUZZY_CUTOFF}",
            ],
        ),
        "metrics": metrics,
        "matching": match_stats,
        "mahalleler": rows,
    }


def load_all() -> tuple[dict[int, pd.DataFrame], pd.DataFrame]:
    return {y: load_faults(y) for y in YEARS}, load_buildings()
