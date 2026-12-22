# Study 4 candidate eligibility and period assignment

Status: Task 22 recommendation for researcher review; not a protocol freeze. Selection rules were fixed before scoring-profile calculations. No scoring characteristic or model result is used to include or exclude a competition.

## Eligibility criteria

A candidate must have (1) identifiable senior domestic top-flight competition rows and traceable provider IDs/provenance; (2) chronological cycle labels mapped to the competition calendar; (3) a contiguous four-, five- or six-cycle window ending at the latest fully completed cycle represented by a reliable result source; (4) regular-season league results only, with cups, championship playoffs, relegation ties and unplayed schedules removed; (5) regulation-time match scores for every retained row, without administrative awards treated as played goals; (6) an expected fixture count supported by team count and the documented cycle format; and (7) schedule connectivity and no unresolved duplicate fixture identities. A known administrative slot may be excluded if the schedule is otherwise accounted for and the excluded result is recorded. A source's row count alone does not establish completion.

Minimum four complete cycles is a descriptive eligibility floor, not a predictive-sample threshold. Six, five and four cycles are assessed independently. Preference goes to a latest contiguous window whose regular format is stable. A material team-count, round-robin, or stage change is reported and may make a window sensitivity-only. COVID-shortened or special-format cycles do not silently count as comparable regular seasons. Study 3's 800 development / 150 validation / 150 test match counts are diagnostic flags only; no automatic exclusion follows from them.

The operational period split is chronological and cycle-based: with six cycles, four development plus one validation plus one test; with five, three development plus one validation plus one test; with four, two development plus one validation plus one test. No test-period scoring profile is calculated. Test rows remain in the candidate file for possible later approved evaluation.

## Recommended cohort

**Primary recommendation (five cycles):** Spain Liga F, 2021/22–2025/26 (development 2021/22–2023/24; validation 2024/25; test 2025/26; 720/240/240 retained matches), and England WSL, 2020/21–2024/25 (development 2020/21–2022/23; validation 2023/24; test 2024/25; 395/132/132). One 0–0 WSL fixture in 2020/21 is explicitly reported as awarded and removed from the played-results sample; the cycle's 132 scheduled slots remain accounted for.

**Supplementary four-cycle recommendation:** Sweden Damallsvenskan, 2022–2025 (364/182/182); USA NWSL, 2021–2024 (252/132/182); Brazil Brasileirão Feminino A1, 2019–2022 (240/120/120). The first two use distinct, traceable providers from their source-audit counterparts and have overlapping source checks; Brazil has complete-looking 16-team, 120-match single round-robin regular phases plus separately excluded knockout rounds. These shorter histories should be reported separately from the primary cohort.

The source snapshots stop before several more recent completed competitions: EWF has no 2025/26 WSL rows; nwslR has no 2025 NWSL results; HF has only 77/182 Damallsvenskan scores for the officially completed 2026 season. The recommended windows therefore end at the latest fully scored source cycle (WSL 2024/25, NWSL 2024, Damallsvenskan 2025), while Liga F includes the completed 2025/26 cycle. These are source-availability windows, not claims that the three leagues stopped playing. These are recommendations, not final selections. All five candidates fall below at least one Study 3 800/150/150 volume diagnostic (Spain's development is 720; WSL's is 395; four-cycle development samples are 364, 252 and 240, with WSL/NWSL validation or test below 150). Review predictive feasibility and scope in Task 23.

## Other configurations and exclusions

