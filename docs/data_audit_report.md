# Data Quality Audit

Audit reference date: **2026-11-13**. Diagnostic inspection only; no cleaning,
record removal, team renaming, processed match dataset, or modelling was performed.

## 1. Dataset overview

Inspected **7 workbooks**, **154 worksheets**, and
**48,827 records**. There are **48,826 records with
both final-score fields present**, **48,826 with valid
non-negative integer scores**, and **48,826 valid
completed records** (99.998%). The latter require
all seven required fields, parseable dates, and score-consistent H/D/A results;
they are record counts before deduplication and do not certify external accuracy.

Source files were SHA-256 hashed before and after inspection; all remained
unchanged. Hashes are recorded in `data_inventory.csv`. Rows mean pandas-loaded
data rows excluding the header; fully blank internal rows are retained and counted,
while trailing blank/formatting-only Excel ranges may not be loaded. Excel physical
dimensions and original header anomalies are recorded separately.

Empty tables: **0**. Fully blank loaded records:
**0**. Missing required columns across sheets:
**0** sheets.

## 2. Competition and season coverage

Identified **22 competition worksheet codes**:
B1, D1, D2, E0, E1, E2, E3, EC, F1, F2, G1, I1, I2, N1, P1, SC0, SC1, SC2, SC3, SP1, SP2, T1. These are source identifiers, not inferred
competition formats. `Div`/sheet mismatches: **0**.

| season | worksheets | records | valid_completed | earliest | latest |
| --- | --- | --- | --- | --- | --- |
| 2020/21 | 22 | 7648 | 7648 | 2020-08-01 | 2021-05-30 |
| 2021/22 | 22 | 7822 | 7822 | 2021-07-23 | 2022-05-29 |
| 2022/23 | 22 | 7830 | 7830 | 2022-07-15 | 2023-06-07 |
| 2023/24 | 22 | 7800 | 7800 | 2023-07-28 | 2024-06-02 |
| 2024/25 | 22 | 7681 | 7681 | 2024-07-26 | 2025-06-01 |
| 2025/26 | 22 | 7647 | 7646 | 2025-07-25 | 2026-05-31 |
| 2026/27 | 22 | 2399 | 2399 | 2026-07-31 | 2026-11-09 |

**2026/27 is ongoing and incomplete**. Its current coverage is descriptive;
missing future fixtures are not errors. Completed-season coverage is also not
certified against an authoritative fixture list.

Column sets changed in **66 league-season transitions**. The inventory
lists every field and additions/removals relative to the preceding available
season of the same league. Blank header cells: **7**;
duplicate nonblank headers: **0**. Pandas may
label blank headers `Unnamed: ...` and suffix duplicates; original header anomaly
counts come directly from openpyxl. These are schema diagnostics, not silently
standardized fields.

## 3. Required-field completeness

| field | missing | missing_pct |
| --- | --- | --- |
| Div | 0 | 0.0 |
| Date | 0 | 0.0 |
| HomeTeam | 0 | 0.0 |
| AwayTeam | 0 | 0.0 |
| FTHG | 1 | 0.002 |
| FTAG | 1 | 0.002 |
| FTR | 1 | 0.002 |

Nulls and whitespace-only strings count as missing. Absent columns count as
missing for every row. Literal strings such as `NA` are retained. Percentages use
all loaded records; column-specific counts can overlap within a record.

Confirmed nonmissing invalid goal records: **0**.
Invalid nonmissing FTR codes: **0**;
score/result inconsistencies: **0**.
**1 distinct records** have at least one missing required field.

| season | league | total_records | missing_FTHG | missing_FTAG | missing_FTR | missing_required_example_excel_rows |
| --- | --- | --- | --- | --- | --- | --- |
| 2025/26 | F2 | 306 | 1 | 1 | 1 | [137] |

Missing scores/results are reported separately rather than labelled invalid codes.
Numeric integer strings are accepted for validation only; negatives, fractions,
booleans, and infinities are rejected. No source values are replaced.

## 4. Duplicate and consistency findings

Exact duplicate participation: **0 rows**,
with **0 excess copies**. Potential fixture
duplicates: **0 groups**,
**0 rows**, and
**0 excess records**. Conflicting valid-score
duplicates: **0 groups** /
**0 rows**.

Fixture keys use season, worksheet league, parsed date, and exact home/away team
identifiers. **0 rows** with missing or
unparseable keys are not grouped; they remain in completeness diagnostics.
Conflicts compare valid score pairs; missing or invalid scores are not treated as
confirmed score disagreements. Example Excel row pointers appear in
`duplicate_report.csv`; complete issue row pointers are local in
`data/processed/audit_diagnostics.json` (Git-ignored). No match rows are exported.
Self-fixtures: **0**. Teams appearing more than once on
the same date: **0 team-date flags**,
which may overlap duplicate rows and require investigation.

## 5. Date validation findings

Valid date records: **48,827**. Invalid nonmissing dates:
**0**. Missing or invalid dates combined:
**0**. Dates outside the broad July 1–June 30
season screen: **0**. Dates after the reference
date: **0**. Backward steps in worksheet row
order: **2**.

