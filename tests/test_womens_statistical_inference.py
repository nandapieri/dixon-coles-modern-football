import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import womens_statistical_inference as inference


def test_frozen_manifests_and_task24_predictions_reconcile():
    validation = inference.validate_inputs()
    assert validation["study4_validation"]["fixtures"] == 5893
    assert validation["task24_verified_files"] == 25
    candidate, models, wide = inference.make_panel()
    assert len(candidate) == 1148
    assert len(models) == 3444
    assert int(wide.pair_A.sum()) == 988
    assert int(wide.pair_B.sum()) == 974
    assert int(wide.common_three.sum()) == 974


def test_posthoc_rosengard_scope_uses_canonical_id_and_pair_intersection():
    _, _, wide = inference.make_panel()
    full = inference.frame_for(wide, "B")
    reduced = inference.frame_for(wide, "B", rosengard=True)
    assert len(wide[(wide.league == "Sweden — Damallsvenskan") &
                    (wide.home_team_canonical_id.eq("SWE:provider:100011075") |
                     wide.away_team_canonical_id.eq("SWE:provider:100011075"))]) == 26
    assert len(full) - len(reduced) == 22
    assert reduced.match_id.is_unique


def test_study4_seed_namespace_is_registered_before_inference():
    seeds = inference.seed_registry()
    assert seeds["weekly_block_bootstrap"] == 20261222
    assert seeds["permutation"] == 20261223


def test_primary_p_holm_families_have_two_members():
    import pandas as pd
    p = pd.read_csv(inference.TABLES / "pooled_primary_inference.csv")
    assert len(p) == 8
    assert p.groupby("family").size().eq(2).all()
    assert p.adjusted_p.between(0, 1).all()
    assert p.loc[p.metric.eq("log_loss"), "sample"].eq("pairwise").all()
    assert p.loc[p.metric.eq("rps"), "sample"].eq("common_three").all()
    assert p.loc[p.metric.eq("rps"), "paired_matches"].eq(974).all()


def test_notebook_json_is_valid():
    import json
    json.loads((ROOT / "notebooks/21_womens_football_statistical_inference.ipynb").read_text())
