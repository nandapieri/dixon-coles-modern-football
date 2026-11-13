"""Read-only workbook diagnostics. Parsed values are temporary validation views only."""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import unicodedata

import numpy as np
import pandas as pd
from openpyxl import load_workbook

REQUIRED = ('Div', 'Date', 'HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'FTR')
SEASONS = tuple(f'{year}/{str(year + 1)[-2:]}' for year in range(2020, 2027))
ODDS_PREFIXES = ('B365', 'BW', 'IW', 'PS', 'WH', 'VC', 'Max', 'Avg', 'BF',
                 '1XB', 'BFE', 'BFD', 'BMGM', 'BV', 'CL', 'LB', 'PP', 'SKB', 'P')
REPRESENTATIVE_ODDS = tuple(p + s for p in ('B365', 'PS', 'Max', 'Avg')
                            for s in ('H', 'D', 'A', 'CH', 'CD', 'CA'))


def missing(values: pd.Series) -> pd.Series:
    """Missing means null or a whitespace-only string, not literal NA team names."""
    return values.isna() | values.map(lambda x: isinstance(x, str) and not x.strip())


def valid_goals(values: pd.Series) -> pd.Series:
    """Numeric integer representations are accepted; booleans and infinities are not."""
    numbers = pd.to_numeric(values, errors='coerce')
    return (numbers.notna() & np.isfinite(numbers) & numbers.ge(0)
            & numbers.mod(1).eq(0)
            & ~values.map(lambda x: isinstance(x, (bool, np.bool_))))


def parse_date(value):
    """Accept native Excel dates, explicit day-first strings, or ISO calendar dates.

    Numeric serials and ambiguous free-form strings are not guessed. Two-digit
    years use Python's strptime pivot (1969–2068); season checks catch mismatches.
    """
    if isinstance(value, (datetime, date, pd.Timestamp)):
        if pd.isna(value):
            return pd.NaT
        return pd.Timestamp(value).normalize()
    if not isinstance(value, str):
        return pd.NaT
    for fmt in ('%d/%m/%Y', '%d/%m/%y', '%Y-%m-%d', '%Y-%m-%d %H:%M:%S'):
        try:
            return pd.Timestamp(datetime.strptime(value.strip(), fmt)).normalize()
        except ValueError:
            pass
    return pd.NaT


def validate_records(frame: pd.DataFrame) -> dict:
    """Return masks and temporary numeric/date views without changing the input."""
    fields = {c: frame[c] if c in frame else pd.Series(pd.NA, index=frame.index)
              for c in REQUIRED}
    absent = {c: missing(s) for c, s in fields.items()}
    home, away = (pd.to_numeric(fields[c], errors='coerce') for c in ('FTHG', 'FTAG'))
    complete_scores = ~absent['FTHG'] & ~absent['FTAG']
    scores_valid = valid_goals(fields['FTHG']) & valid_goals(fields['FTAG'])
    invalid_goals = ((~absent['FTHG'] & ~valid_goals(fields['FTHG']))
                     | (~absent['FTAG'] & ~valid_goals(fields['FTAG'])))
    expected = pd.Series(np.where(home > away, 'H', np.where(home < away, 'A', 'D')),
                         index=frame.index)
    result_valid = fields['FTR'].isin(['H', 'D', 'A'])
    inconsistent = scores_valid & result_valid & fields['FTR'].ne(expected)
    invalid_result = ~absent['FTR'] & ~result_valid
    dates = fields['Date'].map(parse_date).astype('datetime64[ns]')
    teams_present = ~absent['HomeTeam'] & ~absent['AwayTeam']
    complete_required = ~pd.DataFrame(absent).any(axis=1)
    return dict(fields=fields, missing=absent, dates=dates,
                complete_scores=complete_scores, valid_scores=scores_valid,
                invalid_goals=invalid_goals, invalid_result=invalid_result,
                inconsistent_result=inconsistent, teams_present=teams_present,
                valid_completed=(complete_required & scores_valid & result_valid
                                 & ~inconsistent & dates.notna()))


def fixture_diagnostics(frame: pd.DataFrame, validation: dict) -> tuple[dict, list]:
    """Fixture keys are local to a worksheet; missing keys are explicitly excluded."""
    dates, fields = validation['dates'], validation['fields']
    key_complete = (dates.notna() & validation['teams_present']
                    & ~validation['missing']['Div'])
    keys = pd.DataFrame({'date': dates, 'home': fields['HomeTeam'],
                         'away': fields['AwayTeam']})
    groups = []
    for _, indices in keys.loc[key_complete].groupby(['date', 'home', 'away'], sort=False).groups.items():
        if len(indices) > 1:
            scores = frame.loc[indices].reindex(columns=['FTHG', 'FTAG'])
            valid = validation['valid_scores'].loc[indices]
            conflict = len(scores.loc[valid].apply(pd.to_numeric).drop_duplicates()) > 1
            groups.append({'excel_rows': [int(i) + 2 for i in indices],
                           'conflicting_scores': conflict})
    exact = frame.duplicated(keep=False)
    return dict(exact_duplicate_rows=int(exact.sum()),
                exact_duplicate_excess=int(frame.duplicated().sum()),
                fixture_duplicate_groups=len(groups),
                fixture_duplicate_rows=sum(len(g['excel_rows']) for g in groups),
                fixture_duplicate_excess=sum(len(g['excel_rows']) - 1 for g in groups),
                conflicting_fixture_groups=sum(g['conflicting_scores'] for g in groups),
                conflicting_fixture_rows=sum(len(g['excel_rows']) for g in groups if g['conflicting_scores']),
                incomplete_fixture_key_rows=int((~key_complete).sum()),
                exact_example_excel_rows=json.dumps([int(i) + 2 for i in frame.index[exact][:6]]),
                fixture_example_excel_rows=json.dumps([g['excel_rows'] for g in groups[:3]])), groups


def name_key(name: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', name).casefold()
                   if c.isalnum() and not unicodedata.combining(c))


def naming_candidates(names: list[str]) -> dict[str, list[str]]:
    """Conservative string similarity flags, never identity decisions or renaming."""
    result = {name: [] for name in names}
    for i, left in enumerate(names):
        for right in names[i + 1:]:
            a, b = name_key(left), name_key(right)
            if a and b and (a == b or SequenceMatcher(None, a, b).ratio() >= .88):
                result[left].append(right)
                result[right].append(left)
    return result


def odds_kind(column: str) -> tuple[str, str] | None:
    for prefix in sorted(ODDS_PREFIXES, key=len, reverse=True):
        if column.startswith(prefix):
            suffix = column[len(prefix):]
            closing = suffix.startswith('C')
            market = suffix[1:] if closing else suffix
            if market in ('H', 'D', 'A', '>2.5', '<2.5', 'AHH', 'AHA'):
                return ('closing' if closing else 'pre_closing_snapshot',
                        '1X2' if market in ('H', 'D', 'A') else 'totals_or_handicap')
    if column in ('AHh', 'AHCh'):
        return ('closing' if column == 'AHCh' else 'pre_closing_snapshot', 'handicap_line')
    return None


def sha256(path: Path) -> str:
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def audit_project(root: Path, as_of: str = '2026-11-13') -> dict[str, pd.DataFrame]:
    """Inspect all expected workbooks and write aggregates plus local diagnostics.

    Fail on missing files/read errors. Never mutate or export match datasets.
    """
    root = Path(root)
    audit_date = pd.Timestamp(as_of)
    inventory, quality, duplicates, teams, odds, diagnostics = [], [], [], [], [], []
    previous_schema = {}
    hashes = {}
    for year, season in zip(range(2020, 2027), SEASONS):
        path = root / 'data/raw' / f'all-euro-data-{year}-{year + 1}.xlsx'
        if not path.is_file():
            raise FileNotFoundError(path)
        hashes[path.name] = sha256(path)
        # Raw headers/dimensions complement pandas' effective table dimensions.
        workbook = load_workbook(path, read_only=True, data_only=True)
        with pd.ExcelFile(path, engine='openpyxl') as excel:
            for league in excel.sheet_names:
                sheet = workbook[league]
                header = next(sheet.values, ())
                frame = pd.read_excel(excel, sheet_name=league, dtype=object, keep_default_na=False)
                columns = list(frame.columns)
                base = dict(season=season, league=league, ongoing=year == 2026)
                old = previous_schema.get(league)
                inventory.append(dict(**base, workbook=path.name, total_rows=len(frame),
                    total_columns=len(columns), available_fields=json.dumps(columns),
                    empty_worksheet=frame.empty,
                    fully_blank_records=int(frame.apply(missing).all(axis=1).sum()),
                    excel_max_row=sheet.max_row, excel_max_column=sheet.max_column,
                    blank_header_count=sum(v is None or v == '' for v in header),
                    duplicate_header_count=sum(n - 1 for n in Counter(v for v in header if v is not None).values()),
                    added_fields=json.dumps(sorted(set(columns) - old)) if old is not None else '[]',
                    removed_fields=json.dumps(sorted(old - set(columns))) if old is not None else '[]',
                    schema_changed=old is not None and old != set(columns),
                    sha256=hashes[path.name]))
                previous_schema[league] = set(columns)
                v = validate_records(frame)
                dates, fields = v['dates'], v['fields']
                outside = dates.notna() & ((dates < pd.Timestamp(year, 7, 1))
                                          | (dates > pd.Timestamp(year + 1, 6, 30)))
                valid_dates = dates.dropna()
                result_issue = v['invalid_result'] | v['inconsistent_result']
                same_team = v['teams_present'] & fields['HomeTeam'].eq(fields['AwayTeam'])
                div_mismatch = ~v['missing']['Div'] & fields['Div'].ne(league)
                row = dict(**base, total_records=len(frame),
                    missing_required_columns=json.dumps([c for c in REQUIRED if c not in frame]),
                    complete_final_scores=int(v['complete_scores'].sum()),
                    valid_final_scores=int(v['valid_scores'].sum()),
                    valid_completed_matches=int(v['valid_completed'].sum()),
                    invalid_goal_records=int(v['invalid_goals'].sum()),
                    invalid_result_codes=int(v['invalid_result'].sum()),
                    inconsistent_results=int(v['inconsistent_result'].sum()),
                    invalid_or_inconsistent_results=int(result_issue.sum()),
                    invalid_nonmissing_dates=int((dates.isna() & ~v['missing']['Date']).sum()),
                    invalid_or_missing_dates=int(dates.isna().sum()),
                    valid_date_records=int(dates.notna().sum()),
                    earliest_date=str(valid_dates.min().date()) if len(valid_dates) else '',
                    latest_date=str(valid_dates.max().date()) if len(valid_dates) else '',
                    outside_season_window=int(outside.sum()),
                    dates_after_audit_date=int((dates > audit_date).sum()),
                    backwards_date_steps=int((valid_dates.diff() < pd.Timedelta(0)).sum()),
                    self_fixtures=int(same_team.sum()), div_sheet_mismatches=int(div_mismatch.sum()))
                missing_any = pd.DataFrame(v['missing']).any(axis=1)
                row['missing_required_records'] = int(missing_any.sum())
                row['missing_required_example_excel_rows'] = json.dumps(
                    [int(i) + 2 for i in frame.index[missing_any][:5]])
                backwards = dates.notna() & dates.ffill().diff().lt(pd.Timedelta(0))
                row['backwards_example_excel_rows'] = json.dumps(
                    [int(i) + 2 for i in frame.index[backwards][:5]])
                for c in REQUIRED:
                    row[f'missing_{c}'] = int(v['missing'][c].sum())
                    row[f'missing_{c}_pct'] = 100 * row[f'missing_{c}'] / len(frame) if len(frame) else np.nan
                quality.append(row)
                dup, groups = fixture_diagnostics(frame, v)
                duplicates.append(dict(**base, **dup))
                # No team normalization: retain exact identifiers in aggregate counts.
                h = fields['HomeTeam'][~v['missing']['HomeTeam']]
                a = fields['AwayTeam'][~v['missing']['AwayTeam']]
                counts = pd.concat([h, a]).value_counts()
                median = float(counts.median()) if len(counts) else np.nan
                q1, q3 = counts.quantile([.25, .75]) if len(counts) else (np.nan, np.nan)
                iqr = q3 - q1
                for team, count in counts.items():
                    participation = (fields['HomeTeam'].eq(team) | fields['AwayTeam'].eq(team)) & dates.notna()
                    day_counts = dates[participation].value_counts()
                    teams.append(dict(**base, team=team, unique_teams=len(counts),
                        matches_played=int(count), home_matches=int(h.eq(team).sum()),
                        away_matches=int(a.eq(team).sum()),
                        completed_matches=int(((fields['HomeTeam'].eq(team) | fields['AwayTeam'].eq(team)) & v['valid_completed']).sum()),
                        median_matches=median, minimum_matches=int(counts.min()), maximum_matches=int(counts.max()),
                        low_count_flag=bool(count < q1 - 1.5 * iqr or count < .75 * median),
                        high_count_flag=bool(count > q3 + 1.5 * iqr or count > 1.25 * median),
                        same_day_multiple_fixture_dates=int((day_counts > 1).sum()),
                        nonstring_identifier=not isinstance(team, str)))
                odds_columns = {str(c): odds_kind(str(c)) for c in columns if odds_kind(str(c))}
                for c in sorted(set(odds_columns) | set(REPRESENTATIVE_ODDS)):
                    present = c in frame
                    miss = int(missing(frame[c]).sum()) if present else len(frame)
                    timing, market = odds_kind(c)
                    odds.append(dict(**base, field=c, present=present, market=market, timing=timing,
                        total_records=len(frame), missing_values=miss,
                        missing_pct=100 * miss / len(frame) if len(frame) else np.nan))
                issues = {'missing_required': missing_any, 'backwards_date_step': backwards,
                          'after_audit_date': dates > audit_date, 'invalid_goal': v['invalid_goals'], 'result_issue': result_issue,
                          'invalid_date': dates.isna(), 'outside_season_window': outside,
                          'same_team': same_team, 'division_mismatch': div_mismatch}
                diagnostics.append(dict(**base, workbook=path.name, duplicate_groups=groups,
                    issues={name: [int(i) + 2 for i in frame.index[mask]] for name, mask in issues.items()}))
        workbook.close()
        if sha256(path) != hashes[path.name]:
            raise RuntimeError(f'Input changed during audit: {path}')
    tables = {'data_inventory': pd.DataFrame(inventory),
              'data_quality_summary': pd.DataFrame(quality),
              'duplicate_report': pd.DataFrame(duplicates),
              'team_consistency_report': pd.DataFrame(teams),
              'odds_coverage': pd.DataFrame(odds)}
    team_table = tables['team_consistency_report']
    team_table['naming_candidates'] = '[]'
    for league, group in team_table.groupby('league'):
        names = sorted({t for t in group.team if isinstance(t, str)})
        candidates = naming_candidates(names)
        for index in group.index:
            team_table.at[index, 'naming_candidates'] = json.dumps(candidates.get(team_table.at[index, 'team'], []))
    destination = root / 'results/tables'
    destination.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(destination / f'{name}.csv', index=False)
    local = root / 'data/processed/audit_diagnostics.json'
    local.write_text(json.dumps({'as_of': as_of, 'input_sha256': hashes,
                               'worksheets': diagnostics}, indent=2) + '\n')
    write_report(root, tables, as_of)
    return tables


def markdown_table(table: pd.DataFrame) -> str:
    """Small Markdown tables without an extra formatting dependency."""
    table = table.fillna('')
    lines = ['| ' + ' | '.join(map(str, table.columns)) + ' |',
             '| ' + ' | '.join('---' for _ in table.columns) + ' |']
    for row in table.itertuples(index=False, name=None):
        lines.append('| ' + ' | '.join(str(x).replace('|', '\\|') for x in row) + ' |')
    return '\n'.join(lines)


def write_report(root: Path, tables: dict, as_of: str) -> None:
    inv, q, dup, team, odds = (tables[name] for name in (
        'data_inventory', 'data_quality_summary', 'duplicate_report',
        'team_consistency_report', 'odds_coverage'))
    n = int(q.total_records.sum())
    coverage = q.groupby('season', sort=True).agg(worksheets=('league', 'size'),
        records=('total_records', 'sum'), valid_completed=('valid_completed_matches', 'sum'),
        earliest=('earliest_date', 'min'), latest=('latest_date', 'max')).reset_index()
    completeness = pd.DataFrame([dict(field=c, missing=int(q[f'missing_{c}'].sum()),
        missing_pct=round(100 * q[f'missing_{c}'].sum() / n, 4)) for c in REQUIRED])
    representative = odds[odds.field.isin(REPRESENTATIVE_ODDS)].groupby('field').agg(
        present_sheets=('present', 'sum'), missing=('missing_values', 'sum'),
        records=('total_records', 'sum')).reset_index()
    representative['missing_pct'] = (100 * representative.missing / representative.records).round(3)
    candidates = team[team.naming_candidates.ne('[]')][['league', 'team', 'naming_candidates']].drop_duplicates()
    flagged = team[team.low_count_flag | team.high_count_flag]
    changed = inv[inv.schema_changed]
    structures = team.groupby(['season', 'league']).agg(teams=('unique_teams', 'first'),
        min_matches=('matches_played', 'min'), max_matches=('matches_played', 'max')).reset_index()
    missing_sheets = q[q.missing_required_records.gt(0)]
    backwards_sheets = q[q.backwards_date_steps.gt(0)]
    flagged_completed = flagged[~flagged.ongoing]
    name_overlap = []
    for league, group in team.groupby('league'):
        seen = group.groupby('team').season.agg(set).to_dict()
        for name in sorted(seen):
            for other in json.loads(group.loc[group.team.eq(name), 'naming_candidates'].iloc[0]):
                if name < other:
                    name_overlap.append(dict(league=league, name_a=name, name_b=other,
                        seasons_together=', '.join(sorted(seen[name] & seen.get(other, set())))))
    text = f'''# Data Quality Audit

Audit reference date: **{as_of}**. Diagnostic inspection only; no cleaning,
record removal, team renaming, processed match dataset, or modelling was performed.

## 1. Dataset overview

Inspected **{inv.workbook.nunique()} workbooks**, **{len(inv)} worksheets**, and
**{n:,} records**. There are **{int(q.complete_final_scores.sum()):,} records with
both final-score fields present**, **{int(q.valid_final_scores.sum()):,} with valid
non-negative integer scores**, and **{int(q.valid_completed_matches.sum()):,} valid
completed records** ({100*q.valid_completed_matches.sum()/n:.3f}%). The latter require
all seven required fields, parseable dates, and score-consistent H/D/A results;
they are record counts before deduplication and do not certify external accuracy.

Source files were SHA-256 hashed before and after inspection; all remained
unchanged. Hashes are recorded in `data_inventory.csv`. Rows mean pandas-loaded
data rows excluding the header; fully blank internal rows are retained and counted,
while trailing blank/formatting-only Excel ranges may not be loaded. Excel physical
dimensions and original header anomalies are recorded separately.

Empty tables: **{int(inv.empty_worksheet.sum())}**. Fully blank loaded records:
**{int(inv.fully_blank_records.sum())}**. Missing required columns across sheets:
**{int(q.missing_required_columns.ne('[]').sum())}** sheets.

## 2. Competition and season coverage

Identified **{q.league.nunique()} competition worksheet codes**:
{', '.join(sorted(q.league.unique()))}. These are source identifiers, not inferred
competition formats. `Div`/sheet mismatches: **{int(q.div_sheet_mismatches.sum())}**.

{markdown_table(coverage)}

**2026/27 is ongoing and incomplete**. Its current coverage is descriptive;
missing future fixtures are not errors. Completed-season coverage is also not
certified against an authoritative fixture list.

Column sets changed in **{len(changed)} league-season transitions**. The inventory
lists every field and additions/removals relative to the preceding available
season of the same league. Blank header cells: **{int(inv.blank_header_count.sum())}**;
duplicate nonblank headers: **{int(inv.duplicate_header_count.sum())}**. Pandas may
label blank headers `Unnamed: ...` and suffix duplicates; original header anomaly
counts come directly from openpyxl. These are schema diagnostics, not silently
standardized fields.

## 3. Required-field completeness

{markdown_table(completeness)}

Nulls and whitespace-only strings count as missing. Absent columns count as
missing for every row. Literal strings such as `NA` are retained. Percentages use
all loaded records; column-specific counts can overlap within a record.

Confirmed nonmissing invalid goal records: **{int(q.invalid_goal_records.sum())}**.
Invalid nonmissing FTR codes: **{int(q.invalid_result_codes.sum())}**;
score/result inconsistencies: **{int(q.inconsistent_results.sum())}**.
**{int(q.missing_required_records.sum())} distinct records** have at least one missing required field.

{markdown_table(missing_sheets[['season', 'league', 'total_records', 'missing_FTHG', 'missing_FTAG', 'missing_FTR', 'missing_required_example_excel_rows']]) if len(missing_sheets) else 'No missing required fields were found.'}

Missing scores/results are reported separately rather than labelled invalid codes.
Numeric integer strings are accepted for validation only; negatives, fractions,
booleans, and infinities are rejected. No source values are replaced.

## 4. Duplicate and consistency findings

Exact duplicate participation: **{int(dup.exact_duplicate_rows.sum())} rows**,
with **{int(dup.exact_duplicate_excess.sum())} excess copies**. Potential fixture
duplicates: **{int(dup.fixture_duplicate_groups.sum())} groups**,
**{int(dup.fixture_duplicate_rows.sum())} rows**, and
**{int(dup.fixture_duplicate_excess.sum())} excess records**. Conflicting valid-score
duplicates: **{int(dup.conflicting_fixture_groups.sum())} groups** /
**{int(dup.conflicting_fixture_rows.sum())} rows**.

Fixture keys use season, worksheet league, parsed date, and exact home/away team
identifiers. **{int(dup.incomplete_fixture_key_rows.sum())} rows** with missing or
unparseable keys are not grouped; they remain in completeness diagnostics.
Conflicts compare valid score pairs; missing or invalid scores are not treated as
confirmed score disagreements. Example Excel row pointers appear in
`duplicate_report.csv`; complete issue row pointers are local in
`data/processed/audit_diagnostics.json` (Git-ignored). No match rows are exported.
Self-fixtures: **{int(q.self_fixtures.sum())}**. Teams appearing more than once on
the same date: **{int(team.same_day_multiple_fixture_dates.sum())} team-date flags**,
which may overlap duplicate rows and require investigation.

## 5. Date validation findings

Valid date records: **{int(q.valid_date_records.sum()):,}**. Invalid nonmissing dates:
**{int(q.invalid_nonmissing_dates.sum())}**. Missing or invalid dates combined:
**{int(q.invalid_or_missing_dates.sum())}**. Dates outside the broad July 1–June 30
season screen: **{int(q.outside_season_window.sum())}**. Dates after the reference
date: **{int(q.dates_after_audit_date.sum())}**. Backward steps in worksheet row
order: **{int(q.backwards_date_steps.sum())}**.

{markdown_table(backwards_sheets[['season', 'league', 'backwards_date_steps', 'backwards_example_excel_rows']]) if len(backwards_sheets) else 'No backward date steps were found.'}

Native Excel dates, day-first `DD/MM/YYYY` or `DD/MM/YY` strings and ISO calendar
dates are accepted explicitly. Numeric serials are not guessed. Day/month
ambiguity is resolved by the declared day-first convention, not by individual
row inference. Two-digit years follow the Python 1969–2068 pivot. Dates are
compared at calendar-day resolution. Earliest/latest dates and counts per sheet
are in `data_quality_summary.csv`. Backward row order and out-of-window dates are
**potential anomalies**, not proof of incorrect matches; rescheduling and unusual
season calendars require source checks.

## 6. Team naming observations

Observed team counts and match-count ranges are diagnostic aggregates, with no
assumption of a 20-team/38-match format. Every team-season's home, away, total,
and valid-completed participation counts are in `team_consistency_report.csv`.
**{len(flagged)} team-season rows** have relative count flags. A count is flagged
outside the within-sheet 1.5-IQR fences or below 75% / above 125% of the sheet's
median. These are screening heuristics, especially tentative in ongoing seasons
and competitions with split phases, unbalanced schedules, or format changes.
There are **{len(flagged_completed)} flags in completed seasons** and
**{len(flagged) - len(flagged_completed)} in ongoing 2026/27**. Completed-season examples:

{markdown_table(flagged_completed[['season', 'league', 'team', 'matches_played', 'median_matches']].head(12))}

{markdown_table(structures.groupby('league').agg(min_teams=('teams','min'), max_teams=('teams','max'), min_team_matches=('min_matches','min'), max_team_matches=('max_matches','max')).reset_index())}

Potential name pairs: **{len(candidates)} directional team-name entries**.
A temporary Unicode/case/punctuation-insensitive comparison key or string similarity
at least 0.88 flags candidates across seasons within each competition. This is
not proof of identity, nor a comprehensive entity-resolution procedure; promotion,
relegation, club changes, and distinct similarly named teams must be considered.
No identifiers were changed or merged.

{markdown_table(candidates.head(20)) if len(candidates) else 'No candidates met the declared screening threshold.'}

{markdown_table(pd.DataFrame(name_overlap)) if name_overlap else ''}

Co-occurrence in a season is evidence against treating a similar-name pair as a
simple across-season spelling change; club identity still requires external checks.

## 7. Odds availability

`odds_coverage.csv` lists recognized odds/handicap fields and missingness by
league-season, plus representative 1X2 fields even when absent. Absence is explicit
and contributes 100% missingness. Timing distinguishes closing `C` fields from
pre-closing snapshots, following the [provider definitions](https://football-data.co.uk/downloadm.php).
The latter were collected after market opening and are not necessarily the first
available market prices. Non-1X2 fields and handicap lines are labelled separately.
Schema coverage is not a certification of numerical odds validity.

{markdown_table(representative)}

These percentages use all loaded rows across all sheets. No returns, efficiency,
profitability, or implied probability calculations were performed.

## 8. Risks for future modelling

- Missing or inconsistent required fields and duplicated fixtures can alter training/evaluation samples; inspect the reported source row pointers before decisions.
- Changing schemas and bookmaker coverage may compromise comparisons over time.
- Season formats, team counts, promotions/relegations and incomplete 2026/27 coverage prevent a single universal completeness expectation.
- Date interpretation, rescheduling and potential naming differences need documented checks before chronological splitting or temporal weighting.
- Passing internal checks does not establish source accuracy, odds collection timestamps, or complete fixture coverage.

## 9. Recommendations for the next preparation phase

1. Review every flagged source row and confirm competition formats and season calendars against authoritative sources.
2. Establish explicit policies for missing fields, invalid values, duplicates, and team identity; retain provenance and decision logs.
3. Define a data cutoff and separate ongoing 2026/27 from completed seasons before designing chronological validation.
4. Select harmonized fields and odds snapshots only after checking their definitions and coverage.
5. Implement preparation only after approval; no automatic league, team, or match exclusions are made here.

## Reproduction and output scope

Activate `.venv`, open `notebooks/01_data_audit.ipynb`, select the project kernel,
and run all cells from the root or `notebooks/`. All seven expected workbooks are
required: read failures stop execution. The notebook calls reusable functions in
`src/dixon_coles_modern/audit.py`; run focused tests with
`python -m pytest tests/test_audit.py`. No new dependencies are required.
The five CSVs contain aggregate diagnostics, team aggregates, schema metadata,
and minimal source row pointers, not record-level match exports. The local JSON
contains diagnostic pointers and is excluded by the existing data ignore rules.
Notebook displays are aggregate only. Audit date is an explicit rerun parameter.
'''
    (root / 'docs/data_audit_report.md').write_text(text)
