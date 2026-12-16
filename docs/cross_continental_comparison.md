# Beyond Europe · Descriptive comparison

The correction gain averaged 0.001117 internationally and 0.001224 in Europe by match. The international weighting gain averaged 0.008462 against 0.003353 in Europe. The association patterns differ even when the average gains are close. Europe provided the original research motivation. Combining its observations with the 19 new leagues gives supplementary context only.

## Like-for-like outcomes

Pairwise gains subtract candidate from baseline. LL is log loss. Each gain pair gives match weighting followed by equal competition weighting. Relative percentages use the corresponding pooled baseline. Counts of better / worse / tied leagues refer to the unrounded gain.

|Sample|Pair|Eligible|Paired (%)|LL gain|RPS gain|Relative LL by match|LL better / worse / tied|
|---|---|---:|---:|---:|---:|---:|---:|
|Europe|A|4,064|4,012 (98.72%)|.001224 / .001326|.000103 / .000110|0.120%|8 / 3 / 0|
|International|A|5,215|5,127 (98.31%)|.001117 / .001191|.000077 / .000078|0.107%|15 / 4 / 0|
|Combined|A|9,279|9,139 (98.49%)|.001164 / .001240|.000088 / .000090|0.113%|23 / 7 / 0|
|Europe|B|4,064|3,987 (98.11%)|.003353 / .002669|.001427 / .001165|0.328%|6 / 3 / 2|
|International|B|5,215|5,124 (98.26%)|.008462 / .007663|.002763 / .002385|0.812%|15 / 2 / 2|
|Combined|B|9,279|9,111 (98.19%)|.006226 / .005832|.002178 / .001938|0.603%|21 / 5 / 4|

The [performance comparison](../results/tables/international_cross_league_analysis/european_international_performance_comparison.csv) includes both relative reductions and counts for both metrics. For A, 72.7%, 78.9% and 76.7% of European, international and combined competitions improved in log loss. For B the shares were 54.5%, 78.9% and 70.0%. The same improvement count in the two international comparisons does not imply the same membership.

|Attribute|Europe|International|Combined|
|---|---:|---:|---:|
|Leagues / jurisdictions|11 / 7|19 / 16|30 / 23|
|Goals per match range|2.255–3.135|2.128–3.221|2.128–3.221|
|Four-cell share (%)|29.08–47.84|28.48–50.95|28.48–50.95|
|League validation rho medians, range|−.151 to .037|−.169 to .023|−.169 to .037|
|Median of signed medians|−.0667|−.0383|−.0408|
|Positive decay|81.8%|89.5%|86.7%|
|Counts in ascending decay grid order|2, 3, 4, 1, 1, 0|2, 7, 5, 1, 4, 0|4, 10, 9, 2, 5, 0|

## H1–H6

Each pair is Pearson / Spearman for log-loss gain. Δ is international minus European Pearson. International jurisdiction means average all league-level features and gains within a jurisdiction before association.

|ID|Europe|International|Δ|16 jurisdictions|30 leagues|
|---|---:|---:|---:|---:|---:|
|H1|−.184 / −.273|+.001 / +.046|+.185|+.015 / +.100|−.080 / −.023|
|H2|−.744 / −.573|+.011 / −.004|+.756|+.033 / +.015|−.367 / −.231|
|H3|+.677 / +.482|−.111 / −.144|−.787|−.136 / −.159|+.263 / +.062|
|H4|+.515 / +.464|+.063 / +.168|−.452|+.032 / +.194|+.207 / +.240|
|H5|−.769 / −.693|−.214 / −.133|+.555|−.350 / −.371|−.325 / −.361|
|H6|+.793 / +.670|+.178 / +.091|−.615|+.316 / +.309|+.318 / +.382|

H1’s observed positive sign is close to zero and the hypothesis was nondirectional. H2 has a near-zero international estimate under both statistics and H3 changes sign relative to Europe. The signs match for H4–H6, with smaller absolute international estimates. For RPS the corresponding international versus European Pearson estimates are −.090 versus −.051, +.114 versus −.727, −.212 versus +.677, +.132 versus +.684, −.231 versus −.746 and +.182 versus +.761. The [side-by-side table](../results/tables/international_cross_league_analysis/european_international_hypothesis_comparison.csv) reports differences for both statistics. Descriptive sign agreement cannot establish replication.