| Competition | 6-cycle assessment | 5-cycle assessment | 4-cycle assessment | Decision reason |
|---|---|---|---|---|
| Spain — Liga F | Available labels 2020/21–25/26, but 2020/21 has 18 teams/306 matches versus 12 teams/240 thereafter; sensitivity only | Latest stable-format window 2021/22–25/26; recommend primary | Latest four stable seasons also eligible | Primary five-cycle configuration selected on provenance, calendar and stable format, before profiles |
| England — WSL | Not available: 2019/20 is COVID-shortened (87/132 scored) | 2020/21–24/25; recommend primary | 2021/22–24/25 also eligible | Exact season IDs; one awarded 2020/21 record excluded; independent StatsBomb comparison for 2023/24 |
| Sweden — Damallsvenskan | 2020–25 includes 12-team then 14-team format | 2021–25 crosses the same format transition | 2022–25 all 14-team seasons; recommend supplementary | Exclude 2023–25 two-leg promotion/relegation ties; HF ids and score coverage preserved |
| USA — NWSL | Not available: 2020 Challenge Cup/Fall Series breaks ordinary season continuity | Not available under a contiguous regular-season rule | 2021–24; recommend supplementary | Source IDs, stage labels and expected counts retained; exclude Challenge Cup, playoffs and 2020 special formats |
| Brazil — Brasileirão Feminino A1 | No six-cycle source history | No five-cycle source history | 2019–22; recommend supplementary | 16-team single round-robin regular stage, 120 per season; knockout matches excluded |
| Germany — Frauen-Bundesliga | 2017–22 is six fully scored labels, but later 2022/23 archive data are incomplete; not the latest complete sequence | Same blocker | Same blocker | StatsBomb provides 2023/24 only; no contiguous latest four-cycle sequence |
| France — Première Ligue | Not available | Not available | Not available | COVID season 2020 has 96/132 scores; latest 2023 archive has only 30/132 |
| Italy — Serie A Femminile | Not available | Not available | Not available | COVID 2020 has 95/132; latest 2023 has 35/90 and format change; StatsBomb only 2023/24 |
| Norway — Toppserien | Not available | Not available | Not available | Latest source history is 2017–22; split-stage format starts 2022; only two later 10-team regular cycles are fully scored |
| Australia — A-League Women | Not available | Not available | Four labels 2019–22, but not recommended | 2019–21 are nine-team schedules and 2022 is an unbalanced 10-team schedule; only 54/54, 54/54, 54/54, 70/70 regular rows. 2023 is 99 unscored fixtures; weak independent reconciliation and low volume |
| Japan — WE League | Not available | Not available | Not available | One source label (2022), 5/110 scored; no usable completed four-cycle history |
| Netherlands — Eredivisie Vrouwen | Not available | Not available | Not available | Latest 2023 label has 24/110 scores; 2020 interrupted and stage format changes |
| Denmark — Kvindeligaen | Not available | Not available | Not available | 2022 has 83/86 scored; 2023 has 36/56 and split-stage changes |
| Switzerland — Women's Super League | Not available | Not available | Not available | Two labels only; latest has 30/90 scores |
| Portugal, Finland, Iceland, Scotland | Not assessed | Not assessed | Not assessed | No first-tier rows in the acquired archive; excluded for insufficient data, not global unavailability |

## Reconciliation and integrity

One provider is chosen per included competition. Overlapping records are compared, never appended as duplicate fixtures. Existing Task 21 StatsBomb comparisons report 240/240 Liga F, 132/132 WSL and 137/137 NWSL matches/scores against the selected source after documented date convention handling. HF and worldfootballR Damallsvenskan overlap is summarized separately; the HF snapshot is preferred because it has stable provider league/team/match IDs and 2022–25 full score coverage. NWSL uses nwslR's provider team IDs and 2021–24 regular-season rows; the 2023 StatsBomb comparison is supplemental. WSL uses EWF's stable match and club IDs. Brazil uses the pinned FBref-derived archive, keeping provider match URLs and round names.

The [candidate file](../data/processed/womens_matches_candidates.csv) includes one selected provider's retained 90-minute scores, provider/source IDs, raw and normalized cycles, stage, period and selection rationale. The audit tables record source comparison, per-cycle fixture expectations, retained counts, team identities, roster changes and connected-component counts. Provider teams are not merged across differently named source systems. Alias changes, legal continuity, and actual 90-minute evidence remain human-review items where noted.

No profile for validation or test outcomes was calculated. No model was fit and no protocol was frozen. Researcher approval is required before Task 23 uses these recommendations.
