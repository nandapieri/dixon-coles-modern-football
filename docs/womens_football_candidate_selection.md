# Study 4 candidate eligibility review — Task 22B

This version supersedes the Task 22 eligibility decisions only. The original Task 22 candidate export and profiles are preserved as `data/processed/womens_matches_candidates_task22_original.csv` and `results/tables/womens_football_scoring_profiles/*_task22_original.csv`; the original selection memo is `womens_football_candidate_selection_task22_original.md`. Task 22B adds no sources and uses no scoring profiles or model performance to decide eligibility.

## Consistent eligibility rule

A window is eligible when it contains at least four consecutive completed competition cycles with (1) explicit senior women’s top-flight identity and traceable source match IDs/provenance; (2) dates and cycle labels that follow the competition calendar; (3) the complete regular-stage schedule count supported by cycle roster/format and exact club workloads or a complete round-robin grid; (4) nonnegative integer full-time scores for all retained regular-stage fixtures; (5) no duplicate or self-fixtures; and (6) one connected fixture graph per cycle. Cups, post-season playoffs, promotion/relegation ties, split groups after a separately reported regular phase, and administrative awards are excluded from played-match candidates and recorded as exclusions. A cycle with a known format transition or unbalanced opponent schedule can qualify if its own stage, fixture count, club workloads, dates and connectivity are complete. These differences are flags for comparability and later sensitivity review, not missing-data findings. A newer incomplete cycle does not invalidate an earlier complete contiguous block.

Source row counts alone are insufficient. Here, completeness is assessed with scored-row counts, dates, cycle-specific roster counts, club workloads, pair repetition where applicable, stage separation and connectivity. Unless a source is cross-checked against a separate fixture list, the result remains a structurally complete source candidate rather than independent official fixture verification.

The chronological split is fixed by eligible cycle count: six cycles use four development, one validation and one test; five use three development, one validation and one test; four use two development, one validation and one test. Volume thresholds from Study 3 remain diagnostic only. Eligibility was assigned before calculating the revised development-only profiles.

## Revised eligible windows and splits

| Competition | Window | Development | Validation | Test | Retained matches (development / validation / test) | Structure note |
|---|---|---|---|---|---:|---|
| Spain — Liga F | 2020/21–2025/26 (6) | 2020/21–2023/24 | 2024/25 | 2025/26 | 1,026 / 240 / 240 | All six are complete double round robins; 2020/21 expands to 18 teams/306 matches, flagged as a format change rather than disqualified. |
| England — WSL | 2020/21–2024/25 (5) | 2020/21–2022/23 | 2023/24 | 2024/25 | 395 / 132 / 132 | Stable 12-team, 132-match double round robin; one 2020/21 awarded score excluded, with the schedule slot retained in the audit. |
| Sweden — Damallsvenskan | 2020–2025 (6) | 2020–2023 | 2024 | 2025 | 628 / 182 / 182 | 2020–21 were 12-team/132-match double round robins; 2022–25 were 14-team/182-match double round robins. Promotion/relegation ties are excluded. |
| USA — NWSL | 2021–2024 (4) | 2021–2022 | 2023 | 2024 | 252 / 132 / 182 | Regular counts 120/132/132/182; all clubs have 24/22/22/26 appearances respectively. Field grows from 10 to 14 teams. |
| Brazil — Brasileirão Feminino A1 | 2019–2022 (4) | 2019–2020 | 2021 | 2022 | 240 / 120 / 120 | Sixteen-team single round robin, 120 regular fixtures per cycle; knockout rounds excluded. 2020 was delayed/interrupted by COVID, but all regular fixtures are scored. |
| Germany — Frauen-Bundesliga | 2017–2022 (6) | 2017–2020 | 2021 | 2022 | 528 / 132 / 132 | Six complete 12-team, 132-match double round robins (season-end labels 2017–22, i.e. 2016/17–2021/22). The incomplete 2022/23 archive cycle does not disqualify this earlier block. |
| Norway — Toppserien | 2017–2022 (6) | 2017–2020 | 2021 | 2022 | 486 / 90 / 90 | Complete calendar-year regular double round robins: 12 teams/132 matches in 2017–19, 10 teams/90 in 2020–22. Exclude promotion ties and 2022 split groups after the 90-match regular stage. |
| Australia — A-League Women | 2019–2022 (4) | 2019–2020 | 2021 | 2022 | 108 / 54 / 70 | Season-end labels 2019–22 (2018/19–2021/22): every listed regular fixture is scored; all clubs play 12 matches in 2019–21 and 14 in 2022. Opponent repetitions are unbalanced (each pair plays once or twice), but every cycle is connected and workload-complete. Finals excluded. |

