# Study 3 · International statistical inference

The strongest result concerns temporal weighting. Among successful paired forecasts, the validation-selected model reduced mean test log loss by 0.812% relative to unweighted Dixon–Coles. The correction alone reduced it by 0.107% relative to independent Poisson. That smaller gain is more sensitive to calendar dependence.

Protocol 1.0.0 covered 19 previously unexamined competitions in 16 jurisdictions, with 20,153 development, 5,165 validation and 5,215 test fixtures. Each competition contributed one test cycle. A compares Poisson with DC and B compares DC with weighted DC. Positive gains are baseline loss minus candidate loss on identical fixtures. The two DC means differ because the pair sets differ.

## Pooled estimates

|Unit|Comparison|Metric|Pairs|Gain|Pointwise 95% interval|Raw p|Holm p|Better / worse / tied leagues|
|---|---|---|---:|---:|---|---:|---:|---|
|Match|A|Log loss|5127|.001117|.000236 to .002058|.01660|.01660|15 / 4 / 0|
|Match|B|Log loss|5124|.008462|.004667 to .012284|.00010|.00020|15 / 2 / 2|
|Match|A|RPS|5127|.000077|−.000007 to .000164|.08219|.08219|13 / 6 / 0|
|Match|B|RPS|5124|.002763|.001535 to .004000|.00010|.00020|15 / 2 / 2|
|League|A|Log loss|5127|.001191|.000290 to .002145|.01280|.01280|15 / 4 / 0|
|League|B|Log loss|5124|.007663|.003603 to .011782|.00020|.00040|15 / 2 / 2|
|League|A|RPS|5127|.000078|−.000007 to .000166|.07969|.07969|13 / 6 / 0|
|League|B|RPS|5124|.002385|.001052 to .003747|.00030|.00060|15 / 2 / 2|

Match-weighted log loss went from 1.042480 to 1.041363 for A and from 1.041635 to 1.033173 for B. Coverage was 98.31% and 98.26%. The [pooled table](../results/tables/international_statistical_inference/pooled_performance_inference.csv) includes bootstrap standard errors and full-precision loss levels.

Resample occupied Monday–Sunday blocks independently within each league from 26 August 2024. Carry paired sums and counts together and recompute each estimator in 10,000 draws. Intervals use linear percentile endpoints. Two-sided tests compare absolute null-centered draws with the absolute observed gain using the protocol tolerance and plus-one correction. Holm operates separately on A and B together within each metric and weighting. All 32 tests retain their slots in nine families. Intervals are pointwise throughout.

## Competition estimates

Thailand had the largest A gain (.00412), Qatar the lowest (−.00163). Morocco had the largest B gain (.03049), with a wide interval [.00058, .05983]. India and Australia had negative B estimates. K2 and Qatar selected zero decay, giving exactly zero B differences and degenerate intervals. No competition-specific test family was registered. See the [complete report including RPS](../results/tables/international_statistical_inference/competition_performance_inference.csv).

See [external validation](study3_external_validation.md) and [sensitivity results](study3_sensitivity_results.md).

### Log-loss gains by league with pointwise weekly intervals


|League|A pairs|A gain [95%]|B pairs|B gain [95%]|
|---|---:|---|---:|---|
|ALG|239|0.000499 [-0.002343, 0.003417]|239|0.004407 [-0.005043, 0.014562]|
|AUS|152|-0.000988 [-0.003209, 0.001222]|152|-0.004329 [-0.042553, 0.034733]|
|BRA|379|-0.000458 [-0.001136, 0.000186]|379|0.003103 [-0.001821, 0.007760]|
|BRB|376|0.000045 [-0.000989, 0.001069]|376|0.000798 [-0.003754, 0.005580]|
|CHL|239|0.001708 [0.000242, 0.003267]|239|0.022747 [0.003700, 0.041507]|
|CHN|232|0.003135 [-0.003392, 0.010625]|232|0.005915 [-0.025285, 0.034607]|
|ECU|309|0.002844 [-0.003465, 0.009496]|309|0.003290 [-0.003379, 0.010003]|
|IND|83|0.003501 [-0.000696, 0.007828]|83|-0.002525 [-0.026252, 0.023701]|
|J2|376|0.002224 [-0.000631, 0.006317]|376|0.001531 [-0.007042, 0.010398]|
|JPN|379|0.000694 [-0.001183, 0.003977]|379|0.014598 [0.001130, 0.028574]|
|K1|227|0.002014 [-0.000417, 0.006836]|227|0.001263 [-0.006623, 0.008962]|
|K2|228|0.002897 [-0.001612, 0.007939]|228|0.000000 [0.000000, 0.000000]|
|MAR|239|-0.000188 [-0.008667, 0.008597]|239|0.030491 [0.000582, 0.059826]|
|MEX|306|0.000033 [-0.003434, 0.003570]|306|0.013387 [-0.008833, 0.035585]|
|QAT|132|-0.001629 [-0.003287, -0.000075]|132|0.000000 [0.000000, 0.000000]|
|SAU|304|0.001574 [-0.000296, 0.005398]|304|0.019480 [0.011840, 0.027528]|
|THA|238|0.004124 [0.000666, 0.007525]|238|0.019248 [0.005259, 0.032224]|
|UAE|180|0.000376 [-0.001086, 0.001859]|177|0.001857 [-0.009684, 0.012647]|
|USA|509|0.000219 [-0.002435, 0.003200]|509|0.010339 [-0.007426, 0.028809]|
