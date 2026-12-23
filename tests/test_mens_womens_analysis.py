import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import mens_womens_analysis as analysis


def test_archived_cohort_has_30_unique_men_and_eight_women():
    result = analysis.build()
    models = result["models"]
    men = models[models.gender.eq("Men")]
    women = models[models.gender.eq("Women")]
    assert len(men) == men.league.nunique() == 30
    assert len(women) == women.league.nunique() == 8
    assert set(result["profiles"].gender) == {"Men", "Women"}


def test_pooled_gain_calculation_and_pair_counts():
    pooled = analysis.build()["pooled"].set_index(["gender", "comparison", "metric"])
    assert pooled.loc[("Women", "A", "log_loss"), "paired_matches"] == 988
    assert pooled.loc[("Women", "B", "log_loss"), "paired_matches"] == 974
    assert abs(pooled.loc[("Women", "A", "log_loss"), "match_weighted_gain"] - 0.0136444551) < 1e-9
    assert abs(pooled.loc[("Men", "B", "rps"), "match_weighted_gain"] - 0.0021781597) < 1e-9


def test_matched_results_are_not_claimed_and_fixture_differences_are_paired():
    result = analysis.build()
    assert not result["matched"].matched_evaluation_executed.any()
    assert result["dist"].groupby("comparison").size().to_dict() == {"A": 8, "B": 8}
    assert set(result["dist"].comparison) == {"A", "B"}


def test_notebook_is_valid_json():
    import json
    json.loads((ROOT / "notebooks/20_mens_womens_comparative_analysis.ipynb").read_text())