These eight windows are eligibility candidates, not a final competition selection. A separate [cycle audit](../results/tables/womens_football_scoring_profiles/task22b/candidate_cycle_audit.csv) records actual rows, expected counts, team appearances, pair repetition and graph components. The [period table](../results/tables/womens_football_scoring_profiles/task22b/period_match_counts.csv) records the split denominators. No test-period scoring summary is produced.

## Reconsidered exclusions

| Competition | Latest usable complete run | Decision |
|---|---|---|
| France — Première Ligue | 2021–2022 (2 cycles) | Excluded. 2020 is COVID-incomplete (96/132 scored); 2023 has 30/132 scored. No four-cycle complete run. |
| Italy — Serie A Femminile | 2021–2022 (2 cycles) | Excluded. 2020 is incomplete; the 2022/23 archive has 35/90 scores. StatsBomb 2023/24 covers the following season, so it cannot fill the missing 2022/23 cycle. |
| Netherlands — Eredivisie Vrouwen | 2021–2022 (2 cycles) | Excluded. 2020 was interrupted and 2023 has 24/110 scores. Split/placement stages are separable but do not produce four complete consecutive cycles. |
| Japan — WE League | 2022 (1 partial cycle) | Excluded: 5/110 listed fixtures scored. |
| Denmark — Kvindeligaen | 2020–2021 (2 cycles) | Excluded: later seasons have score gaps and split-stage changes. |
| Switzerland — Women’s Super League | 2022 (1 cycle) | Excluded: 2023 has only 30/90 scores. |
| Portugal, Finland, Iceland, Scotland | None in acquired files | Excluded for lack of acquired top-flight women’s rows, not asserted globally unavailable. |

See the [eligibility decisions table](../results/tables/womens_football_scoring_profiles/task22b/eligibility_decisions.csv) and [six/five/four-cycle assessment](../results/tables/womens_football_scoring_profiles/task22b/configuration_assessment.csv) for the full source-cycle review.

## Longer windows among Task 22 recommendations

- **Liga F:** Expanded the selected latest window from five to six cycles. The complete 2020/21 season used 18 teams/306 matches and the following five used 16 teams/240, but each cycle is a complete double round robin; retain the field change as a comparability flag.
- **WSL:** The latest window remains five cycles because 2019/20 is COVID-shortened. EWF also provides a complete older six-cycle block in 2011–2016 (56 matches each in 2011–15; 72 in 2016, with a field expansion from eight to nine). It ends before the 2017 Spring Series/transition and is not contiguous with the latest window.
- **Damallsvenskan:** Expanded from the Task 22 latest four to six complete seasons, 2020–25. The 12-to-14-team expansion is explicit in the cycle audit.
- **NWSL:** The latest contiguous ordinary seasons remain 2021–24. The 2020 Challenge Cup/Fall Series breaks the recent block. worldfootballR has a seven-cycle 2013–19 historical block with scored regular results and uniform club workloads, but opponent repetitions are unbalanced and the cross-provider fixture identity check is incomplete; it remains a historical alternative, not the selected latest window.
- **Brasileirão Feminino A1:** No longer window in acquired data; 2019–22 remains the four-cycle block.

The separate `additional_historical_windows.csv` table records the older WSL and NWSL alternatives and their possible chronological splits. No model or scoring characteristic was used to prefer a window.

## Source reconciliation and remaining limits

Candidates retain one source per fixture and preserve provider IDs. WSL uses EWF match/club IDs; NWSL uses nwslR IDs; Liga F and Damallsvenskan use HF IDs. Germany, Norway and Australia use the pinned FBref-derived worldfootballR archive and retain match URLs. Brazil retains FBref match URLs and round labels. The WFR source includes unscored later schedules, which are kept outside the selected windows.

Existing Task 21 checks still show exact fixture/score agreement for WSL 2023/24 (132), NWSL 2023 (137) and Liga F 2023/24 (240) against StatsBomb. Germany’s StatsBomb 2023/24 season is later than the WFR incomplete 2022/23 cycle, so it cannot provide continuity for the 2017–22 block. The Norway and Australia blocks have no separate acquired fixture-list provider; their workload/count and connectivity checks are structural and source-reported, not independent official fixture verification. Australia’s 2022 10-team schedule is unbalanced by opponent but has 70 scored matches and exactly 14 appearances per club; do not label it incomplete on that basis.

The original Task 22 profile tables remain unchanged. Revised development-only profiles and cycle values are stored under `results/tables/womens_football_scoring_profiles/task22b/`; they include the newly admitted Germany, Norway and Australia windows and the expanded Swedish window. No validation/test score profiles, model fits, or protocol freeze were added. Researcher approval remains required before later predictive evaluation.
