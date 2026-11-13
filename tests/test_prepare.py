"""Synthetic preparation rules, partition integrity, and reproducible export tests."""
import json
from pathlib import Path

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from dixon_coles_modern.audit import sha256
from dixon_coles_modern.prepare import (
    COLUMNS, LEAGUES, PARTITIONS, SEASONS, chronological, partition_matches,
    prepare_project, prepare_sheet, validate_prepared,
)


def raw_match(league='E0', year=2020):
    return pd.DataFrame({'Div': [league], 'Date': [f'03/08/{year}'],
        'HomeTeam': ['  Original FC '], 'AwayTeam': ['NA'],
        'FTHG': ['2'], 'FTAG': [0.0], 'FTR': ['H'], 'B365H': [1.5]}, dtype=object)


def convert(raw=None, year=2020, league='E0'):
    return prepare_sheet(raw_match(league, year) if raw is None else raw,
        season=f'{year}/{str(year+1)[-2:]}', league=league,
        source_file=f'all-euro-data-{year}-{year+1}.xlsx', source_sha256='a' * 64)


def all_seasons():
    return chronological(pd.concat([convert(year=year, league=league)[0]
        for year in range(2020, 2027) for league in LEAGUES], ignore_index=True))


def test_schema_names_date_provenance_and_input_unchanged():
    raw = raw_match()
    before = raw.copy(deep=True)
    prepared, summary, rejected = convert(raw)
    assert_frame_equal(raw, before)
    assert tuple(prepared.columns) == COLUMNS
    assert prepared.home_team.iloc[0] == '  Original FC '
    assert prepared.away_team.iloc[0] == 'NA'
    assert prepared.date.iloc[0] == pd.Timestamp('2020-08-03')
    assert prepared.full_time_home_goals.dtype == 'int64'
    assert prepared.source_row.iloc[0] == 2
    assert summary['excluded_records'] == 0 and rejected == []
    assert 'B365H' not in prepared
    validate_prepared(prepared)


@pytest.mark.parametrize('column, value, reason', [
    ('FTHG', -1, 'invalid_goals'), ('FTAG', .5, 'invalid_goals'),
    ('FTHG', True, 'invalid_goals'), ('FTAG', float('inf'), 'invalid_goals'),
    ('FTHG', 'bad', 'invalid_goals'), ('FTHG', '', 'missing_required_fields'),
    ('HomeTeam', ' ', 'missing_required_fields'), ('AwayTeam', None, 'missing_required_fields'),
    ('Div', '', 'missing_required_fields'), ('Date', '', 'missing_required_fields'),
    ('Date', '31/02/2020', 'invalid_date'), ('FTR', 'X', 'invalid_result_code'),
    ('FTR', 'A', 'inconsistent_result'), ('FTR', '', 'missing_required_fields'),
])
def test_exclusions_are_explicit_and_traceable(column, value, reason):
    raw = raw_match()
    raw.loc[0, column] = value
    prepared, summary, rejected = convert(raw)
    assert prepared.empty
    assert summary['input_records'] == summary['excluded_records'] == 1
    assert rejected[0]['source_row'] == 2
    assert reason in rejected[0]['reasons']


@pytest.mark.parametrize('home, away, result', [(0, 0, 'D'), (0, 3, 'A'), (2, 1, 'H')])
def test_all_consistent_result_types(home, away, result):
    raw = raw_match()
    raw.loc[0, ['FTHG', 'FTAG', 'FTR']] = [home, away, result]
    assert len(convert(raw)[0]) == 1


def test_rejection_reasons_overlap_but_distinct_count_does_not():
    raw = raw_match()
    raw.loc[0, ['FTHG', 'FTR', 'Date']] = ['', 'X', 'invalid']
    _, summary, rejected = convert(raw)
    assert summary['excluded_records'] == 1
    assert len(rejected[0]['reasons']) == 3


def test_gaps_retain_excel_row_provenance_and_date_tie_order():
    raw = pd.concat([raw_match()] * 3, ignore_index=True)
    raw.loc[0, 'HomeTeam'] = 'Z'
    raw.loc[1, 'FTHG'] = ''
    raw.loc[2, 'HomeTeam'] = 'A'
    prepared, _, _ = convert(raw)
    assert prepared.source_row.tolist() == [4, 2]
    assert prepared.home_team.tolist() == ['A', 'Z']


def test_schema_and_division_errors_stop_instead_of_filtering():
    with pytest.raises(ValueError, match='missing columns'):
        convert(raw_match().drop(columns='FTR'))
    raw = raw_match()
    raw.loc[0, 'Div'] = 'D1'
    with pytest.raises(ValueError, match='division'):
        convert(raw)


