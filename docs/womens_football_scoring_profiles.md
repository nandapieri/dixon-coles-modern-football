# Study 4 pretest scoring profiles

Profiles use the Study 2/3 `scoring_profiles` utility and definitions. They use **development cycles only** from the candidate file. Validation and test scores were not profiled or inspected for competition selection. A separate period-count table reports sample sizes only.

## Development profile results

| Competition | Cycles | Matches | Goals/match | Home goals | Away goals | Home goal advantage | Draws | 0–0 | 1–0 | 0–1 | 1–1 | Four cells combined |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Spain — Liga F | 3 | 720 | 3.17 | 1.74 | 1.42 | +0.32 | 19.03% | 4.17% | 8.89% | 5.97% | 10.56% | 29.58% |
| England — WSL | 3 | 395 | 3.13 | 1.65 | 1.48 | +0.17 | 16.71% | 4.30% | 7.85% | 8.10% | 8.10% | 28.35% |
| Sweden — Damallsvenskan | 2 | 364 | 3.09 | 1.67 | 1.42 | +0.25 | 17.03% | 4.95% | 10.44% | 6.87% | 8.24% | 30.49% |
| Brazil — Brasileirão Feminino A1 | 2 | 240 | 3.12 | 1.81 | 1.31 | +0.50 | 14.17% | 4.58% | 10.42% | 7.50% | 7.08% | 29.58% |
| USA — NWSL | 2 | 252 | 2.56 | 1.42 | 1.14 | +0.27 | 27.38% | 7.54% | 10.71% | 9.92% | 11.51% | 39.68% |

Home goal advantage is mean home goals minus mean away goals per match. Percentage scorelines use match counts as denominator. The profiles are pooled over matches, matching the Study 2/3 approach; cycle-level values and denominators are available in `development_profiles_by_cycle.csv`. Sample standard deviations of cycle-average total goals are 0.017 (Spain), 0.209 (WSL), 0.023 (Sweden), 0.236 (Brazil), and 0.328 (NWSL). The Sweden, Brazil and NWSL standard deviations use only two development cycles, so they are particularly imprecise.

The 0–0, 1–0, 0–1 and 1–1 cells jointly account for 28.35%–39.68% of development matches. NWSL is at the lower end of overall goals and the upper end of draws and those four cells. This is descriptive and did not influence eligibility.

## Archived men's reference

For context, the archived Study 3 men's pretest profile contains 19 new competition profiles across 2020–2024, each pooling development and validation cycles. Its mean goals per match are 2.68 (range 2.13–3.22), mean draw rate 26.27% (20.00%–32.67%) and mean combined four-cell frequency 38.58% (28.48%–50.95%). Men's mean home/away goals are 1.48/1.20. The women's development-only goals per match are 2.56–3.17; four profiles are above the men's mean and NWSL is below it. Women's four-cell frequencies are 28.35%–39.68%, overlapping much of the men's range. Women's draws are lower than the men's mean in four cohorts and similar in NWSL.

This comparison is not matched by era, depth, country, or stage: women's development windows contain two or three cycles and vary by competition; the archived men's summaries pool up to five cycles including validation. It is not a test of sex differences or a model claim.

## Reconciliation and limits

The candidate file retains one provider per included competition. Three independent 2023/24 or 2023 checks in the Task 21 register match StatsBomb exactly: Liga F 240/240, WSL 132/132 and NWSL 137/137 fixtures and scores (NWSL permits the recorded local-date/UTC-date convention). Other overlapping historical provider rows remain separate. The new overlap diagnostics match 283 Damallsvenskan, 366 WSL and 433 NWSL fixture identities with score agreement among all matched rows; one NWSL match uses a one-day date allowance. Source coverage windows and some provider stage labels differ, so unmatched rows are not all conflicts. Remaining identities cannot be reconciled by the conservative team/date key and are not merged. Provider team-name changes and abbreviated names are the main unresolved identity issue. No score conflicts were observed among matched identities.

The retained cycles were checked for dates, integer nonnegative scores, self-fixtures, duplicate fixtures, expected row counts and schedule connectivity. Spain, WSL and Damallsvenskan retained regular cycles form the expected double round-robin grids; Brazil's 16-team regular stage is a connected single round robin of 120 directed fixtures per cycle. NWSL expected regular counts and club workloads match the league formats as recorded in nwslR (120/132/132/182, with every club playing 24/22/22/26 matches respectively). Team continuity uses provider-facing names and source IDs, not inferred legal continuity across providers.

WSL's EWF source labels use `YYYY-YYYY`; these are preserved. One 2020/21 0–0 row marked “Win awarded to home team” is excluded as an administrative rather than played score; it leaves one accounted schedule slot outside the scoring sample. Brazil’s 2020 season was delayed by COVID but all 120 regular-stage fixtures have scores and remain in development; consider a later sensitivity exclusion. Brazil’s regular stages are separated from knockout rounds; penalties and extra-time notes in knockout matches never enter these profiles. NWSL cups and postseason are excluded, including the 2020 Challenge Cup/Fall Series. Damallsvenskan 2023–25 promotion/relegation ties are excluded. Liga F 2020/21's 18-team format is outside the chosen five-cycle window. No extra-time result is substituted for a regulation draw. The latest source windows are not the latest completed seasons in every league: 2025/26 WSL and 2025 NWSL are absent, while the officially completed Damallsvenskan 2026 has only 77/182 scores in HF. This limits the recency claim for those supplementary/primary recommendations and needs researcher review.

Remaining decisions for Task 23 include whether the primary five-cycle cohort and shorter supplementary cohort are approved; how to treat the small Study 3 diagnostic samples; whether team name crosswalks should be independently adjudicated; and whether the source-date and archived men's comparison conventions are acceptable. No models were fitted and no protocol was frozen.
