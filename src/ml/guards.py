"""Data-leakage & forbidden-file guards for HydraMetric ML/OSP pipelines.

Rule (#34, #76, #99, audit #195) — DEFAULT DENY:
- ``L-TOWN_Real.inp``, ``2018_Leakages.csv``, ``2019_Leakages.csv`` and
  ``dataset_configuration.yaml`` are forbidden in EVERY stage (empty string,
  ``"demo"``, ``"train"``, ``"osp"``, ``"calibrate"``, unknown, ...).
- The ONLY exception: in ``stage == "eval_2019"``, ONLY ``2019_Leakages.csv``
  is allowed (after thresholds have been frozen and committed to git).
  ``2018_Leakages.csv`` and ``dataset_configuration.yaml`` stay forbidden even
  in evaluation.
"""
from __future__ import annotations

from pathlib import Path

ALWAYS_FORBIDDEN = {
    "l-town_real.inp",
    "2018_leakages.csv",
    "2019_leakages.csv",
    "dataset_configuration.yaml",
}

#: The single stage that may read ground-truth leaks, and the single file it may read.
EVAL_2019_STAGE = "eval_2019"
EVAL_2019_ALLOWED = {"2019_leakages.csv"}

# Backwards-compatible alias: every forbidden file is also off-limits in training/OSP/calibration.
TRAIN_AND_OSP_FORBIDDEN = set(ALWAYS_FORBIDDEN)


def assert_allowed_path(path: str | Path, stage: str = "train") -> Path:
    """Validate that `path` does not violate BattLeDIM zero-leakage rules (default-deny)."""
    resolved = Path(path)
    name = resolved.name.lower()
    if name in ALWAYS_FORBIDDEN:
        if stage == EVAL_2019_STAGE and name in EVAL_2019_ALLOWED:
            return resolved
        raise PermissionError(
            f"DATA LEAKAGE GUARD: '{resolved.name}' is forbidden in stage={stage!r}."
        )
    return resolved
