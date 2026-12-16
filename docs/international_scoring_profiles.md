# Beyond Europe · International scoring profiles

The [competition table and handover](international_candidate_selection.md) recommends 19 previously unexamined competitions on schedule integrity and team history. This report describes their 25,318 development and validation matches. All 5,215 primary test fixtures remain outside these calculations. Argentina is supplementary throughout.

## How wide is the observed range?

Brazil Série B averaged 2.128 goals per match and Qatar 3.221. Their combined shares of 0–0, 1–0, 0–1 and 1–1 were 50.95% and 28.48%, respectively. The 11 frozen European profiles cover 2.255–3.135 goals and 29.08–47.84%. Fifteen candidates fall within both intervals. Brazil Série B, Algeria and Morocco fall below Europe in goals and above it in low scores. Qatar extends the opposite end. The sample therefore adds both extremes while retaining substantial overlap.

![League scoring environments](../results/figures/international_scoring_profiles/03_environments.png)

Across the 19 league averages, Pearson correlation is −0.991 and Spearman rank correlation is −0.988. European equivalents are −0.984 and −0.991. The two statistics share match outcomes by construction. A high combined frequency cannot establish Poisson miscalibration or predict gains from a low-score adjustment. These are descriptive associations without significance tests.

Variation also occurs within regions. Asian competitions span Japan J2 at 2.460 to Qatar at 3.221 goals. The Brazilian top and second divisions average 2.411 and 2.128, Japan’s 2.590 and 2.460, and Korea’s 2.554 and 2.526. The Brazilian windows differ by one cycle. Tiers can share clubs, rules and disruptions. Neither country independence nor regional representativeness is assumed.

## Equivalent measurements

The [frozen Study 2 table](../results/tables/scoring_profiles_pretest.csv) supplies 20,542 matches across the 11 specified leagues. European observations span 21 August 2020 through 1 June 2025. The international pre-test envelope spans 14 September 2019 through 7 December 2025. Each candidate contributes five domestic cycles. Integral points groups, amended schedules and differing absolute dates limit direct comparability.

|Measure|International|Europe|
|---|---:|---:|
|Goals per match|2.678|2.734|
|Combined low scores (%)|38.58|36.65|
|0–0 (%)|7.99|7.08|
|1–0 (%)|10.65|9.73|
|0–1 (%)|7.94|7.41|
|1–1 (%)|12.00|12.42|
|Draw (%)|26.27|26.19|
|Under 2.5 (%)|49.59|48.56|
|SD of total goals|1.666|1.643|
|Total variance / mean|1.042|0.990|
|Home minus away goals|0.275|0.265|
|Goals per match, weighted by matches|2.624|2.704|
|Low scores (%), weighted by matches|39.61|37.26|

Rows give each competition equal weight unless marked. Larger international leagues pull the match-weighted average down. The [regional summaries](../results/tables/international_scoring_profiles/regional_scoring_summary.csv) report dispersion, medians, extrema and weighted means. Weighted ratios and dispersion measures average league statistics, without pooling raw observations. European derived measures use only compatible published components. No new European match profiles were calculated.

## Change across cycles

Across leagues the median sample SD of cycle means was 0.158 goals, from 0.044 in Morocco to 0.305 in Qatar. Low-score shares had a median SD of 3.86 percentage points, from 1.38 in Brazil Série B to 6.93 in China. China spanned 15.80 points across five cycles. Its validation cycle averaged 0.368 more goals and 9.85 percentage points fewer low scores than pooled development. The early group format and disrupted seasons complicate interpretation.

The median cycle SD was 2.48 points for draws and 0.106 goals for the home–away gap. For 0–0, 1–0, 0–1 and 1–1 it was 1.86, 1.68, 1.55 and 2.18 points respectively. See [cycle detail](../results/tables/international_scoring_profiles/international_scoring_profiles_by_cycle.csv) and [variability](../results/tables/international_scoring_profiles/international_scoring_stability.csv). Cycle SD weights cycles equally. Validation differences subtract the match-weighted development aggregate. Short seasons can contribute substantial sampling variation. These summaries are available for Study 4 without choosing temporal weights.

## Measurement and separation

The [implementation](../scripts/profiles/describe.py) uses the existing scoring_profiles function for Study 2 metrics. The combined percentage is 100 times the count in the four disjoint cells divided by all admitted matches. The [scoreline grid](../results/tables/international_scoring_profiles/international_scoreline_distributions.csv) includes zero counts up to the sample maxima. Regulation-time H/D/A, both teams scoring, totals below 1.5 or 2.5, totals above 2.5 and goalless games use all matches as denominator. Clean sheet frequency counts clean team appearances divided by twice the match count. Either-side clean sheets count 0–0 once. Home and away clean sheets use matches as denominator.

Variances and covariance use N−1. Ratios divide by the corresponding mean or total away scoring rate, with undefined values missing. Correlation is empirical Pearson correlation of the two goal counts. Neither covariance nor correlation estimates Dixon–Coles rho. Home indicators include goal differences, win-rate differences in percentage points and scoring ratios. Unknown venues and centralised periods rule out causal interpretation.

[Argentina](../results/tables/international_scoring_profiles/argentina_supplementary_profile.csv) contributed 2,696 pre-test matches, 2.175 goals per match and 49.89% low scores. It remains previously_examined and outside all sample summaries, coverage ranges and correlations. The hollow diamond identifies it in the scatter plot only.

## Reproduction and checks

Use the project dependencies and Task 14B staging snapshot. The [executed notebook](../notebooks/12_international_scoring_profiles.ipynb) verifies or restores the four [RSSSF Brasil inputs](../results/tables/international_scoring_profiles/additional_sources.csv) by SHA-256. A changed web snapshot requires separate review. With local inputs available, run from the project root.

```sh
export PYTHONPATH=src
export MPLBACKEND=Agg
python -m scripts.profiles.selection
python -m scripts.profiles.describe
python -m scripts.profiles.figures
python -m pytest -q
```

The [candidate CSV](../data/processed/international_matches_candidates.csv) is a local processed file. Keep the staging snapshot and raw data under their original terms. The [tables](../results/tables/international_scoring_profiles/) separate pooled pre-test profiles, development and validation aggregates, individual cycles, team histories and exceptions. The [eight figures](../results/figures/international_scoring_profiles/) use the project palette at 300 dpi.

Execution used macOS 14.6 arm64, Python 3.12.12, pandas 3.1.1, NumPy 2.5.4 and Matplotlib 3.11.2. All 163 tests passed including a byte-for-byte table rebuild. Six existing penaltyblog warnings concern NumPy array shape assignment in integration tests. Jupyter warned about unencrypted local kernel TCP transport. The notebook completed without cell errors. SHA-256 verification covered 3,936 pre-existing files including archived predictions. No predictive analysis, protocol freeze or sample selection from scoring outcomes was performed.
