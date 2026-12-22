import pandas as pd

from scripts.womens_profiles import connected_components, period_map, profile_development


def test_period_maps_reserve_validation_and_test_cycles():
    assert period_map(6) == ['development'] * 4 + ['validation', 'test']
    assert period_map(5) == ['development'] * 3 + ['validation', 'test']
    assert period_map(4) == ['development'] * 2 + ['validation', 'test']


def test_connectivity_counts_disconnected_schedule_graphs():
    connected = pd.DataFrame({'home_team': ['A', 'B', 'C'], 'away_team': ['B', 'C', 'A']})
    disconnected = pd.DataFrame({'home_team': ['A', 'C'], 'away_team': ['B', 'D']})
    assert connected_components(connected) == 1
    assert connected_components(disconnected) == 2


def test_development_profile_excludes_validation_and_test_scores():
    frame = pd.DataFrame([
        {'candidate_competition': 'Spain — Liga F', 'candidate_cycle': '2021/22', 'candidate_period': 'development',
         'country': 'Spain', 'date': '2021-08-01', 'home_goals': 2, 'away_goals': 0},
        {'candidate_competition': 'Spain — Liga F', 'candidate_cycle': '2022/23', 'candidate_period': 'test',
         'country': 'Spain', 'date': '2022-08-01', 'home_goals': 0, 'away_goals': 8},
    ])
    profile, _, _ = profile_development(frame)
    assert profile.iloc[0].n_matches == 1
    assert profile.iloc[0].avg_total_goals == 2


def test_task22b_keeps_complete_format_changed_and_unbalanced_blocks():
    from scripts.womens_profiles import ROOT, audit_candidates, selected_rows

    staging = pd.read_csv(ROOT / 'data/processed/womens_matches_staging.csv', keep_default_na=False)
    candidates = selected_rows(staging)
    audit = audit_candidates(candidates)
    aus = audit[audit.competition.eq('Australia — A-League Women')].sort_values('cycle')
    assert aus.retained_matches.tolist() == [54, 54, 54, 70]
    assert aus.appearances_min.tolist() == [12, 12, 12, 14]
    assert aus.appearances_max.tolist() == [12, 12, 12, 14]
    assert aus.connected_components.eq(1).all()
    spain = audit[audit.competition.eq('Spain — Liga F')]
    assert len(spain) == 6
    assert spain.retained_matches.tolist() == [306, 240, 240, 240, 240, 240]
    germany = audit[audit.competition.eq('Germany — Frauen-Bundesliga')]
    norway = audit[audit.competition.eq('Norway — Toppserien')]
    assert len(germany) == len(norway) == 6
    assert germany.retained_matches.eq(132).all()
    assert norway.retained_matches.tolist() == [132, 132, 132, 90, 90, 90]
