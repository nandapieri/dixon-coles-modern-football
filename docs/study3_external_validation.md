# Study 3 · External validation

The international estimates support a pooled forecasting benefit, especially from temporal weighting. With 19 league observations the data provide little precision about which league characteristics predict that benefit.

## Pearson correlations with log-loss gain

|Hypothesis|Europe|International|Pairs 95%|Conditional 95%|Raw p|Adjusted p|Assessment|
|---|---:|---:|---|---|---:|---:|---|
|H1 four cells → A|−.184|.001|−.509 to .468|−.316 to .383|.9971|.9971|Nondirectional|
|H2 signed ρ → A|−.744|.011|−.485 to .444|−.529 to .510|.9633|1|Directionally inconsistent|
|H3 median absolute ρ → A|.677|−.111|−.484 to .358|−.590 to .503|.6572|1|Directionally inconsistent|
|H4 absolute aligned contrast → A|.515|.063|−.468 to .669|−.243 to .311|.7980|1|Directionally consistent but statistically uncertain|
|H5 goals → B|−.769|−.214|−.606 to .304|−.401 to .210|.3807|1|Directionally consistent but statistically uncertain|
|H6 four cells → B|.793|.178|−.369 to .599|−.247 to .384|.4661|1|Directionally consistent but statistically uncertain|

The four cells are 0–0, 1–0, 0–1 and 1–1. H1 stands alone. Its exact estimate is 0.0008167938535376277. Both intervals admit +.30, a descriptive benchmark with no equivalence interpretation. A near-zero estimate leaves substantial positive and negative associations plausible. The European point lies within both intervals for H1, only the pairs interval for H4 and neither for H2, H3, H5 or H6. These comparisons treat European results as uncertain reference observations. They cannot establish between-study differences.

Pairs draws resample feature–gain pairs across leagues. Conditional draws keep the 19 features fixed and resample weekly test losses within leagues. They omit uncertainty in estimated validation features. Both use 10,000 replications. Two-sided tests randomly permute whole gains 100,000 times with plus-one correction and shared permutations for Pearson and Spearman. Shared jurisdictions and seasons limit exchangeability. Holm covers H2–H6 jointly. Each secondary metric/statistic combination has its own six-test family. The [comparison table](../results/tables/international_statistical_inference/european_international_inference_comparison.csv) aligns studies by feature, comparison and metric, retaining original European family adjustments.

|H|Log-loss Spearman|RPS Pearson|RPS Spearman|
|---|---:|---:|---:|
|1|.046|−.090|−.051|
|2|−.004|.114|.000|
|3|−.144|−.212|−.128|
|4|.168|.132|.168|
|5|−.133|−.231|−.150|
|6|.091|.182|.095|

All three secondary families returned adjusted p = 1 throughout. H1 changes sign by metric. H2 changes sign by statistic near zero. H3 remains negative. H4–H6 retain their expected signs across these summaries but are composition-sensitive. Goals and four-cell frequency correlate at approximately −.991, so H5 and H6 carry closely related information.

## Pooled comparison

European match-weighted A and B log-loss gains were .001224 and .003353, against .001117 and .008462 internationally. The descriptive B ratio is 2.52. European equal-league gains were .001326 and .002669. Match-weighted RPS gains were .000103 and .001427 in Europe versus .000077 and .002763 internationally. Positive decay occurred in 9/11 European and 17/19 international leagues. European coverage was 98.72% for A and 98.11% for B. The [full comparison](../results/tables/international_statistical_inference/european_pooled_comparison.csv) includes both studies’ intervals, counts and tests. Calendar years, formats, selection, disruptions and source verification differ. The ratio has no geographical interpretation.

Previously examined Argentina had A and B gains .001722 and .001831 on 419 and 478 pairs in two regular halves. Combining Europe and the 19 leagues gives .001164 and .006226 on 9,139 and 9,111 pairs. These summaries and the Task 18 regional breakdown remain descriptive. Neither supplementary cohort supplies independent validation.
