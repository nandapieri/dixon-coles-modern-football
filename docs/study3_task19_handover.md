# Study 3 · Handover after Task 18

**Ready for researcher review.** Task 19 has not started. The approved [protocol](study3_research_protocol.md), [approval](study3_researcher_approval.md), [statistical plan](study3_statistical_analysis_plan.md) and [sensitivity plan](study3_sensitivity_analysis_plan.md) govern the next stage. This handover introduces no amendments.

## Inputs and identities

* Primary codes are BRA, BRB, CHL, ECU, JPN, J2, MEX, USA, CHN, K1, K2, SAU, THA, ALG, MAR, QAT, UAE, IND, AUS. Argentina is previously examined and separate. The 11 frozen European results are reference only. The 30-league pool is supplementary.
* The [input manifest](../results/tables/international_cross_league_analysis/task19_input_manifest.csv) gives repository paths and SHA-256 for 80 inputs and 29 derived tables. Verify against original files. The [protocol JSON](../config/study3_protocol.json) and [frozen manifest](../results/tables/study3_protocol/frozen_data_manifest.csv) remain unchanged. Preserve both Task 17 trees and local cache pins. Never regenerate expected hashes to clear a mismatch.
* The [19 rows](../results/tables/international_cross_league_analysis/international_competition_features.csv) retain all frozen Task 17 pre-test columns, jurisdictions, regions, division, domestic cycles, team calendar provenance through league IDs, coverage and comparison-specific gains. Use [H1–H6](../results/tables/study3_protocol/hypothesis_registry.csv) in registry order. Read pre-test values at archived precision. The [reference table](../results/tables/international_cross_league_analysis/european_international_hypothesis_comparison.csv) supplies frozen European estimates and differences. The [jurisdiction means](../results/tables/international_cross_league_analysis/jurisdiction_level_summary.csv) identify each member. Combine tiers within Brazil, Japan and South Korea. Count MLS and A-League Men once each.
* The [local fixture index](../results/tables/international_cross_league_analysis/task19_fixture_index.csv) retains all 5,215 eligible IDs with date, league, scope masks, stage, context, week and block index. It stays ignored alongside [archived fixture losses](../results/tables/international_model_evaluation/fixture_level_losses.csv). Join the latter by league and match_id with one row per model. The ledger contains 15,645 rows. In the index use pair_A (5,127), pair_B (5,124) or common_three (5,124) explicitly. Columns such as Alog_loss_base, Alog_loss_gain and Brps_gain have comparison prefix, metric and suffix. Use only the corresponding mask. A missing pair is never zero. Baseline minus gain recovers candidate loss on paired IDs. Preserve the [eight-way validation IDs](../results/tables/international_model_evaluation/validation_common_sample.csv) separately.
* Coverage limitations are documented in the [international analysis](international_cross_league_analysis.md). The K2, Qatar and UAE eight-way validation counts are 127/234, 91/132 and 139/182. Failures cluster by date. Test pair coverage below 95% affects K2 and India. Do not remove them from primary estimates. The five volume flags are also retained. Revisit the marked change under their joint omission without changing the registered family.

## Completed and deferred work

See [registry status](../results/tables/international_cross_league_analysis/sensitivity_execution_status.csv) and [descriptive estimates](../results/tables/international_cross_league_analysis/international_sensitivity_analysis.csv). Fifteen registry items were covered descriptively, including the reference and missingness diagnostics. The 604 estimates cover eligible hypothesis and metric combinations, including 19 league, 16 jurisdiction and five region omissions. Each row gives match and league means. For jurisdiction_mean use unit_gain, which weights the 16 jurisdiction means equally. Equal-league aggregation alone leaves league correlations unchanged. The positive-decay restriction applies only to B. The all-league date intersection remains empty.

Three resampling items remain deferred, including cluster, long_blocks and synchronized, regardless of their evaluation label in the registry. Ten other variants require separate future fits. They are pandemic, hubs, relocation, regular, china, mls, korea, japan, thailand and sangmu. Preserve original endpoints, enforce continuity, reselect decay solely on each variant’s own validation intersection and use isolated output trees. No outcomes from alternative training are available. The context and final-group restrictions in Task 18 apply only to evaluation records.

## Recommended future order

1. Revalidate every input and analytical ID, verify 19 complete features per hypothesis and reconstruct fixture gains against sealed aggregates. Reconcile pairwise versus three-way scope before resampling.
2. Follow the [seed registry](../results/tables/study3_protocol/random_seed_registry.csv) with NumPy PCG64, sorted leagues and occupied blocks. Anchor Monday–Sunday periods at **26 August 2024**. Index is floor of days since anchor divided by seven. For two or four weeks use integer floor division of that index by two or four. Keep all fixtures in each block together. Draw within each league, share draws across metrics, and preserve sums and counts. Use seed 20261210 for 10,000 bootstrap replications. Preserve match weighting as primary.
3. For each frozen association keep pre-test features fixed. Prepare league-pair and conditional calendar intervals separately. For permutations use seed 20261211 and 100,000 whole-gain permutations above eight observations. Follow the approved exact enumeration rule for smaller sets. Retain degeneracy counts and unavailable results. Jurisdiction clusters, equal-jurisdiction summaries and synchronized calendar blocks have different estimands.
4. Apply the [nine test families](../results/tables/study3_protocol/statistical_test_families.csv) only in the inference stage. Keep H1 separate and H2–H6 together. Follow the prespecified rules for secondary metrics, rank analyses and pooled gains. Document sparse blocks and uncertainty omitted by holding estimated features fixed.
5. Keep post-result case studies, coverage associations, historical variability, Argentina, pooled 30 and retrospective test diagnostics exploratory. Do not infer independence from the number of leagues, equate a sign with replication or treat these samples as geographically representative.

## Reproduction checks

From the repository root with the approved environment and local archives available, run the following.

```sh
export PYTHONPATH=src MPLBACKEND=Agg
python scripts/validate_study3_protocol.py
python -m scripts.continental.build
python -m scripts.continental.figures
python -m pytest -q
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 notebooks/15_cross_continental_analysis.ipynb
```

The [executed notebook](../notebooks/15_cross_continental_analysis.ipynb) rebuilt all 30 CSV files including the digest manifest in an independent temporary directory and checked bytes. A separate automated rebuild also passed. All 182 tests passed. Six existing penaltyblog warnings concern NumPy shape assignment in legacy integration tests. PyArrow reported restricted hardware queries in the sandbox. Jupyter warned about local unencrypted TCP transport. The 12 descriptive figures are 300 dpi. Post-run checks matched all 25,352 pre-existing files in data, results, documentation, notebooks, configuration and paper directories, including archived forecasts and checkpoints. No fitting, decay selection, inferential test or resampling entered the Task 18 analysis.
