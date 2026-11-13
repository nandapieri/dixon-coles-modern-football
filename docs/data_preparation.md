# Data Preparation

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

| season | E0 | SP1 | D1 | I1 | F1 | total |
| --- | --- | --- | --- | --- | --- | --- |
| 2020/21 | 380 | 380 | 306 | 380 | 380 | 1826 |
| 2021/22 | 380 | 380 | 306 | 380 | 380 | 1826 |
| 2022/23 | 380 | 380 | 306 | 380 | 380 | 1826 |
| 2023/24 | 380 | 380 | 306 | 380 | 306 | 1752 |
| 2024/25 | 380 | 380 | 306 | 380 | 306 | 1752 |
| 2025/26 | 380 | 380 | 306 | 380 | 306 | 1752 |
| 2026/27 | 100 | 119 | 81 | 110 | 90 | 500 |

| file | records | earliest_date | latest_date |
| --- | --- | --- | --- |
| data/processed/matches_all.csv | 10734 | 2020-08-21 | 2026-05-24 |
| data/processed/matches_development.csv | 7230 | 2020-08-21 | 2024-06-02 |
| data/processed/matches_validation.csv | 1752 | 2024-08-15 | 2025-05-25 |
| data/processed/matches_test.csv | 1752 | 2025-08-15 | 2026-05-24 |
| data/processed/matches_ongoing_2026_27.csv | 500 | 2026-08-15 | 2026-11-08 |

`matches_all.csv` intentionally overlaps its development/validation/test subsets.
Those three subsets are mutually disjoint by source identifiers and fixture keys,
and have strictly separated calendar-date ranges. Their union equals
`matches_all.csv`. Ongoing 2026/27 is separate from all of them.

## Exclusions

Across the selected league-seasons: **11,234 input
records**, **11,234 retained**, and
**0 excluded**. Reason counts may overlap for
one rejected record; `excluded_records` counts distinct rows.

| season | input_records | retained_records | excluded_records | missing_required_fields | invalid_date | invalid_goals | invalid_result_code | inconsistent_result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020/21 | 1826 | 1826 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2021/22 | 1826 | 1826 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2022/23 | 1826 | 1826 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2023/24 | 1752 | 1752 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2024/25 | 1752 | 1752 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2025/26 | 1752 | 1752 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026/27 | 500 | 500 | 0 | 0 | 0 | 0 | 0 | 0 |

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
