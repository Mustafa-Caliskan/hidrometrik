"""Data-leakage & forbidden-file guards for HidroMetrik ML/OSP pipelines.

Rule (#34, #76, #99):
- `L-TOWN_Real.inp` is NEVER allowed in any stage.
- `2019_Leakages.csv`, `2018_Leakages.csv`, and `dataset_configuration.yaml`
  are strictly forbidden during training, baseline calibration, threshold
  selection, and optimal sensor placement (`stage in {"train", "osp"}`).
- `2019_Leakages.csv` may ONLY be loaded inside `stage == "eval_2019"`
  after thresholds have been frozen and committed to git.
"""
from __future__ import annotations

from pathlib import Path

ALWAYS_FORBIDDEN = {
    "l-town_real.inp",
}

TRAIN_AND_OSP_FORBIDDEN = {
    "l-town_real.inp",
    "2019_leakages.csv",
    "2018_leakages.csv",
    "dataset_configuration.yaml",
}


def assert_allowed_path(path: str | Path, stage: str = "train") -> Path:
    """Validate that `path` does not violate BattLeDIM zero-leakage rules."""
    resolved = Path(path)
    name = resolved.name.lower()

    if name in ALWAYS_FORBIDDEN:
        raise PermissionError(
            f"FORBIDDEN FILE: '{resolved.name}' must NEVER be read in any stage."
        )

    if stage in {"train", "osp", "calibrate"} and name in TRAIN_AND_OSP_FORBIDDEN:
        raise PermissionError(
            f"DATA LEAKAGE GUARD: '{resolved.name}' is forbidden in stage='{stage}'."
        )

    if stage == "eval_2019" and name in ALWAYS_FORBIDDEN:
        raise PermissionError(
            f"FORBIDDEN FILE: '{resolved.name}' is forbidden even in evaluation."
        )

    return resolved
