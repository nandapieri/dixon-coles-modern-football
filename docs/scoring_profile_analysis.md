# Cross-League Scoring Profile Analysis

## Scope and method

The historical window is **1 July 2020 through 30 June 2026**, corresponding to the original study's European seasons 2020/21–2025/26. The pre-test profile uses **1 July 2020 through 30 June 2025** and the same strict calendar-date cutoff for Argentina and Europe. Figures and shortlist decisions use the pre-test profile. The historical profile includes 2025/26, so its ranks are descriptive.

European data come from the six local Football-Data.co.uk workbooks. All 22 competition worksheets are represented in every historical season. The preparation uses the original audit's match-date, team-field, integer-goal and H/D/A consistency checks. One 2025/26 Ligue 2 record has missing full-time scores and result (worksheet F2, Excel row 137) and was excluded. The 2026/27 workbook is outside scope. European labels follow the source workbook seasons, and the sample includes the phases present in those sheets. Source coverage can vary with cancellations, league size, promotion and relegation, and changes to split or playoff formats. [European downloads](https://www.football-data.co.uk/data.php)

The extended CSV preserves the competition code, name, country, source season and division labels, tournament label, date, exact teams, full-time scores and H/D/A result. Each match carries its source file, sheet (or CSV identifier), row including the header, and SHA-256. Fixture uniqueness uses competition, date and ordered team names. The row-level CSV and raw inputs are local under the repository's existing ignore rules.

Mean total goals counts every goal. The Dixon–Coles percentage counts only matches ending 0–0, 1–0, 0–1 or 1–1. Under 2.5 additionally includes 2–0 and 0–2. Draw percentage also includes draws above 1–1. Counts use completed matches, percentages use the number of matches in each group, and total-goal dispersion uses the sample standard deviation. Competition profiles pool matches across periods, weighting each match equally. Rank 1 means fewest average goals or highest Dixon–Coles frequency.

## Argentine source and validation

