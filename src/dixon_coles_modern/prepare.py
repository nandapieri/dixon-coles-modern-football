"""Deterministic preparation of completed matches for five European leagues."""
from __future__ import annotations

from itertools import combinations
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .audit import REQUIRED, markdown_table, missing, sha256, valid_goals, validate_records

LEAGUES = ('E0', 'SP1', 'D1', 'I1', 'F1')
FIELD_NAMES = dict(zip(REQUIRED, (
    'division', 'date', 'home_team', 'away_team',
    'full_time_home_goals', 'full_time_away_goals', 'full_time_result')))
ESSENTIAL = tuple(FIELD_NAMES.values())
GOALS = ('full_time_home_goals', 'full_time_away_goals')
PROVENANCE = ('source_file', 'source_sheet', 'source_row', 'source_sha256')
COLUMNS = (*ESSENTIAL, 'season', 'league', *PROVENANCE)
FIXTURE_KEY = ['league', 'date', 'home_team', 'away_team']
SOURCE_KEY = ['source_file', 'source_sheet', 'source_row']
SORT_KEY = ['date', 'league', 'home_team', 'away_team', 'season', *SOURCE_KEY]
SEASONS = tuple(f'{year}/{str(year + 1)[-2:]}' for year in range(2020, 2027))
PARTITIONS = {
    'matches_all': SEASONS[:6],
    'matches_development': SEASONS[:4],
    'matches_validation': SEASONS[4:5],
    'matches_test': SEASONS[5:6],
    'matches_ongoing_2026_27': SEASONS[6:],
}


def chronological(frame: pd.DataFrame) -> pd.DataFrame:
    """Calendar date first, with deterministic identifiers breaking date ties."""
    return frame.sort_values(SORT_KEY, kind='stable').reset_index(drop=True)


def prepare_sheet(frame: pd.DataFrame, *, season: str, league: str,
                  source_file: str, source_sha256: str) -> tuple[pd.DataFrame, dict, list]:
    """Validate and select a source table, preserving exact original team names.

    Exclusion reasons can overlap. Missing schemas and division/sheet mismatches
    stop processing instead of introducing an undocumented filtering policy.
    Source rows are 1-based Excel rows with the first row reserved for headers.
    """
    if league not in LEAGUES or season not in SEASONS:
        raise ValueError('Unsupported league or season')
    absent_columns = set(REQUIRED) - set(frame.columns)
    if absent_columns:
        raise ValueError(f'{source_file}/{league}: missing columns {sorted(absent_columns)}')
    raw = frame.loc[:, list(REQUIRED)].reset_index(drop=True).copy()
    v = validate_records(raw)
    wrong_division = ~v['missing']['Div'] & raw['Div'].ne(league)
    if wrong_division.any():
        raise ValueError(f'{source_file}/{league}: division does not match worksheet')
    reasons = {
        'missing_required_fields': pd.DataFrame(v['missing']).any(axis=1),
        'invalid_date': v['dates'].isna() & ~v['missing']['Date'],
        'invalid_goals': v['invalid_goals'],
        'invalid_result_code': v['invalid_result'],
        'inconsistent_result': v['inconsistent_result'],
    }
    keep = v['valid_completed']
    rejected = [{'source_file': source_file, 'source_sheet': league,
                 'source_row': int(i) + 2,
                 'reasons': [reason for reason, mask in reasons.items() if mask.loc[i]]}
                for i in raw.index[~keep]]
    selected = raw.loc[keep].rename(columns=FIELD_NAMES).copy()
    selected['date'] = v['dates'].loc[keep]
    for column in GOALS:
        selected[column] = pd.to_numeric(selected[column]).astype('int64')
    selected['season'] = season
    selected['league'] = league
    selected['source_file'] = source_file
    selected['source_sheet'] = league
    selected['source_row'] = selected.index + 2
    selected['source_sha256'] = source_sha256
    selected = chronological(selected.loc[:, list(COLUMNS)])
    summary = dict(season=season, league=league, input_records=len(raw),
                   retained_records=len(selected), excluded_records=len(rejected),
                   **{reason: int(mask.sum()) for reason, mask in reasons.items()})
    if len(rejected) != int(pd.DataFrame(reasons).any(axis=1).sum()):
        raise ValueError('Exclusion reasons do not reconcile with rejected records')
    return selected, summary, rejected