![Reference and international estimates](../results/figures/international_cross_league_analysis/06_correlations.png)

## Regional composition

These are inventory groups. MLS and A-League Men each count once. Oceania follows the inventory even though A-League Men carries an AFC classification. Gains below use match weights / equal league weights. Each row has its own calendar and roster.

|Region|Leagues / jurisdictions|Mean goals|Four cells (%)|A LL gain|B LL gain|
|---|---:|---:|---:|---:|---:|
|Europe|11 / 7|2.734|36.65|.001224 / .001326|.003353 / .002669|
|South America|4 / 3|2.443|42.86|.000868 / .001035|.006085 / .007484|
|North and Central America|2 / 2|2.779|35.37|.000149 / .000126|.011483 / .011863|
|Asia|10 / 8|2.801|36.20|.001912 / .001891|.007740 / .006137|
|Africa|2 / 2|2.209|49.74|.000156 / .000156|.017449 / .017449|
|Oceania|1 / 1|3.113|29.36|−.000988 / −.000988|−.004329 / −.004329|

Africa and North and Central America each have only two leagues. Oceania reflects one competition. Asia supplies more than half of the new leagues. The [regional table](../results/tables/international_cross_league_analysis/regional_descriptive_summary.csv) includes denominators, decay counts and RPS. Equal jurisdiction weighting gives international gains of .001182 for A and .008435 for B. Brazil, Japan and South Korea each contribute two tiers with potentially shared clubs.

The European competitions were studied previously with 2025/26 tests. International selection followed structural and historical feasibility with 2024/25, 2025, 2025/26 and 2026 tests. The new data have partial independent checks and multiple providers. Integral groups, annual split tournaments, shortened seasons, unknown venues and prediction availability all vary. These differences prevent attributing the comparisons to geography.

## Exploratory cases chosen after Task 17

The [case records](../results/tables/international_cross_league_analysis/international_comparative_case_studies.csv) include signed validation rho, absolute contrast, selected decay and half-life, all three coverage measures, gains in both losses and cycle variability. These illustrations were chosen after observing outcomes.

* **Brazil.** Série B had the highest four-cell share (50.95%), yet its A gain was +.00005. Série A recorded 43.47% and −.00046. Both chose .0009, with B gains of +.00080 and +.00310 respectively. Their windows differ by a cycle.
* **Morocco.** At 2.189 goals and 50.33% low scores, the A gain was −.00019 and B was the largest observed (+.03049). Signed validation rho was −.169. The SD of annual mean goals was .044. Spain’s Segunda also had high low-score frequency (47.84%) and a negative A gain (−.00113).
* **Thailand.** A was the largest (+.00412) and B reached +.01925 at 2.862 goals, 34.95% low scores and an absolute residual contrast of .01546. Italian Serie B had a similar contrast (.01576) with a different scoring environment (44.11%).
* **Qatar.** The highest mean goals (3.221) and lowest low-score share (28.48%) accompanied A of −.00163. Only 91 validation matches were shared. Zero decay makes B exactly zero. The Bundesliga had 3.135 goals and 29.08% but an A gain of +.00551.
* **Japan and Korea.** J1 and J2 recorded A gains of +.00069 and +.00222, with B of +.01460 and +.00153. K1 and K2 had nearly identical low-score percentages (41.66 and 41.58), but validation coverage was 92.54% and 54.27%. B was +.00126 and zero respectively.

## Argentina · previously examined

The [supplementary comparison](../results/tables/international_cross_league_analysis/argentina_supplementary_comparison.csv) contrasts the 2026 two regular halves with the earlier window from July 2025 to May 2026 spanning the 2025 Clausura and 2026 Apertura. The earlier evaluation used different phase boundaries and included postseason records. A and B log-loss gains changed from +.003620 and −.003090 on 473 and 507 pairs to +.001722 and +.001831 on 419 and 478. Decay changed from .0018 to .0009. The current 2.175 goals and 49.89% four-cell share are close to Morocco and Brazil Série B and outside the European ranges, including Segunda. The periods overlap and the cohorts and coverage differ. This is not a matched temporal comparison. Argentina enters neither set of cross-league estimates.