Football-Data.co.uk's Argentine CSV was downloaded on **9 December 2026** into `data/raw/ARG.csv`. The unmodified snapshot contains **6,489 records**, dated **3 August 2012 to 7 December 2026**. SHA-256 is `51e650a7b4f31d76897663ead0b11d832e0ac02ed6f30b53fcbaf4c739eff747`. The provider's notes define the day-first date, designated home/away sides, full-time goals and H/D/A fields. All rows passed internal checks for parseable dates, nonblank and distinct team names, nonnegative integer goals and consistent result codes. Checks found zero exact duplicate records and zero repeated date/home/away keys. [Download index](https://football-data.co.uk/all_new_data.php) · [Argentine CSV](https://www.football-data.co.uk/new/ARG.csv) · [Field definitions](https://football-data.co.uk/notes.txt)

The source begins during the Inicial/Final era. Argentina moved through a 2014 transition tournament, an expanded 2015 calendar-year championship, a short 2016 tournament, and 2016/17–2019/20 cross-year championships. That part of the archive predates this analysis. The study window begins with the **2020 Copa Diego Maradona**, whose January 2021 matches retain the source season 2020. In 2021–24, separate calendar-year league championships and group-plus-knockout league cups appear in the file. The 2021 and 2022 cups preceded the league championships, the 2023 cup followed the league, and the 2024 cup preceded it. The league championship field contains both the Apertura and Clausura from 2025, when the format changed to two 30-team zonal tournaments with knockouts. The source dates and official calendars establish January–June as the 2025 Apertura, July–December as the 2025 Clausura, and January–May as the 2026 Apertura. The 2026 Clausura falls outside the study window. The raw `Season` is stored verbatim and the tournament is recorded separately in `season`. [AFA champions](https://www.afa.com.ar/4527/pages/campeones-de-primera-division) · [2020–21 results](https://rsssf.org/tablesa/arg2021.html) · [2022 results](https://www.rsssf.org/tablesa/arg2022.html) · [2023 results](https://www.rsssf.org/tablesa/arg2023.html) · [2024 results](https://rsssf.org/tablesa/arg2024.html) · [2025 results](https://www.rsssf.org/tablesa/arg2025.html) · [2026 AFA rules](https://assets1.afa.com.ar/2026/BOLETINES/Boletin-Resoluciones-6818-%2822-01-2026%29.pdf)

The main Argentina profile includes domestic top-flight league and associated top-flight league cup fixtures supplied by Football-Data.co.uk, including its recorded knockout matches. The 2023 Copa block follows the provider's classification and includes the Gimnasia–Colón relegation tiebreaker. It therefore pools formats with different numbers of clubs, rounds and match incentives. Designated home and away sides may play at a neutral venue. Source dates are preserved, including cases where an evening local kickoff appears under the next calendar date. Sampled extra-time fixtures support using the provider's recorded full-time score. For example, the source shows 0–0 for Argentinos Juniors–Huracán in the 2026 Apertura quarter-final, which ended 1–0 after extra time. Neither source has been reconciled fixture by fixture. The 2026 Apertura contains 254 of a scheduled 255 matches. Football-Data's file omits the Estudiantes–Lanús league match from March 2026. No external records were inserted. [2026 match archive](https://www.rsssf.org/tablesa/arg2026.html) · [Official Apertura results](https://www.ligaprofesional.ar/torneo-apertura-2026/) · [AFA relegation playoff report](https://www.afa.com.ar/newsroom/posts/colon-y-gimnasia-definen-el-segundo-descenso-de-la-liga-profesional)

## Reproduction

Run all cells in `notebooks/07_scoring_profile_analysis.ipynb` using the project Python environment. It reads the raw inputs and regenerates the separate match CSV, four aggregate tables and four 300 dpi PNGs. The season table carries a `profile` column for the historical and pre-test samples. The PNGs are under `results/figures/scoring_profiles/` and use the original article's white background, typography and color palette.

- [Average goals per match](../results/figures/scoring_profiles/01_average_goals.png)
- [Dixon–Coles low-score frequency](../results/figures/scoring_profiles/02_dc_low_score_frequency.png)
- [Low-score composition](../results/figures/scoring_profiles/03_low_score_composition.png)
- [Scoring intensity versus low-score frequency](../results/figures/scoring_profiles/04_scoring_intensity.png)

## Results

The historical sample contains **49,570 completed matches across 23 competitions**. The pre-test sample contains **41,415 completed matches across the same 23 competitions**. In the pre-test sample, the three lowest averages were Argentina Primera División (2.22), Segunda División (2.25), Ligue 2 (2.42). The three highest Dixon–Coles frequencies were Argentina Primera División (49.2%), Segunda División (47.8%), Serie B (44.1%).

The two measures generally move in opposite directions, with **14 of 253** comparable pre-test competition pairs showing both higher average scoring and a higher Dixon–Coles share. For example, La Liga averaged 2.56 goals and had a 42.0% Dixon–Coles share, versus 2.47 and 39.9% in Greek Super League. A few high-scoring matches can raise the average, while the combined percentage moves only with the number of matches ending in the four specified scores. These descriptive frequencies give no estimate of the predictive gain from a Dixon–Coles correction.

The table reports actual observed historical dates. Each European competition contributes six historical seasons and five pre-test seasons. Argentina contributes 12 historical and 10 pre-test tournaments. The ranks reflect unrounded values, with lowest mean goals and highest Dixon–Coles share both ranked first.

| Competition | Historical dates | Historical n | Historical goals (rank) | Historical DC (rank) | Pre-test n | Pre-test goals (rank) | Pre-test DC (rank) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Argentina Primera División | 2020-10-30 – 2026-05-24 | 3,143 | 2.18 (1) | 49.8% (1) | 2,634 | 2.22 (1) | 49.2% (1) |
| Segunda División | 2020-09-12 – 2026-05-31 | 2,772 | 2.32 (2) | 46.7% (2) | 2,310 | 2.25 (2) | 47.8% (2) |
| Ligue 2 | 2020-08-22 – 2026-05-09 | 2,131 | 2.44 (3) | 43.9% (3) | 1,826 | 2.42 (3) | 43.8% (4) |
| Serie B | 2020-09-25 – 2026-05-08 | 2,280 | 2.46 (4) | 43.5% (4) | 1,900 | 2.44 (4) | 44.1% (3) |
| Greek Super League | 2020-09-11 – 2026-05-21 | 1,429 | 2.48 (5) | 39.8% (8) | 1,193 | 2.47 (5) | 39.9% (8) |
| Championship | 2020-09-11 – 2026-05-02 | 3,312 | 2.50 (6) | 40.9% (7) | 2,760 | 2.48 (6) | 41.3% (6) |
| League Two | 2020-09-12 – 2026-05-02 | 3,312 | 2.54 (7) | 40.9% (6) | 2,760 | 2.53 (7) | 41.2% (7) |
| La Liga | 2020-09-12 – 2026-05-24 | 2,280 | 2.58 (8) | 41.2% (5) | 1,900 | 2.56 (8) | 42.0% (5) |
| Primeira Liga | 2020-09-18 – 2026-05-16 | 1,836 | 2.61 (9) | 38.0% (11) | 1,530 | 2.60 (9) | 38.5% (10) |
| League One | 2020-09-12 – 2026-05-02 | 3,312 | 2.61 (10) | 38.2% (10) | 2,760 | 2.61 (10) | 37.9% (11) |
| Scottish Championship | 2020-10-16 – 2026-05-01 | 1,035 | 2.62 (11) | 39.6% (9) | 855 | 2.66 (12) | 38.7% (9) |
| Serie A | 2020-09-19 – 2026-05-24 | 2,280 | 2.68 (12) | 36.9% (12) | 1,900 | 2.73 (14) | 36.3% (13) |
| Scottish League Two | 2020-10-17 – 2026-05-02 | 1,010 | 2.69 (13) | 36.1% (13) | 830 | 2.63 (11) | 36.7% (12) |
| Scottish Premiership | 2020-08-01 – 2026-05-17 | 1,368 | 2.72 (14) | 34.6% (16) | 1,140 | 2.71 (13) | 35.0% (15) |
| National League | 2020-10-03 – 2026-04-25 | 3,191 | 2.80 (15) | 35.2% (14) | 2,639 | 2.78 (15) | 36.0% (14) |
| Ligue 1 | 2020-08-21 – 2026-05-17 | 2,058 | 2.81 (16) | 34.5% (17) | 1,752 | 2.81 (16) | 34.0% (17) |
| Süper Lig | 2020-09-11 – 2026-05-17 | 2,170 | 2.82 (17) | 35.1% (15) | 1,864 | 2.85 (17) | 34.7% (16) |
| Scottish League One | 2020-10-17 – 2026-05-02 | 1,010 | 2.82 (18) | 33.4% (18) | 830 | 2.86 (18) | 32.7% (19) |
| Belgian Pro League | 2020-08-08 – 2026-05-24 | 1,853 | 2.87 (19) | 33.2% (19) | 1,542 | 2.91 (19) | 32.7% (18) |
| Premier League | 2020-09-12 – 2026-05-24 | 2,280 | 2.89 (20) | 32.2% (20) | 1,900 | 2.92 (20) | 32.0% (20) |
| 2. Bundesliga | 2020-09-18 – 2026-05-17 | 1,836 | 2.98 (21) | 30.2% (21) | 1,530 | 2.99 (21) | 30.3% (22) |
| Eredivisie | 2020-09-12 – 2026-05-17 | 1,836 | 3.05 (22) | 29.9% (22) | 1,530 | 3.03 (22) | 31.0% (21) |
| Bundesliga | 2020-09-18 – 2026-05-16 | 1,836 | 3.15 (23) | 28.8% (23) | 1,530 | 3.14 (23) | 29.1% (23) |

### Argentina and the original five

Argentina ranked **1 of 23** for fewest average goals and **1 of 23** for highest Dixon–Coles share before the cutoff. It averaged 1.26 home goals and 0.96 away goals, with a total-goal SD of 1.55. The goalless, under-2.5 and overall draw percentages were 12.7%, 61.9% and 31.1%, respectively. Restricting the Argentine pre-test sample to the source's `Liga Profesional` rows, including the 2025 Apertura, gives 1,714 matches, 2.14 goals per match and a 51.0% combined share.

| Competition | Pre-test matches | Goals per match | DC share |
| --- | --- | --- | --- |
| Argentina Primera División | 2,634 | 2.22 | 49.2% |
| Premier League | 1,900 | 2.92 | 32.0% |
| La Liga | 1,900 | 2.56 | 42.0% |
| Bundesliga | 1,530 | 3.14 | 29.1% |
| Serie A | 1,900 | 2.73 | 36.3% |
| Ligue 1 | 1,752 | 2.81 | 34.0% |

| Window | 0–0 | 1–0 | 0–1 | 1–1 | Combined |
| --- | --- | --- | --- | --- | --- |
| Historical | 414 (13.2%) | 436 (13.9%) | 280 (8.9%) | 434 (13.8%) | 1,564 (49.8%) |
| Pre-test | 334 (12.7%) | 371 (14.1%) | 230 (8.7%) | 360 (13.7%) | 1,295 (49.2%) |

### Stability across seasons and tournaments

The median within-competition range across five European seasons was **8.4 percentage points** for Dixon–Coles frequency. It ran from 2.4 points in La Liga to 19.2 in Greek Super League. Argentina's pre-test range was 19.6 points across ten tournaments. Observed ranges reflect both differences in tournament composition and variation in the results. Each European range covers five observations and the Argentine range covers ten, with unequal match counts. The Argentine extremes were the 2020 Copa Diego Maradona (37.3%) and the 2024 Liga Profesional (56.9%).

| Competition | Pre-test periods | Goals per match range | DC frequency range |
| --- | --- | --- | --- |
| Argentina Primera División | 10 | 1.97–2.62 | 37.3–56.9% |
| Segunda División | 5 | 2.02–2.53 | 42.0–56.1% |
| Ligue 2 | 5 | 2.28–2.58 | 40.2–47.9% |
| Serie B | 5 | 2.34–2.52 | 42.1–47.1% |
| Greek Super League | 5 | 2.20–2.96 | 27.9–47.1% |
| Championship | 5 | 2.31–2.68 | 36.1–44.7% |
| League Two | 5 | 2.34–2.98 | 32.4–46.4% |
| La Liga | 5 | 2.50–2.64 | 40.8–43.2% |
| Primeira Liga | 5 | 2.42–2.87 | 36.6–41.2% |
| League One | 5 | 2.56–2.70 | 36.4–39.9% |
| Scottish League Two | 5 | 2.59–2.72 | 34.4–38.9% |
| Scottish Championship | 5 | 2.40–2.81 | 35.0–46.1% |
| Scottish Premiership | 5 | 2.42–2.96 | 28.9–43.0% |
| Serie A | 5 | 2.56–3.05 | 29.2–40.0% |
| National League | 5 | 2.70–2.94 | 32.1–39.1% |
| Ligue 1 | 5 | 2.70–2.98 | 28.4–36.6% |
| Süper Lig | 5 | 2.70–3.04 | 28.4–40.5% |
| Scottish League One | 5 | 2.53–3.17 | 28.9–35.6% |
| Belgian Pro League | 5 | 2.76–3.04 | 28.4–38.1% |
| Premier League | 5 | 2.69–3.28 | 23.9–37.1% |
| 2. Bundesliga | 5 | 2.92–3.09 | 28.1–31.7% |
| Eredivisie | 5 | 2.86–3.24 | 25.2–35.6% |
| Bundesliga | 5 | 3.03–3.22 | 27.8–31.7% |

The final two Argentine tournaments below contribute to the historical profile after the cutoff.

| Tournament | Source dates | Matches | Goals per match | DC share |
| --- | --- | --- | --- | --- |
| 2020 Copa Diego Maradona | 2020-10-30 – 2021-01-18 | 134 | 2.62 | 37.3% |
| 2021 Copa de la Liga | 2021-02-12 – 2021-06-04 | 176 | 2.45 | 44.9% |
| 2021 Liga Profesional | 2021-07-16 – 2021-12-13 | 325 | 2.45 | 44.3% |
| 2022 Copa de la Liga | 2022-02-10 – 2022-05-22 | 203 | 2.59 | 42.4% |
| 2022 Liga Profesional | 2022-06-04 – 2022-10-26 | 378 | 2.19 | 48.9% |
| 2023 Liga Profesional | 2023-01-27 – 2023-07-31 | 378 | 2.06 | 50.8% |
| 2023 Copa de la Liga | 2023-08-17 – 2023-12-17 | 204 | 1.97 | 53.9% |
| 2024 Copa de la Liga | 2024-01-25 – 2024-05-05 | 203 | 2.23 | 47.3% |
| 2024 Liga Profesional | 2024-05-10 – 2024-12-17 | 378 | 2.03 | 56.9% |
| 2025 Apertura | 2025-01-23 – 2025-06-01 | 255 | 1.98 | 54.1% |
| 2025 Clausura | 2025-07-11 – 2025-12-14 | 255 | 1.91 | 53.3% |
| 2026 Apertura | 2026-01-22 – 2026-05-24 | 254 | 2.06 | 52.4% |

## Provisional shortlist

The European eligibility rule requires all five pre-test seasons and at least 800 completed matches. The original five remain reference competitions. The shortlist takes the two highest and two lowest eligible Dixon–Coles frequencies, then the two closest to the eligible median from the remaining competitions. Argentina is included based on its multi-year coverage and validated tournament identities. The sample minimum is a descriptive coverage floor and yields six European contrasts plus Argentina. The shortlist is provisional and requires review before any model evaluation begins.

- **Segunda División** (High) has 2,310 pre-test matches, 2.25 goals per match and a 47.8% Dixon–Coles share. Its 5 periods span 42.0–56.1% for that share.
- **Serie B** (High) has 1,900 pre-test matches, 2.44 goals per match and a 44.1% Dixon–Coles share. Its 5 periods span 42.1–47.1% for that share.
- **League One** (Intermediate) has 2,760 pre-test matches, 2.61 goals per match and a 37.9% Dixon–Coles share. Its 5 periods span 36.4–39.9% for that share.
- **Primeira Liga** (Intermediate) has 1,530 pre-test matches, 2.60 goals per match and a 38.5% Dixon–Coles share. Its 5 periods span 36.6–41.2% for that share.
- **2. Bundesliga** (Low) has 1,530 pre-test matches, 2.99 goals per match and a 30.3% Dixon–Coles share. Its 5 periods span 28.1–31.7% for that share.
- **Eredivisie** (Low) has 1,530 pre-test matches, 3.03 goals per match and a 31.0% Dixon–Coles share. Its 5 periods span 25.2–35.6% for that share.
- **Argentina Primera División** (Argentina) has 2,634 pre-test matches, 2.22 goals per match and a 49.2% Dixon–Coles share. Its 10 periods span 37.3–56.9% for that share.

Segunda División, Serie B and League One add second- or third-tier schedules alongside the existing top-flight references. Segunda División supplies the European high-frequency extreme, while Serie B offers a high-frequency example with a much narrower season range. League One supplies the largest pre-test sample in the shortlist, and Primeira Liga supplies an intermediate top-flight comparison. Eredivisie and 2. Bundesliga both contribute five 306-match seasons, allowing a low-frequency top-flight and second-tier comparison at equal sample sizes. Argentina contributes a different calendar and tournament structure. The candidate tables retain dates and period counts so these differences are visible when the shortlist is reviewed.

## Automated checks

The six European workbook hashes match the original audit, and independent row counts and scoreline aggregates reconcile across both windows and reporting levels. The scoring profile, audit and data-preparation suites passed **61 tests**. The checks cover scoreline counts, match-level denominators, cutoff enforcement, Argentine tournament assignment and duplicate detection, and compatibility with the earlier audit and preparation code.
