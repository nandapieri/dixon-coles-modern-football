# Study 4 research protocol — candidate

**Status:** frozen v1.0.0 after researcher approval. Snapshot: 22 December 2026. This protocol carries forward Study 3 protocol 1.0.0, its registered model code/settings, expanding chronological fitting, decay selection, prediction validation, failure handling and inference conventions. Study 4-specific settings and the eight Task 22B windows are in [`study4_protocol.json`](../config/study4_protocol.json); frozen inputs are pinned in the [manifest](../results/tables/study4_protocol/frozen_data_manifest.csv).

## Questions and cohort

1. Does the Dixon–Coles correction improve women's-football forecasts?
2. Does temporal weighting add predictive benefit beyond Dixon–Coles?
3. How do observed women's results compare with previously reported men's results?

The candidate primary cohort is Liga F, WSL, Damallsvenskan, NWSL, Brasileirão Feminino A1, Frauen-Bundesliga, Toppserien and A-League Women. Use only the revised Task 22B candidate rows and splits. Each competition's development, validation and test cycles and match counts are listed below. No competition is selected or excluded based on scoring or forecast performance.

| Competition | Development cycles (matches) | Validation (matches) | Test (matches) | Total |
|---|---:|---:|---:|---:|
| Spain — Liga F | 2020/21–2023/24 (1,026) | 2024/25 (240) | 2025/26 (240) | 1,506 |
| England — WSL | 2020/21–2022/23 (395) | 2023/24 (132) | 2024/25 (132) | 659 |
| Sweden — Damallsvenskan | 2020–2023 (628) | 2024 (182) | 2025 (182) | 992 |
| USA — NWSL | 2021–2022 (252) | 2023 (132) | 2024 (182) | 566 |
| Brazil — Brasileirão Feminino A1 | 2019–2020 (240) | 2021 (120) | 2022 (120) | 480 |
| Germany — Frauen-Bundesliga | 2017–2020 (528) | 2021 (132) | 2022 (132) | 792 |
| Norway — Toppserien | 2017–2020 (486) | 2021 (90) | 2022 (90) | 666 |
| Australia — A-League Women | 2019–2020 (108) | 2021 (54) | 2022 (70) | 232 |
| **Total** | **3,663** | **1,082** | **1,148** | **5,893** |

Use the actual domestic cycle labels in metadata. Exclude cups, finals/knockouts, promotion ties and distinct post-regular split stages. Retain the WSL 2020/21 awarded slot in the audit denominator but not as a played-score candidate. The Brazilian 2020 COVID-disrupted calendar, Liga F and Damallsvenskan team-count changes, Norway's 2020 team-count change and 2022 split phase, and Australia's unbalanced opponent schedule are predeclared contextual flags.

## Forecast design

Use the three Study 3 models unchanged: independent Poisson, unweighted Dixon–Coles, and weighted Dixon–Coles. Preserve penaltyblog 1.13.1 model classes, parameter constraints, optimizer, score grid, prediction normalization and error statuses. Fit separately per competition and forecast date. Training is expanding and uses eligible earlier results only; score all fixtures on a date before adding that date's outcomes. Apply temporal weights `exp(-xi * age_days)`, with Study 3 grid `0, 0.0009, 0.0018, 0.0036, 0.005, 0.007`. Select xi within each competition on validation log loss over the identical successful validation fixture intersection for all eight DC configurations; break exact ties toward smaller xi. Freeze xi before test evaluation. Preserve failed forecasts and reasons, do not impute or retry, and keep unavailable fixtures in coverage denominators.

Comparison A is Poisson versus Dixon–Coles; B is unweighted versus validation-selected weighted Dixon–Coles. Log loss is primary; ranked probability score is secondary. Report pairwise samples for each comparison and the three-model common sample as the secondary robustness sample. Do not compare losses over different fixture IDs.

Use Study 3 pooled match-weighted paired gains and equal-competition estimates, bootstrap intervals and centered tests, permutation conventions, and Holm correction families. Reuse its exact metric definitions, probability checks and two-sided alpha .05. Competition-feature/gain correlations are exploratory only (eight units); avoid gender-population or causal interpretations. Feature definitions must match Study 3 and use development plus validation matches only; never use test outcomes in feature construction.

## Men's comparison

First give a descriptive comparison with archived results for the 30 men's competitions, labeling differences in evaluation period, historical depth, competition volume, coverage and cohort composition. Do not pool men's and women's estimates as if matched. Separately assess whether matched comparisons are feasible from existing data. Any Task 25 evaluation should predefine comparable competition analogues, equivalent calendar windows and history depth, apply common implementation/grid/split rules where possible, and report unmatched periods or samples. This comparison cannot identify a causal gender effect.

## Sensitivities

Prioritize exclusion of four-cycle NWSL, Brazil and Australia; an additional A-League Women exclusion; leave-one-competition-out; pairwise versus three-model common samples; coverage/missingness; 1-, 2- and 4-week temporal bootstrap blocks; and flagged format/COVID contexts. Do not run these during protocol preparation.

## Final integrity dispositions

Competition-specific canonical IDs are attached to every home and away side. Provider team IDs are used where the source supplies them; provider-ID absence in worldfootballR is handled with the reviewed alias table and competition-scoped canonical names. The map records the Germany FFC Frankfurt/Eintracht Frankfurt transition, USV Jena/Carl-Zeiss Jena continuity, Norway Trondheims-Ørn/Rosenborg rename, Australian abbreviations and Brazilian display-name aliases. NWSL source ID 17 is resolved as Bay FC from the season's source fixture records; the older nwslR team catalogue predates that expansion.

Status acceptance is source-semantic, not silent imputation. HF reports `FT`; EWF rows are scored match-result records and retain their notes; nwslR and worldfootballR are result tables whose schemas do not carry a separate event-status field. Rows without explicit status are accepted only with a nonnegative regulation score, source fixture key, assigned regular stage, cycle-specific expected-count/workload evidence and a connected schedule. `status_basis` is carried per match. This does not independently prove every official calendar fixture.

The two Freiburg–FF USV Jena records match the researcher-supplied DFB evidence: 20 October 2019, 4–0, and 7 June 2020, 6–0. Both correctly retain Freiburg as home side. The DFB season report confirms a home-rights exchange. Sources: [DFB team/season records](https://datencenter.dfb.de/competitions/google-pixel-frauen-bundesliga/seasons/2019-20/teams/sc-freiburg-1640) and [2019/20 season report](https://www.dfb.de/fileadmin/_dfbdam/234535-Saisonreport_Frauen_FLYERALARM-BULI_2020_RZ.pdf).

The candidate dataset now has canonical-ID and status-basis columns; no fixtures were added or removed. It remains 5,893 rows (3,663 development, 1,082 validation, 1,148 test). Structural validation confirms unique fixture keys, no self-fixtures, connected cycle graphs, expected counts, stage/cycle assignments and chronological non-overlap. WSL's one administrative/awarded slot remains excluded from played-score candidates. The freeze does not claim independent official verification of all competition calendars, and worldfootballR team identity mappings remain source-name based where provider IDs are unavailable.

This protocol freeze authorizes the frozen design only; it does not authorize or perform model fitting in this task.