def test_season_partitions_cover_and_separate_all_records():
    data = all_seasons()
    partitions = partition_matches(data)
    assert [len(partitions[name]) for name in PARTITIONS] == [30, 20, 5, 5, 5]
    assert '2026/27' not in set(partitions['matches_all'].season)
    for name, seasons in PARTITIONS.items():
        assert set(partitions[name].season) == set(seasons)
        assert set(partitions[name].league) == set(LEAGUES)
    assert_frame_equal(chronological(data.sample(frac=1, random_state=7)), data)


def test_temporal_overlap_is_rejected_even_with_disjoint_seasons():
    data = all_seasons()
    row = data.index[(data.season == '2024/25') & (data.league == 'E0')][0]
    data.loc[row, 'date'] = pd.Timestamp('2020-08-01')
    with pytest.raises(ValueError, match='Temporal overlap'):
        partition_matches(chronological(data))


def test_duplicate_fixtures_are_rejected_without_silent_removal():
    data = all_seasons()
    duplicate = data.iloc[[0]].copy()
    duplicate['source_row'] = 3
    with pytest.raises(ValueError, match='Duplicated fixtures'):
        partition_matches(chronological(pd.concat([data, duplicate], ignore_index=True)))


def test_missing_league_season_is_rejected():
    data = all_seasons()
    with pytest.raises(ValueError, match='coverage'):
        partition_matches(data.iloc[1:].reset_index(drop=True))


@pytest.mark.parametrize('column, value, message', [
    ('source_row', 1, 'provenance'), ('source_sha256', 'bad', 'provenance'),
    ('home_team', '', 'Missing'), ('full_time_home_goals', -1, 'Goals'),
    ('full_time_result', 'A', 'results'),
    ('source_file', 'wrong.xlsx', 'workbook'),
])
def test_output_integrity_guards(column, value, message):
    data = all_seasons()
    data.loc[0, column] = value
    with pytest.raises(ValueError, match=message):
        validate_prepared(data)


def write_inputs(root: Path, *, omit_league=False):
    (root / 'data/raw').mkdir(parents=True)
    for year in range(2020, 2027):
        path = root / f'data/raw/all-euro-data-{year}-{year+1}.xlsx'
        with pd.ExcelWriter(path, engine='openpyxl') as writer:
            for league in LEAGUES:
                if omit_league and league == 'F1':
                    continue
                raw = raw_match(league, year)
                if year == 2020 and league == 'E0':
                    invalid = raw.copy()
                    invalid.loc[0, 'FTHG'] = ''
                    raw = pd.concat([invalid, raw], ignore_index=True)
                raw.to_excel(writer, sheet_name=league, index=False)
            # Out-of-scope data is not subjected to preparation filters.
            pd.DataFrame({'unrelated': ['invalid']}).to_excel(writer, sheet_name='F2', index=False)


def test_pipeline_exports_reproducibly_without_changing_inputs(tmp_path):
    write_inputs(tmp_path)
    before = {p.name: sha256(p) for p in (tmp_path / 'data/raw').glob('*.xlsx')}
    datasets, summary = prepare_project(tmp_path)
    assert summary.input_records.sum() == 36
    assert summary.retained_records.sum() == 35
    assert summary.excluded_records.sum() == 1
    assert len(datasets['matches_all']) == 30
    destination = tmp_path / 'data/processed'
    files = sorted(destination.glob('*'))
    checksums = {p.name: sha256(p) for p in files}
    prepare_project(tmp_path)
    assert checksums == {p.name: sha256(p) for p in files}
    assert before == {p.name: sha256(p) for p in (tmp_path / 'data/raw').glob('*.xlsx')}
    manifest = json.loads((destination / 'preparation_manifest.json').read_text())
    assert manifest['excluded_source_records'][0]['source_row'] == 2
    assert manifest['source_sha256'] == before
    for name, expected in datasets.items():
        exported = pd.read_csv(destination / f'{name}.csv', parse_dates=['date'], keep_default_na=False)
        assert_frame_equal(exported, expected, check_dtype=False)
        for row in expected.itertuples():
            source = pd.read_excel(tmp_path / 'data/raw' / row.source_file,
                sheet_name=row.source_sheet, keep_default_na=False)
            assert source.iloc[row.source_row - 2].HomeTeam == row.home_team
            assert source.iloc[row.source_row - 2].AwayTeam == row.away_team


def test_missing_source_stops_before_export(tmp_path):
    with pytest.raises(FileNotFoundError):
        prepare_project(tmp_path)
    write_inputs(tmp_path, omit_league=True)
    with pytest.raises(ValueError, match='missing worksheets'):
        prepare_project(tmp_path)
    assert not (tmp_path / 'data/processed/matches_all.csv').exists()
