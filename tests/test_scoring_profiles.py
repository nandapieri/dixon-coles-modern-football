import pandas as pd
import pytest

from dixon_coles_modern.scoring_profiles import (
    GOALS, PRETEST, candidate_leagues, read_argentina, scoring_profiles,
)


def test_scoring_profiles_count_four_scorelines_and_use_match_denominators():
    scores = [(0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (0, 2), (2, 2)]
    matches = pd.DataFrame(scores, columns=list(GOALS)).assign(
        date=pd.date_range('2024-01-01', periods=len(scores)), league='ARG',
        country='Argentina', competition='Primera División',
        season=['2024 Cup'] * 4 + ['2024 League'] * 3, source_season='2024',
    )
    row = scoring_profiles(matches).iloc[0]
    assert row.dc_low_score_count == 4
    assert row.dc_low_score_pct == pytest.approx(400 / 7)
    assert row.under_2_5_count == 6
    assert row.draw_count == 3
    assert row.goalless_count == 1
    assert row.avg_total_goals == pytest.approx(12 / 7)
    assert row.sd_total_goals == pytest.approx(pd.Series([sum(s) for s in scores]).std())
    per_tournament = scoring_profiles(matches, by_season=True).set_index('season')
    assert per_tournament.loc['2024 Cup', 'dc_low_score_pct'] == 100
    assert per_tournament.loc['2024 League', 'dc_low_score_pct'] == 0


def test_candidate_selection_rejects_cutoff_date():
    with pytest.raises(ValueError, match='pre-test dates'):
        candidate_leagues(pd.DataFrame({'last_date': [PRETEST]}))


def test_argentina_split_preserves_source_season_and_rejects_duplicates(tmp_path, monkeypatch):
    from dixon_coles_modern import scoring_profiles as module

    monkeypatch.setattr(module, 'ARG_TOURNAMENTS', {'2025': module.ARG_TOURNAMENTS['2025']})
    path = tmp_path / 'ARG.csv'
    raw = pd.DataFrame([
        ('Argentina', 'Liga Profesional', '2025', '01/06/2025', 'A', 'B', 0, 1, 'A'),
        ('Argentina', 'Liga Profesional', '2025', '11/07/2025', 'A', 'B', 1, 1, 'D'),
    ], columns=['Country', 'League', 'Season', 'Date', 'Home', 'Away', 'HG', 'AG', 'Res'])
    raw.to_csv(path, index=False)
    matches, summary = read_argentina(path)
    assert matches.season.tolist() == ['2025 Apertura', '2025 Clausura']
    assert matches.source_season.tolist() == ['2025', '2025']
    assert matches.loc[matches.date.lt(PRETEST), 'season'].tolist() == ['2025 Apertura']
    assert summary['rows'] == 2
    pd.concat([raw, raw.iloc[:1]]).to_csv(path, index=False)
    with pytest.raises(ValueError, match='require review'):
        read_argentina(path)
