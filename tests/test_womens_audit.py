import pandas as pd

from scripts.womens_audit import audit_frame, repair_r_unicode, spanish_cycle


def test_audit_frame_counts_missing_invalid_and_duplicate_rows():
    frame = pd.DataFrame([
        {"source": "x", "competition": "A", "cycle": "2024", "date": "2024-01-01", "home_team": "A", "away_team": "B", "home_goals": 1, "away_goals": 0},
        {"source": "x", "competition": "A", "cycle": "2024", "date": "2024-01-01", "home_team": "A", "away_team": "B", "home_goals": 1, "away_goals": 0},
        {"source": "x", "competition": "A", "cycle": "2024", "date": "bad", "home_team": "", "away_team": "B", "home_goals": -1, "away_goals": None},
    ])
    result = audit_frame(frame).iloc[0]
    assert result.rows == 3
    assert result.valid_dates == 2
    assert result.missing_scores == 1
    assert result.invalid_goals == 1
    assert result.missing_teams == 1
    assert result.fixture_duplicate_excess == 1


def test_spanish_cycle_uses_autumn_start_year():
    assert spanish_cycle(pd.Timestamp("2023-09-15")) == "2023/24"
    assert spanish_cycle(pd.Timestamp("2024-05-18")) == "2023/24"


def test_r_unicode_markers_and_mojibake_are_repaired():
    assert repair_r_unicode("S<U+00E3>o Jos<U+00E9>") == "São José"
    assert repair_r_unicode("Brasileir<U+00C3><U+00A3>o") == "Brasileirão"
