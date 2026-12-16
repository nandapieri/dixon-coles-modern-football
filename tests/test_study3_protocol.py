"""Protocol invariants with no predictive execution."""
import json

import pytest

from scripts import validate_study3_protocol as v


@pytest.fixture
def config():
    return json.loads((v.ROOT / v.CONFIG).read_text())


def test_membership_and_periods(config):
    expected = {}
    for group, start, cross in [
        ("BRA CHN ARG", 2021, False), ("BRB CHL ECU JPN J2 USA K1 K2", 2020, False),
        ("MEX SAU THA ALG QAT UAE IND AUS", 2020, True), ("MAR", 2019, True)
    ]:
        for code in group.split():
            expected[code] = [f"{i}/{(i+1)%100:02d}" if cross else str(i) for i in range(start, start+6)]
    assert set(config["primary"]) == set(expected) - {"ARG"}
    assert config["supplementary"] == ["ARG"]
    assert len(config["held"]) == 10 and not set(expected).intersection(config["held"])
    for row in config["sample"]:
        assert row["development"].split() + [row["validation"], row["test"]] == expected[row["code"]]
        assert (row["research_status"] == "previously_examined") == (row["code"] == "ARG")
    assert len(config["european_reference"]) == 11


def test_chronology_and_decay(config):
    assert config["training"] == dict(window="expanding", partition="code",
        condition="match_date < prediction_date", update="after whole date", use_kickoff=False)
    data = [dict(match_date=d, home_team="A", away_team="B") for d in ["2", "1", "1"]]
    assert v.unseen_by_day(data) == {"1": 2, "2": 0}
    assert config["decay_grid"] == [0, .0009, .0018, .0036, .005, .007]
    assert config["selection"]["order"] == ["log_loss", "decay_xi"]
    assert config["selection"]["common_configurations"] == 8
    assert config["selection"]["period"] == "validation"


def test_registry(config):
    assert config["version"] == "1.0.0" and config["created"] == "2026-12-16"
    h = config["hypotheses"]
    assert [r["feature"] for r in h] == ["dc_low_score_pct", "validation_dc_rho_median",
        "validation_dc_rho_median_abs", "validation_poisson_abs_contrast", "avg_total_goals", "dc_low_score_pct"]
    assert [r["outcome"][0] for r in h] == list("AAAABB")
    assert [r["europe_pearson"] for r in h] == [-.184, -.744, .677, .515, -.769, .793]
    families = config["families"]
    assert len(families) == 9
    assert [r["tests"] for r in families if r["correction"] != "Holm"] == ["H1"]
    assert sum(r["tests"] == "H2 H3 H4 H5 H6" for r in families) == 1
    assert all(r["sides"] == 2 and r["alpha"] == .05 for r in families)
    variants = {x["id"]: x["mode"] for x in config["sensitivities"]}
    assert len(variants) == 29 and variants["calendar"] == "infeasible"
    assert variants["sangmu"] == "refit" and variants["groups_test"] == "evaluation"


def test_manifest_and_tampering(tmp_path):
    v.verify(v.ROOT / v.MANIFEST, v.PIN)
    for row in v.rows(v.ROOT / v.MANIFEST):
        path = v.ROOT / row["path"]
        if path != v.ROOT / v.DATA:
            v.verify(path, row["sha256"])
    changed = tmp_path / "study3_protocol.json"
    changed.write_bytes((v.ROOT / v.CONFIG).read_bytes() + b" ")
    digest = next(r["sha256"] for r in v.rows(v.ROOT / v.MANIFEST) if r["path"] == str(v.CONFIG))
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        v.verify(changed, digest)
    with pytest.raises(ValueError, match="Missing"):
        v.check_inputs(tmp_path)


@pytest.mark.skipif(not (v.ROOT / v.DATA).exists(), reason="Local Task 15 snapshot required")
def test_snapshot(config):
    result = v.validate()
    assert [result[k] for k in ("development", "validation", "test", "primary_total", "supplementary_ARG",
                                "unseen_validation", "unseen_test")] == [20153, 5165, 5215, 30533, 3176, 19, 26]
    assert {r["check"]: r["value"] for r in v.rows(v.ROOT / v.OUT / "protocol_validation_results.csv")} == {
        k: str(val) for k, val in result.items()}
    for key, value in [("primary", config["primary"] + ["ARG"]), ("totals", {})]:
        with pytest.raises(ValueError):
            v.audit({**config, key: value}, v.rows(v.ROOT / v.DATA))
    config["sample"][0]["test_n"] += 1
    with pytest.raises(ValueError, match="Period count"):
        v.audit(config, v.rows(v.ROOT / v.DATA))
