# Study 3 · Hypotheses and external validation

RQ1 asks whether low-score correction improves out-of-sample losses, addressed by the pooled A gain. RQ2 asks how its gains relate to empirical low-score frequency. RQ3 concerns pre-test dependence and residual structure. RQ4 concerns weighting across scoring environments. RQ5 compares directions, sizes, uncertainty and robustness with frozen Study 2 estimates.

Primary association outcomes are competition-level pairwise test log-loss reductions. A compares Poisson with unweighted DC. B compares unweighted with weighted DC. Positive gains favor the latter. The [registry](../results/tables/study3_protocol/hypothesis_registry.csv) fixes the following two-sided zero-association tests.

|ID|Feature|Gain|European Pearson|Expectation|
|---|---|---|---:|---|
|H1 primary|Four-cell frequency (%)|A|−0.184|Nondirectional|
|H2|Median signed DC rho|A|−0.744|Negative|
|H3|Median absolute DC rho|A|+0.677|Positive|
|H4|Absolute aligned residual contrast|A|+0.515|Positive|
|H5|Mean goals|B|−0.769|Negative|
|H6|Four-cell frequency (%)|B|+0.793|Positive|

Freeze Task 15 development plus validation goals, individual and combined percentages (00, 10, 01, 11), draws and cycle variability. Future validation-only diagnostics follow [Study 2](../src/dixon_coles_modern/cross_league_analysis.py). For each successful unweighted DC fit date use one finite rho. Compute median(rho) and median(abs(rho)) separately. On the full eight-configuration validation intersection compute each Poisson residual as observed proportion minus mean normalized exact-score probability. Store mean absolute residual, root mean square residual, signed (r00 + r11 − r10 − r01)/4 and its absolute value. Store chosen decay, half-life and validation B gains for both metrics on those IDs. Test diagnostics remain retrospective.

## Interpretation

Report international and European estimates side by side, with international intervals, adjusted evidence and sensitivity departures. European estimates are motivating observations. H1 has no directional prediction. Report its sign and two-sided evidence and show the positive values compatible with each interval, including whether r = +0.30 remains compatible as a descriptive benchmark only. No practical equivalence margin is assumed. Use European sign for descriptive H1 agreement only.

For H2–H6 label matching signs with Holm p ≤ .05 directionally consistent with statistical support, other matching signs directionally consistent but statistically uncertain, opposite signs directionally inconsistent, and exact zero, undefined or unusable estimates insufficient evidence for reliable assessment. Flag wide intervals, sparse samples and influential omissions alongside the category. A sign reversal with broad uncertainty need not contradict Europe. Significance alone cannot establish replication. Neither nonsignificance nor interval overlap establishes equivalence.

H5 and H6 concern nearly redundant predictors (Task 15 Pearson −0.991). Never enter both in one ordinary regression or count agreement as independent confirmations. A broad scoring range cannot guarantee gains. Associations offer neither causal mechanisms nor operational validation of rho as a gain predictor.

Keep Argentina, Europe-plus-international comparisons, regions, country cases, additional features including mean goals or Poisson MAE versus A, test scoring and dependence, probability redistribution and historical variability versus weighting gains separate and exploratory. Combined samples cannot provide independent validation. No regional inference or continent-specific claims. Preserve historical summaries for Study 4.
