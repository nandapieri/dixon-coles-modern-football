"""Synthetic boundary cases for diagnostic rules; no research modelling."""
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from dixon_coles_modern.audit import (
    audit_project, fixture_diagnostics, missing, naming_candidates,
    odds_kind, parse_date, valid_goals, validate_records,
)


def sample():
    return pd.DataFrame({'Div': ['E0'] * 3, 'Date': ['03/04/2024'] * 3,
        'HomeTeam': ['A'] * 3, 'AwayTeam': ['B'] * 3,
        'FTHG': [1, 1, 2], 'FTAG': [0, 0, 0], 'FTR': ['H'] * 3})


def test_goals_and_missing_are_separate():
    values = pd.Series([0, 2.0, '3', -1, 1.5, 'bad', float('inf'), True, '', None])
    assert valid_goals(values).tolist() == [True, True, True, False, False, False, False, False, False, False]
    assert missing(pd.Series(['NA', ' ', '', None, 0])).tolist() == [False, True, True, True, False]


@pytest.mark.parametrize('value, expected', [
    ('03/04/2024', '2024-04-03'), ('31/02/2024', None),
    ('2024-04-03', '2024-04-03'), ('03/04/24', '2024-04-03'),
    (datetime(2024, 4, 3, 12), '2024-04-03'), (45385, None),
    ('04-03-24', None), ('', None), (None, None), (pd.NaT, None),
])
def test_date_policy(value, expected):
    actual = parse_date(value)
    assert pd.isna(actual) if expected is None else actual == pd.Timestamp(expected)


def test_result_checks_and_input_immutability():
    frame = sample()
    frame.loc[0, 'FTR'] = 'A'
    frame.loc[1, 'FTR'] = 'X'
    frame.loc[2, 'FTHG'] = -1
    original = frame.copy(deep=True)
    v = validate_records(frame)
    assert v['inconsistent_result'].tolist() == [True, False, False]
    assert v['invalid_result'].tolist() == [False, True, False]
    assert v['invalid_goals'].tolist() == [False, False, True]
    assert not v['valid_completed'].any()
    assert_frame_equal(frame, original)


def test_absent_fields_remain_visible():
    frame = sample().drop(columns=['FTR', 'Date'])
    v = validate_records(frame)
    assert v['missing']['FTR'].sum() == 3
    assert v['dates'].isna().all()
    assert not v['valid_completed'].any()
    assert not v['invalid_result'].any()


def test_duplicates_conflicts_and_incomplete_keys():
    frame = pd.concat([sample(), sample().iloc[[0]]], ignore_index=True)
    frame.loc[3, 'Date'] = ''
    counts, examples = fixture_diagnostics(frame, validate_records(frame))
    assert counts['exact_duplicate_rows'] == 2
    assert counts['exact_duplicate_excess'] == 1
    assert counts['fixture_duplicate_groups'] == 1
    assert counts['fixture_duplicate_rows'] == 3
    assert counts['conflicting_fixture_groups'] == 1
    assert counts['incomplete_fixture_key_rows'] == 1
    assert examples[0]['excel_rows'] == [2, 3, 4]


def test_missing_scores_are_not_confirmed_conflicts():
    frame = sample().iloc[:2].copy()
    frame.loc[1, 'FTHG'] = None
    counts, _ = fixture_diagnostics(frame, validate_records(frame))
    assert counts['fixture_duplicate_groups'] == 1
    assert counts['conflicting_fixture_groups'] == 0


@pytest.mark.parametrize('column, expected', [
    ('B365H', ('pre_closing_snapshot', '1X2')),
    ('B365CH', ('closing', '1X2')),
    ('BFECAHH', ('closing', 'totals_or_handicap')),
    ('AHCh', ('closing', 'handicap_line')),
    ('HomeTeam', None), ('HC', None), ('FTHG', None),
])
def test_odds_schema(column, expected):
    assert odds_kind(column) == expected


def test_naming_flags_are_candidates_only():
    names = ['Paris SG', 'Paris-SG', 'Paris FC']
    result = naming_candidates(names)
    assert 'Paris-SG' in result['Paris SG']
    assert 'Paris FC' not in result['Paris SG']
    assert names == ['Paris SG', 'Paris-SG', 'Paris FC']


def test_small_workbook_pipeline_and_empty_sheet(tmp_path: Path):
    (tmp_path / 'data/raw').mkdir(parents=True)
    (tmp_path / 'data/processed').mkdir()
    (tmp_path / 'docs').mkdir()
    for year in range(2020, 2027):
        frame = sample()
        frame['Date'] = f'01/08/{year}'
        if year == 2021:
            frame['B365H'] = [2, '', 3]
        with pd.ExcelWriter(tmp_path / f'data/raw/all-euro-data-{year}-{year+1}.xlsx', engine='openpyxl') as writer:
            frame.to_excel(writer, sheet_name='E0', index=False)
            pd.DataFrame().to_excel(writer, sheet_name='empty', index=False)
    tables = audit_project(tmp_path)
    assert len(tables['data_inventory']) == 14
    assert tables['data_inventory'].empty_worksheet.sum() == 7
    assert tables['data_quality_summary'].valid_completed_matches.sum() == 21
    assert tables['data_inventory'].schema_changed.sum() == 2
    assert len(list((tmp_path / 'results/tables').glob('*.csv'))) == 5
    assert (tmp_path / 'docs/data_audit_report.md').is_file()
    assert tables['team_consistency_report'].matches_played.max() == 3


def test_missing_workbook_fails_loudly(tmp_path):
    with pytest.raises(FileNotFoundError):
        audit_project(tmp_path)
