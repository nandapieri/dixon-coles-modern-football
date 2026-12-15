# Task 14B · International data audit and handover

**15 December 2026 · The preferred range is feasible for further assessment at its lower bound.** Twelve previously unexamined competitions pass six-cycle structural checks. Ten also pass the proposed fixture-volume screen. No six-cycle panel has yet been independently verified fixture by fixture. The evidence does not establish a final sample of 12–20.

## Decision for Task 15

Recommend Brazil A and B, Chile, Japan J1 and J2, Liga MX, Saudi Arabia, Thailand, Algeria and Morocco for first review. Keep UAE and Qatar alongside them as smaller structurally complete candidates. Retain the screened periods below without pooling the two divisions in either country. Prioritise refreshed MLS, Korean and A-League records for geographic breadth if their outstanding conditions can be resolved. Do not admit any held competition as a primary test. Argentina remains `previously_examined` under the [scope decision](research_scope_decision.md).

Proposed minimums for discussion are six consecutive completed cycles with 100% of expected fixture slots accounted for, four development cycles with at least 800 usable matches in total, then 150 in validation and 150 in testing. Account for an abandoned slot separately from a usable result. These round numbers flag thin samples relative to a 16-team double round robin of 240 games. They are not power calculations. Qatar has 528/132/132 and UAE 728/182/182. Apply no final exclusion or threshold until Task 16. The [Study 2 protocol](study_2_inference_protocol.md) treats competitions as the units of comparison. Extra rows cannot replace additional competitions, and national divisions may share clubs and institutional conditions.

## Inventory

The audit covers 30 competitions, including 24 added to Task 14. Four verified downloadable providers supplied nine match datasets, including the six unchanged original CSVs, plus two lookup files. The [manifest](../results/tables/international_data_audit/download_manifest.csv) gives file-level provenance. [Source notes](international_data_sources.md) explain the restricted local archives, coverage and recovery instructions.

| New candidates by region | A | B | C | Total |
|---|---:|---:|---:|---:|
| South America | 3 | 3 | 2 | 8 |
| North and Central America | 1 | 3 | 0 | 4 |
| Asia | 6 | 4 | 0 | 10 |
| Africa | 2 | 3 | 0 | 5 |
| Oceania | 0 | 1 | 1 | 2 |
| Total new | 12 | 14 | 3 | 29 |

Argentina adds one B, making 15 conditional candidates overall. D means availability unverified. No competition is D because even the three unsuitable feeds yielded identifiable rows. A means eligible for further assessment. B means conditional on unresolved coverage, calendar, stage or identity decisions. C means the available history cannot support the intended full cycles.

![Geographical distribution](../results/figures/international_data_audit/geography.png)

### Competition-level planning counts

The twelve A windows contain 13,835 development, 3,406 validation and 3,406 test candidates, or 20,647 across the three periods. **Only A rows have a provisional primary test.** For B and C, the last two columns describe the proposed audit target and observed candidate count while on hold. Missing cycles do not count as zero-match seasons. New Zealand has only 2022 and 2023 in the development column. All counts exclude quarantined rows and supplementary sources. Counts on hold can include unresolved stages.

| Competition | Grade | Development | n | Validation | n | Test or held target | n |
|---|:---:|---|---:|---|---:|---|---:|
| Algeria Ligue 1 | A | 2020/21–2023/24 | 1166 | 2024/25 | 240 | 2025/26 | 240 |
| Brazil Série A | A | 2021–2024 | 1520 | 2025 | 380 | 2026 | 380 |
| Brazil Série B | A | 2020–2023 | 1520 | 2024 | 380 | 2025 | 380 |
| Chile Primera División | A | 2020–2023 | 1058 | 2024 | 240 | 2025 | 240 |
| Japan J2 | A | 2020–2023 | 1848 | 2024 | 380 | 2025 | 380 |
| Japan J1 | A | 2020–2023 | 1298 | 2024 | 380 | 2025 | 380 |
| Morocco Botola Pro | A | 2019/20–2022/23 | 960 | 2023/24 | 240 | 2024/25 | 240 |
| Mexico Liga MX | A | 2020/21–2023/24 | 1223 | 2024/25 | 306 | 2025/26 | 306 |
| Qatar Stars League | A | 2020/21–2023/24 | 528 | 2024/25 | 132 | 2025/26 | 132 |
| Saudi Pro League | A | 2020/21–2023/24 | 1026 | 2024/25 | 306 | 2025/26 | 306 |
| Thai League 1 | A | 2020/21–2023/24 | 960 | 2024/25 | 240 | 2025/26 | 240 |
| UAE Pro League | A | 2020/21–2023/24 | 728 | 2024/25 | 182 | 2025/26 | 182 |
| Argentina · previously examined | B | 2021–2024 | 2216 | 2025 | 480 | 2026 | 479 |
| A-League Men | B | 2020/21–2023/24 | 652 | 2024/25 | 176 | 2025/26 | 161 |
| Chinese Super League | B | 2021–2024 | 953 | 2025 | 240 | 2026 | 240 |
| Colombia Primera A | B | 2020–2023 | 1542 | 2024 | 431 | 2025 | 450 |
| Costa Rica Primera División | B | 2020/21–2023/24 | 1041 | 2024/25 | 279 | 2025/26 | 192 |
| Ecuador Serie A | B | 2020–2023 | 966 | 2024 | 242 | 2025 | 311 |
| Egypt Premier League | B | 2020/21–2023/24 | 1221 | 2024/25 | 225 | 2025/26 | 322 |
| Indian Super League | B | 2020/21–2023/24 | 479 | 2024/25 | 162 | 2025/26 | 91 |
| Korea K League 1 | B | 2020–2023 | 846 | 2024 | 228 | 2025 | 228 |
| Korea K League 2 | B | 2020–2023 | 769 | 2024 | 234 | 2025 | 273 |
| Peru Liga 1 | B | 2020–2023 | 1207 | 2024 | 306 | 2025 | 331 |
| South Africa Premiership | B | 2020/21–2023/24 | 980 | 2024/25 | 227 | 2025/26 | 246 |
| Tunisia Ligue 1 | B | 2020/21–2023/24 | 707 | 2024/25 | 240 | 2025/26 | 237 |
| MLS (US and Canada) | B | 2021–2024 | 1921 | 2025 | 510 | 2026 | 510 |
| USL Championship | B | 2020–2023 | 1676 | 2024 | 420 | 2025 | 368 |
| New Zealand National League | C | 2022–2023 | 90 | 2024 | 45 | 2025 | 55 |
| Paraguay Primera División | C | 2020–2023 | 486 | 2024 | 132 | 2025 | 132 |
| Uruguay Primera División | C | 2020–2023 | 594 | 2024 | 177 | 2025 | 176 |