def validate_prepared(frame: pd.DataFrame) -> None:
    """Check integrity without deduplicating or silently dropping any records."""
    if tuple(frame.columns) != COLUMNS:
        raise ValueError('Unexpected prepared schema')
    if frame.apply(missing).any().any():
        raise ValueError('Missing essential or provenance values')
    if not pd.api.types.is_datetime64_any_dtype(frame['date']):
        raise ValueError('Dates must have a datetime dtype')
    for column in GOALS:
        if not valid_goals(frame[column]).all() or not pd.api.types.is_integer_dtype(frame[column]):
            raise ValueError('Goals must be non-negative integers')
    home, away = (frame[column] for column in GOALS)
    expected = np.where(home > away, 'H', np.where(home < away, 'A', 'D'))
    if not frame.full_time_result.eq(expected).all():
        raise ValueError('Full-time results disagree with scores')
    if not frame.division.eq(frame.league).all() or not frame.source_sheet.eq(frame.league).all():
        raise ValueError('League and source identifiers disagree')
    if not frame.league.isin(LEAGUES).all() or not frame.season.isin(SEASONS).all():
        raise ValueError('Unexpected league or season')
    if frame.duplicated(FIXTURE_KEY).any():
        raise ValueError('Duplicated fixtures require an explicit decision; none were removed')
    if frame.duplicated(SOURCE_KEY).any():
        raise ValueError('Duplicated source identifiers')
    if (not pd.api.types.is_integer_dtype(frame.source_row)
            or frame.source_row.lt(2).any()
            or not frame.source_sha256.str.fullmatch(r'[a-f0-9]{64}').all()):
        raise ValueError('Invalid provenance format')
    for season, group in frame.groupby('season'):
        year = int(season[:4])
        if not group.source_file.eq(f'all-euro-data-{year}-{year + 1}.xlsx').all():
            raise ValueError('Source workbook does not agree with season')
    if not frame.reset_index(drop=True).equals(chronological(frame)):
        raise ValueError('Prepared rows are not in deterministic chronological order')


