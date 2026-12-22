# Study 4 protocol freeze v1.0.0

**Freeze date:** 22 December 2026. **Status:** frozen after researcher approval of the methodological design and the final integrity dispositions in Task 23. The eight competition windows, chronological splits, model protocol, metrics, inference, comparisons and sensitivity set are recorded in [`study4_protocol.json`](../config/study4_protocol.json).

## Integrity findings

- 5,893 scored regular-stage candidate fixtures: 3,663 development, 1,082 validation and 1,148 test.
- All fixture keys are unique; no self-fixtures; all 41 competition-cycle graphs are connected; configured cycle labels and counts match the Task 22B period table; date ranges are chronologically non-overlapping.
- Every team side has a competition-specific canonical ID. The accompanying [identity map](../results/tables/study4_protocol/canonical_team_identity_map.csv) uses provider IDs for HF, EWF and nwslR and reviewed competition-scoped canonical names for worldfootballR. It records aliases and transitions, including FFC Frankfurt/Eintracht Frankfurt, USV Jena/Carl-Zeiss Jena, Trondheims-Ørn/Rosenborg, Australian abbreviations and Brazilian display-name variants. NWSL source team ID 17 is Bay FC in 2024; the old team catalogue ends before that expansion.
- DFB records corroborate both Freiburg–FF USV Jena candidate rows: 2019-10-20, 4–0, and 2020-06-07, 6–0. Both list Freiburg at home. The 2019/20 DFB season report documents the home-rights exchange. See [DFB team/season records](https://datencenter.dfb.de/competitions/google-pixel-frauen-bundesliga/seasons/2019-20/teams/sc-freiburg-1640) and the [DFB season report](https://www.dfb.de/fileadmin/_dfbdam/234535-Saisonreport_Frauen_FLYERALARM-BULI_2020_RZ.pdf).
- HF's explicit FT, EWF's scored result records and score-bearing nwslR/worldfootballR result tables support acceptance of completed scored results. Where a source has no separate status field, status is accepted only with a nonnegative score plus source fixture identity, regular-stage/cycle assignment and schedule count/workload/connectivity evidence. Per-row status basis is retained in the frozen candidates.

## Limits

This is not independent official fixture verification for all leagues. In particular, worldfootballR lacks provider team IDs; its canonical names are reviewed aliases, not external registry identifiers. Some source schemas have no event-status field. Structural completeness evidence and source semantics support the candidate snapshot but do not prove every official calendar slot. The WSL awarded 2020/21 slot is documented and excluded from played-score candidates. The 2020 Brazilian cycle was COVID-disrupted; format changes and unbalanced schedules remain cohort context flags.

The protocol freeze does not include model fitting, test-period analysis, or approval of any results. The [frozen manifest](../results/tables/study4_protocol/frozen_data_manifest.csv) pins protocol, data, identity map, relevant Task 22B audit tables, documentation and validator/test code by SHA-256 and byte size.