| season | league | backwards_date_steps | backwards_example_excel_rows |
| --- | --- | --- | --- |
| 2021/22 | T1 | 1 | [261] |
| 2024/25 | B1 | 1 | [5] |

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
**30 team-season rows** have relative count flags. A count is flagged
outside the within-sheet 1.5-IQR fences or below 75% / above 125% of the sheet's
median. These are screening heuristics, especially tentative in ongoing seasons
and competitions with split phases, unbalanced schedules, or format changes.
There are **9 flags in completed seasons** and
**21 in ongoing 2026/27**. Completed-season examples:

| season | league | team | matches_played | median_matches |
| --- | --- | --- | --- | --- |
| 2020/21 | EC | Dover Athletic | 15 | 43.0 |
| 2024/25 | B1 | Beerschot VA | 36 | 40.0 |
| 2024/25 | B1 | Kortrijk | 36 | 40.0 |
| 2024/25 | B1 | St Truiden | 36 | 40.0 |
| 2024/25 | B1 | Cercle Brugge | 36 | 40.0 |
| 2025/26 | B1 | Waregem | 36 | 40.0 |
| 2025/26 | B1 | Cercle Brugge | 36 | 40.0 |
| 2025/26 | B1 | Dender | 35 | 40.0 |
| 2025/26 | B1 | RAAL La Louviere | 35 | 40.0 |

| league | min_teams | max_teams | min_team_matches | max_team_matches |
| --- | --- | --- | --- | --- |
| B1 | 16 | 18 | 11 | 41 |
| D1 | 18 | 18 | 9 | 34 |
| D2 | 18 | 18 | 11 | 34 |
| E0 | 20 | 20 | 10 | 38 |
| E1 | 24 | 24 | 15 | 46 |
| E2 | 24 | 24 | 12 | 46 |
| E3 | 24 | 24 | 12 | 46 |
| EC | 23 | 24 | 14 | 46 |
| F1 | 18 | 20 | 10 | 38 |
| F2 | 18 | 20 | 12 | 38 |
| G1 | 14 | 14 | 9 | 36 |
| I1 | 20 | 20 | 11 | 38 |
| I2 | 20 | 20 | 11 | 38 |
| N1 | 18 | 18 | 12 | 34 |
| P1 | 18 | 18 | 10 | 34 |
| SC0 | 12 | 12 | 12 | 38 |
| SC1 | 10 | 10 | 13 | 36 |
| SC2 | 10 | 10 | 13 | 36 |
| SC3 | 10 | 10 | 13 | 36 |
| SP1 | 20 | 20 | 11 | 38 |
| SP2 | 22 | 22 | 12 | 42 |
| T1 | 18 | 21 | 11 | 40 |

Potential name pairs: **2 directional team-name entries**.
A temporary Unicode/case/punctuation-insensitive comparison key or string similarity
at least 0.88 flags candidates across seasons within each competition. This is
not proof of identity, nor a comprehensive entity-resolution procedure; promotion,
relegation, club changes, and distinct similarly named teams must be considered.
No identifiers were changed or merged.

| league | team | naming_candidates |
| --- | --- | --- |
| I2 | Reggiana | ["Reggina"] |
| I2 | Reggina | ["Reggiana"] |

| league | name_a | name_b | seasons_together |
| --- | --- | --- | --- |
| I2 | Reggiana | Reggina | 2020/21 |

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

| field | present_sheets | missing | records | missing_pct |
| --- | --- | --- | --- | --- |
| AvgA | 154 | 49 | 48827 | 0.1 |
| AvgCA | 154 | 30 | 48827 | 0.061 |
| AvgCD | 154 | 30 | 48827 | 0.061 |
| AvgCH | 154 | 30 | 48827 | 0.061 |
| AvgD | 154 | 49 | 48827 | 0.1 |
| AvgH | 154 | 49 | 48827 | 0.1 |
| B365A | 154 | 131 | 48827 | 0.268 |
| B365CA | 154 | 55 | 48827 | 0.113 |
| B365CD | 154 | 55 | 48827 | 0.113 |
| B365CH | 154 | 55 | 48827 | 0.113 |
| B365D | 154 | 131 | 48827 | 0.268 |
| B365H | 154 | 131 | 48827 | 0.268 |
| MaxA | 154 | 49 | 48827 | 0.1 |
| MaxCA | 154 | 30 | 48827 | 0.061 |
| MaxCD | 154 | 30 | 48827 | 0.061 |
| MaxCH | 154 | 30 | 48827 | 0.061 |
| MaxD | 154 | 49 | 48827 | 0.1 |
| MaxH | 154 | 49 | 48827 | 0.1 |
| PSA | 132 | 7255 | 48827 | 14.859 |
| PSCA | 132 | 7126 | 48827 | 14.594 |
| PSCD | 132 | 7126 | 48827 | 14.594 |
| PSCH | 132 | 7126 | 48827 | 14.594 |
| PSD | 132 | 7255 | 48827 | 14.859 |
| PSH | 132 | 7255 | 48827 | 14.859 |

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
