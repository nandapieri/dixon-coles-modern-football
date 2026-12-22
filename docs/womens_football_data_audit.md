# Women's football data availability and quality audit

**Study 4, Task 21 · audit date 2026-12-22**

## Scope and method

This is an availability and data-quality audit only. No models were fitted and no competition has been selected. The audit reuses Study 3's source discipline: provider-level staging, retained source identifiers, no silent source coalescing, explicit duplicate and missingness diagnostics, and separate source-reported vs independently verified completeness. The local international HF snapshots are the only broad match-level data inputs currently present. The requested candidate competition list was checked against that source catalogue and the external public-source paths in [the source register](womens_football_data_sources.md).

The audit date is 2026-12-22. “Complete cycle” means a competition's full regular season has ended by that date; it does not imply complete source capture or independent fixture verification. The HF cycle field is currently a provisional calendar-year grouping and must not be read as an official season label. Six most recent cycles are preferred, but historical rows are retained. Playoffs, finals, promotion/relegation and administrative decisions require separate disposition.

## Staging and tables

`data/processed/womens_matches_staging.csv` is source-level candidate staging. It carries source, reported competition, provisional calendar-year cycle, provider match identifier, date, home/away names, goals, provider status and league ID. It does not merge sources or make final competition/cycle assignments. The generated `source_cycle_quality.csv` counts invalid dates, missing/invalid scores, missing teams, self-fixtures, duplicate keys and rows dated after the audit date. `provider_league_catalogue.csv` contains the two domestic women's league entries confirmed in the local snapshot; `source_manifest.csv` records the Study 3 HF snapshot revision, retrieval date, URL and hashes.

The code currently uses a provisional calendar-year cycle for HF rows. This is a grouping aid only, not a calendar determination. Replace it with documented competition-specific cycle boundaries after cross-checking official calendars. The source-reported counts do not measure independently verified fixture completeness.

## Initial availability findings

| Competition | Candidate data found | Complete cycles established by this audit | Match counts |
|---|---|---|---|
| Competition | HF source rows observed | Cycle evidence | Completeness status |
|---|---:|---|---|
| Spain — Liga F / provider `Primera División Femenina` | 2,578 rows dated through 2026 (plus 128 future scheduled rows in provider cycle 2027) | Provisional 2020–25 rows: 240, 313, 223, 235, 245, 251. | Source reports broad coverage, but cycle convention and 2020 disruptions need reconciliation; none independently fixture-verified. |
| England — WSL | No confirmed HF league entry | EWF database provides a separate broad historical match archive; it was not downloaded into staging here. | Candidate source only; retrieve and audit before counting cycles. |
| France — Première Ligue | No confirmed HF league entry | — | Candidate official archive path only. |
| Germany — Frauen-Bundesliga | No confirmed HF league entry | StatsBomb provides a separate 2023/24 event-data check path. | One-cycle source path, not staged here. |
| Italy — Serie A Femminile | No confirmed HF league entry | StatsBomb provides a separate 2023/24 event-data check path. | One-cycle source path, not staged here. |
| USA — NWSL | No confirmed HF league entry | nwslR and StatsBomb 2023 are separate discovery paths. | Not staged here. |
| Brazil — Brasileirão Feminino | No confirmed HF league entry | Official CBF archive is a discovery path. | Not staged here. |
| Sweden — Damallsvenskan | 1,180 rows, 2020–26 | Calendar-year row counts: 132, 132, 182, 184, 184, 184 for 2020–25. | Six observed seasons; schedule completeness not independently verified. 2026 has only 77 scored of 182 rows. |
| Norway — Toppserien | No confirmed HF league entry | — | Not staged here. |
| Australia — A-League Women | No confirmed HF league entry | — | Not staged here. |
| Japan — WE League | No confirmed HF league entry | League began in 2021. | Fewer than six completed cycles possible by the audit date. |

Totals and per-cycle quality counts are in `source_cycle_quality.csv`. HF rows are provider-reported and may include schedules, so observed row counts are not complete played-match counts. The six-year figures above are discovery windows, not declared complete cycles.

## Quality risks and unresolved blockers

1. The local HF snapshot contains only two confirmed domestic women's league catalogue entries among the requested eleven. Several other leagues are absent or not identifiable as women's competitions in its catalogue.
2. The HF source combines providers and has no independent completeness guarantee. Generic names such as “Super League” are ambiguous; this audit deliberately excludes them unless a women-specific competition identity is confirmed.
3. EWF is unusually promising for England but is a mutable repository and uses its own tier and team identity conventions. Pin commit/checksum and reconcile match-by-match before use.
4. StatsBomb supplies event-rich but narrow single-cycle coverage, not six-cycle results history. It can act as a separate score check for only the announced competitions/cycles.
5. Administrative results, abandoned matches, extra-time/penalty outcomes, postponed fixtures, neutral venues and rescheduled dates can make a reported score unsuitable as a 90-minute league result.
6. Team renames, reserve sides and similarly named men's/women's teams require source IDs and conservative identity mapping. Name similarity alone cannot establish identity.
7. Official schedule archives are needed to distinguish completeness asserted by a source from independently verified fixture completeness. No comprehensive fixture-by-fixture verification has been completed.

## Preliminary feasibility and period planning

The availability of both the EWF archive and multiple independent or event-data sources makes England the most immediately feasible discovery case. NWSL also has multiple source paths and recent season data, though calendar and playoff structure require care. Spain, Germany and Italy have at least one well-documented StatsBomb cycle plus candidate broad-feed data. The remaining candidates depend more heavily on verifying HF league mappings and official result archives. This is a feasibility observation, not a competition selection.

For a future chronological evaluation, development could use older complete cycles, validation the next complete cycle(s), and test the most recent complete cycle(s), with each competition's own cycle ordering. No assignments are frozen here. Incomplete 2026 cycles must remain visible as incomplete, and pre-inception WE League history cannot be manufactured to meet a six-cycle preference.

## Reproducibility

Run `python -m scripts.womens_audit` in the repository's Python 3.12 environment. Focused test: `pytest -q tests/test_womens_audit.py`. Audit build uses only local Study 3 HF snapshots and writes only the Task 21 staging and tables. Source discovery and rights notes are in [womens_football_data_sources.md](womens_football_data_sources.md).
