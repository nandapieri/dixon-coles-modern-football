# Study 5 — Statistical Inference (Task 35)

## Preflight and registered design

Frozen scientific and Task 31–34 artifact manifests passed (25 frozen entries; artifact counts 27, 23, 45 and 24). The benchmark-script amendment was verified. The exact registry, signs, aggregation, seed construction, block rules, invalid-replicate rule and Holm family sizes were read from the frozen protocol/SAP. No predictions were changed, no model was refit, and no dataset was acquired.

All contrasts use reference loss minus candidate loss; positive favors the candidate. H3 is fixed loss minus rolling loss. Each pair uses its own successful forecast intersection; failed/unavailable rows remain in coverage denominators. Equal-competition estimates are primary; match-weighted estimates are complementary. Bootstrap intervals are pointwise percentile intervals, not simultaneous Holm intervals.

## Primary inference

`primary_hypothesis_results.csv` reports the registered H1–H3 estimates, paired fixtures, eligible competitions, full-denominator coverage, 28-day fixed-competition bootstrap intervals, raw p-values and Holm-adjusted p-values separately by gender and metric. Bootstrap invalid draws were not redrawn; inference is suppressed when invalid replicates exceed 5%. The complete seed components and valid counts are in `bootstrap_inference_all_registered_and_sensitivities.csv`.

`competition_level_effect_estimates.csv` provides one estimate per contributing competition. `registered_family_common_fixture_intersections.csv` reports the intersection across every registered contrast in each family and gender; these are diagnostics, while each primary contrast retains its pair-specific sample.

In men's H1, the 3-month window had a Log Loss difference of -0.0774 versus expanding (negative means worse for the candidate; Holm-adjusted p=0.0006999). For H2, selected exponential and season-geometric strategies had differences 0.0039 (adjusted p=0.0005999) and 0.0037 (adjusted p=0.0004). H3 fixed-minus-rolling differences were 0.0028 for the uniform selector (adjusted p=0.015) and 0.0023 for the linear selector (adjusted p=0.018); positive values favor rolling.

Women's H2 differences were 0.0172 for selected linear (adjusted p=0.0012; 2 eligible competitions) and 0.0212 for selected overall (adjusted p=0.003; 2 eligible competitions). Women's H3 selected-linear fixed-minus-rolling was 0.0194 (adjusted p=0.05299; 2 competitions). Women's results therefore have especially limited competition support; these estimates do not establish gender differences.

Across primary contrasts, candidate full-denominator coverage ranged from 80.1% to 99.4% for men and 12.7% to 96.6% for women. This operational outcome is separate from paired predictive performance; the lower end includes unavailable selections. Of the 1,600 registered bootstrap combinations, 1584 ran all 10,000 replicates and the largest invalid count was 46; 16 hierarchical combinations were unavailable under the two-competition rule.

`all20_configuration_common_sample_effects.csv` reports the registered contrasts again on the successful fixture intersection across all 20 stored configurations. This is a common-sample sensitivity and does not replace pair-specific primary estimates.

## Registered complementary and sensitivity analyses

C1 includes all 21 unordered uniform-window contrasts and C2 all 13 nonuniform configurations versus uniform expanding. Holm is applied in the separate registered family, metric and gender strata, with H1’s six fixed-window contrasts retained in their distinct H1 family as well.

Alternative 7-, 14- and 56-day block lengths and hierarchical competition-resampling are computed for all registered contrasts; hierarchical inference is marked unavailable when fewer than two competitions contribute. Match-weighted effects are reported alongside equal-competition estimates. The 100-fixture selection sensitivity reports paired estimates and coverage without creating a new confirmatory family. Post-initial-fold H3 and finite-window availability are listed in the sensitivity registry. Task 32 configuration failure reasons and Task 33 selected-strategy availability/failure counts are copied into this output directory.

Flagged-cycle-exclusion sensitivity is pending: excluding flagged historical cycles changes training inputs, so it cannot be derived from stored predictions and requires additional fits. No such fits were initiated. Full-window filtering uses stored configuration-specific flags; rows with no eligible pair remain unavailable. Any sensitivity requiring additional forecasts is explicitly listed rather than replaced by another analysis.

## Interpretation and limitations

Men and women are reported separately. Women's results have at most eight candidate competitions, and selector availability can reduce that number further. Non-significance is not evidence of equivalence. Separate comparisons against uniform expanding do not establish superiority between weighting families. Task 34 covariate associations remain exploratory; no causal gender interpretation is made.

## Artifacts

Tables, figures, notebook, script and hashes are listed in `artifact_integrity_manifest.json`. Run `.venv/bin/python scripts/study5_statistical_inference_v1_0_0.py` from the repository root. Task 36, additional fitting sensitivities, commits and pushes were not performed.
