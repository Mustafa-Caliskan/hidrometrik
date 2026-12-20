import pytest
from src.ml.guards import assert_allowed_path

FORBIDDEN = ("L-TOWN_Real.inp", "2018_Leakages.csv", "2019_Leakages.csv", "dataset_configuration.yaml")


def test_real_inp_always_blocked():
    for stage in ("train", "osp", "calibrate", "eval_2019", "", "demo"):
        with pytest.raises(PermissionError):
            assert_allowed_path("data/raw/L-TOWN_Real.inp", stage=stage)


def test_leakage_files_blocked_in_train_and_osp():
    for fname in ("2019_Leakages.csv", "2018_Leakages.csv", "dataset_configuration.yaml"):
        for stage in ("train", "osp", "calibrate"):
            with pytest.raises(PermissionError):
                assert_allowed_path(f"data/raw/{fname}", stage=stage)


def test_default_deny_empty_and_unknown_stages():
    # audit #195: empty string / "demo" / unknown stages must behave like training (default deny)
    for fname in FORBIDDEN:
        for stage in ("", "demo", "eval", "EVAL_2019", " eval_2019", "test", "inference"):
            with pytest.raises(PermissionError):
                assert_allowed_path(f"data/raw/{fname}", stage=stage)


def test_eval_2019_allows_only_2019_leakages():
    assert assert_allowed_path("data/raw/2019_Leakages.csv", stage="eval_2019").name == "2019_Leakages.csv"
    for fname in ("2018_Leakages.csv", "dataset_configuration.yaml", "L-TOWN_Real.inp"):
        with pytest.raises(PermissionError):
            assert_allowed_path(f"data/raw/{fname}", stage="eval_2019")


def test_non_forbidden_files_allowed_in_any_stage():
    for stage in ("", "demo", "train", "osp", "calibrate", "eval_2019"):
        assert assert_allowed_path("data/raw/L-TOWN.inp", stage=stage).name == "L-TOWN.inp"
        assert assert_allowed_path("data/raw/2018_Fixed_Leakages_Report.txt", stage=stage).name == "2018_Fixed_Leakages_Report.txt"
        assert assert_allowed_path("data/raw/2018_SCADA_Pressures.csv", stage=stage).name == "2018_SCADA_Pressures.csv"


def test_nominal_and_2018_report_allowed():
    assert assert_allowed_path("data/raw/L-TOWN.inp", stage="osp").name == "L-TOWN.inp"
    assert assert_allowed_path("data/raw/2018_Fixed_Leakages_Report.txt", stage="train").name == "2018_Fixed_Leakages_Report.txt"
    assert assert_allowed_path("data/raw/2019_Leakages.csv", stage="eval_2019").name == "2019_Leakages.csv"
