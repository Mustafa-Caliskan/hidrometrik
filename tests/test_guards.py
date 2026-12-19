import pytest
from src.ml.guards import assert_allowed_path


def test_real_inp_always_blocked():
    for stage in ("train", "osp", "calibrate", "eval_2019"):
        with pytest.raises(PermissionError):
            assert_allowed_path("data/raw/L-TOWN_Real.inp", stage=stage)


def test_leakage_files_blocked_in_train_and_osp():
    for fname in ("2019_Leakages.csv", "2018_Leakages.csv", "dataset_configuration.yaml"):
        for stage in ("train", "osp", "calibrate"):
            with pytest.raises(PermissionError):
                assert_allowed_path(f"data/raw/{fname}", stage=stage)


def test_nominal_and_2018_report_allowed():
    assert assert_allowed_path("data/raw/L-TOWN.inp", stage="osp").name == "L-TOWN.inp"
    assert assert_allowed_path("data/raw/2018_Fixed_Leakages_Report.txt", stage="train").name == "2018_Fixed_Leakages_Report.txt"
    assert assert_allowed_path("data/raw/2019_Leakages.csv", stage="eval_2019").name == "2019_Leakages.csv"