def partition_matches(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Season-based partitions; actual date ranges must also be disjoint."""
    validate_prepared(frame)
    datasets = {name: chronological(frame.loc[frame.season.isin(seasons)].copy())
                for name, seasons in PARTITIONS.items()}
    for name, seasons in PARTITIONS.items():
        data = datasets[name]
        validate_prepared(data)
        represented = set(zip(data.season, data.league))
        expected = {(season, league) for season in seasons for league in LEAGUES}
        if represented != expected:
            raise ValueError(f'{name}: missing league-season coverage')
    evaluation = [datasets[name] for name in (
        'matches_development', 'matches_validation', 'matches_test')]
    for earlier, later in zip(evaluation, evaluation[1:]):
        if earlier.date.max() >= later.date.min():
            raise ValueError('Temporal overlap between evaluation partitions')
    separated = [*evaluation, datasets['matches_ongoing_2026_27']]
    for left, right in combinations(separated, 2):
        if not left.merge(right, on=SOURCE_KEY).empty or not left.merge(right, on=FIXTURE_KEY).empty:
            raise ValueError('Record overlap between partitions')
    completed = chronological(pd.concat(evaluation, ignore_index=True))
    if not completed.equals(datasets['matches_all']):
        raise ValueError('Completed dataset does not equal the union of evaluation partitions')
    return datasets


def prepare_project(root: Path) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Read seven raw workbooks, validate everything, then write local outputs."""
    root = Path(root).resolve()
    prepared, summaries, rejected, hashes = [], [], [], {}
    for year, season in zip(range(2020, 2027), SEASONS):
        path = root / 'data/raw' / f'all-euro-data-{year}-{year + 1}.xlsx'
        hashes[path.name] = sha256(path)  # A missing workbook fails immediately.
        with pd.ExcelFile(path, engine='openpyxl') as book:
            absent = set(LEAGUES) - set(book.sheet_names)
            if absent:
                raise ValueError(f'{path.name}: missing worksheets {sorted(absent)}')
            for league in LEAGUES:
                raw = pd.read_excel(book, sheet_name=league, usecols=list(REQUIRED),
                                    dtype=object, keep_default_na=False)
                table, summary, issues = prepare_sheet(raw, season=season, league=league,
                    source_file=path.name, source_sha256=hashes[path.name])
                prepared.append(table)
                summaries.append(summary)
                rejected.extend(issues)
        if sha256(path) != hashes[path.name]:
            raise RuntimeError(f'Raw workbook changed while reading: {path}')
    datasets = partition_matches(chronological(pd.concat(prepared, ignore_index=True)))
    summary = pd.DataFrame(summaries)
    # Revalidate all seven hashes before publishing outputs.
    for filename, expected in hashes.items():
        if sha256(root / 'data/raw' / filename) != expected:
            raise RuntimeError(f'Raw workbook changed during preparation: {filename}')
    destination = root / 'data/processed'
    destination.mkdir(parents=True, exist_ok=True)
    for name, data in datasets.items():
        data.to_csv(destination / f'{name}.csv', index=False, date_format='%Y-%m-%d')
    manifest = {'schema_version': 1, 'source_sha256': hashes,
                'league_scope': list(LEAGUES), 'partitions': PARTITIONS,
                'counts_by_league_season': summary.to_dict(orient='records'),
                'excluded_source_records': rejected,
                'outputs': {f'{name}.csv': {'rows': len(data),
                    'sha256': sha256(destination / f'{name}.csv')}
                    for name, data in datasets.items()}}
    (destination / 'preparation_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    write_preparation_report(root, datasets, summary)
    return datasets, summary


def write_preparation_report(root: Path, datasets: dict, summary: pd.DataFrame) -> None:
    counts = summary.pivot(index='season', columns='league', values='retained_records')
    counts = counts.reindex(columns=LEAGUES)
    counts['total'] = counts.sum(axis=1)
    outputs = pd.DataFrame([dict(file=f'data/processed/{name}.csv', records=len(data),
        earliest_date=str(data.date.min().date()), latest_date=str(data.date.max().date()))
        for name, data in datasets.items()])
    reasons = ['missing_required_fields', 'invalid_date', 'invalid_goals',
               'invalid_result_code', 'inconsistent_result']
    exclusions = summary.groupby('season', sort=True)[['input_records', 'retained_records',
                                                       'excluded_records', *reasons]].sum().reset_index()
    text = f'''# Data Preparation

## Scope and rules

Preparation reads the original seven Excel workbooks with pandas/openpyxl, using
only E0 (Premier League), SP1 (La Liga), D1 (Bundesliga), I1 (Serie A), and F1
(Ligue 1). Seasons 2020/21–2025/26 form the completed-season data; ongoing 2026/27
is exported separately and is not used in the three evaluation partitions.
The prior diagnostic audit is in `docs/data_audit_report.md`.

Only the seven required fields are selected. A record is retained when every
required field is present, its date is parseable under the audit's explicit
Excel/day-first/ISO convention, goals are finite non-negative integers, and FTR
is H/D/A and agrees with the score. Blank/whitespace-only strings are missing;
literal strings such as `NA` are preserved. No imputation is performed.
Numeric integer goal representations are stored as int64, and dates as pandas
datetimes in memory / ISO `YYYY-MM-DD` in CSVs. Team names remain exactly as read.

Field mapping: `Div` → `division`, `Date` → `date`, `HomeTeam` → `home_team`,
`AwayTeam` → `away_team`, `FTHG` → `full_time_home_goals`,
`FTAG` → `full_time_away_goals`, `FTR` → `full_time_result`.
Added fields: `season`, `league`, `source_file`, `source_sheet`, `source_row`,
and `source_sha256`. Source rows are 1-based Excel row numbers including the header;
file/sheet/row trace each match, and SHA-256 identifies the input workbook version.

Rows are sorted by date, league, home team, away team, season, source file, source
sheet, and source row. Date ties have a deterministic order, not an inferred
kickoff order. Betting odds and all other source columns are omitted.
No team-name normalization, match-count filtering, date-window filtering, fixture
deduplication, feature engineering, or statistical modelling is applied.

Missing workbooks/worksheets/required columns, division/sheet mismatches, duplicate
fixtures or source identifiers, missing league-season coverage, and overlapping
evaluation dates stop execution for an explicit decision. These are integrity
checks, not additional automatic exclusion rules. Fixture uniqueness uses league,
calendar date, and exact home/away names, including checks across season labels.

## Resulting match counts

{markdown_table(counts.reset_index())}

{markdown_table(outputs)}

`matches_all.csv` intentionally overlaps its development/validation/test subsets.
Those three subsets are mutually disjoint by source identifiers and fixture keys,
and have strictly separated calendar-date ranges. Their union equals
`matches_all.csv`. Ongoing 2026/27 is separate from all of them.

## Exclusions

Across the selected league-seasons: **{int(summary.input_records.sum()):,} input
records**, **{int(summary.retained_records.sum()):,} retained**, and
**{int(summary.excluded_records.sum())} excluded**. Reason counts may overlap for
one rejected record; `excluded_records` counts distinct rows.

{markdown_table(exclusions)}

Other leagues are outside the requested scope, not quality-based exclusions.
The missing-score record found by the audit in F2 is outside these five leagues.
Uneven team participation is not a reason for exclusion. The current file snapshot,
including ongoing 2026/27, is used without an extra date cutoff.

## Validation and reproducibility

All prepared essential/provenance fields are nonmissing; goals are non-negative
integers and results agree with scores. No duplicate fixture/source keys were found.
All five leagues occur in every selected season and every output. Development,
validation and test have strictly ordered dates. 2026/27 does not occur in completed
outputs. Source hashes were checked before/after reads and before export; raw files
were not modified. Validation failures raise errors rather than being silently ignored.

Activate `.venv` and run every cell in `notebooks/02_data_preparation.ipynb` from
the root or `notebooks/`. Functions are in `src/dixon_coles_modern/prepare.py`;
run `python -m pytest` for the full test suite. Repeated execution with identical
inputs produces identically ordered CSVs. CSV readers should explicitly parse
`date` as datetime and retain team-name strings without default NA coercion.

All five CSVs and `data/processed/preparation_manifest.json` are local and excluded
from Git by the existing rules. The manifest records input/output hashes, partition
definitions, per-league-season counts, and excluded source row pointers/reasons.
This report and the notebook display aggregates only. The environment, original
Excel files, audit findings, and research objectives remain unchanged.
'''
    (root / 'docs').mkdir(exist_ok=True)
    (root / 'docs/data_preparation.md').write_text(text)