Inspect [cycle spans and counts](../results/tables/international_data_audit/competitive_cycle_coverage.csv), [assignments](../results/tables/international_data_audit/provisional_assignments.csv), [eligibility](../results/tables/international_data_audit/candidate_eligibility.csv) and [competition formats](international_competition_formats.md) together. The latest annual data often stop in July 2026. A closed competition can still have an incomplete source. Prefer 2020–25 where 2026 is incomplete, 2020/21–2025/26 for comparable cross-year schedules and 2019/20–2024/25 for Morocco. The [earlier audit](study3_calendar.md) retains alternative windows. Absolute calendar differences, interrupted seasons, unequal regional representation and correlated divisions limit comparability.

## Data quality findings

* The [local staging CSV](../data/processed/international_matches_staging.csv) preserves 184,616 source records. Of these, 181,088 carry a reported result status, including overlapping copies and extra-time outcomes. The count is not a unique fixture total. There are 129,141 primary-source rows before screening. Across all providers 45,609 rows are screened, 77,491 require review and 61,516 are quarantined. Primary sources have 84,096 non-quarantined historical rows including review cases.
* HF contains 37,021 rows without an upstream fixture ID among the selected league IDs. Examples include Norwegian names attached to K League 1 and Polish clubs attached to Colombia. Quarantine the unlinked rows. An upstream ID alone does not certify membership. Reconcile rosters and club aliases before modelling. See [identity candidates](../results/tables/international_data_audit/team_identity_mapping.csv).
* The [issue register](../results/tables/international_data_audit/data_quality_issues.csv) flags 7,745 records in repeated within-source fixture keys, 124 simultaneous team appearances, 12 invalid team cases and 45 invalid clocks. Flags overlap. Seven exact-name/date cross-provider discrepancies are listed in [conflicts](../results/tables/international_data_audit/source_conflicts.csv). Some concern extra time or administrative scores. No result was silently replaced.
* The [comparison table](../results/tables/international_data_audit/source_comparisons.csv) reports conservative pair/date joins separately from multiset overlap of dates and scores. Brazil A 2025 has 306 exact KG joins, all agreeing, and 380 date-score overlaps. Brazil B 2024 has only 341 date-score overlaps with OF. Confirm the remaining dates and scores before any final claim. Partial control agreement cannot verify every match. No comparison assumes independence of upstream providers.
* [Stage boundaries](../results/tables/international_data_audit/stage_boundaries.csv) replace positional selection in Mexico and MLS. Neither shows a late unmatched candidate across the reviewed brackets. The [chronology diagnostics](../results/tables/international_data_audit/modelling_feasibility.csv) describe ordered inputs, missing clocks and ties. Preserve simultaneous batches, exclude unavailable results, and review neutral venues and date-only records. End-of-match timestamps are not supplied. Quarterfinals, playoffs and awards must be resolved separately.
* [Required follow-up](../results/tables/international_data_audit/manual_acquisition.csv) lists every competition and an evidence link. First recover missing full rounds, obtain official round and time identifiers, verify 90-minute results and resolve [postponements](../results/tables/international_data_audit/postponements.csv). In particular, keep the 18 December MLS final and the remaining Colombian final outside this snapshot. No automatic refresh is scheduled.

## Reproducibility and boundaries

[Notebook 11B](../notebooks/11b_international_data_audit_expansion.ipynb) reads the audit tables and validates their relationship to staging. [Reusable modules](../scripts/international/) preserve provider values and separate recovery, normalization, diagnostics and graphics. The [five figures](../results/figures/international_data_audit/) cover historical spans, availability, regions, eligibility and record disposition.

The full regression suite passed 158 tests with six dependency warnings. It includes pre-existing library integration tests. No Study 3 models, forecasts, performance metrics, scoring profiles or statistical inference were produced. All 3,873 pre-audit files under data and results matched their original SHA-256 values, including archived predictions. The environment used Python 3.12 with the locked dependencies in a temporary environment after iCloud offloaded local packages. The original Task 14 code and outputs remain intact.

No analytical sample or sensitivity design is fixed. Resolve periods, format treatments, match eligibility and any common calendar sensitivity in Task 16 before fitting. Task 15 has not started.
