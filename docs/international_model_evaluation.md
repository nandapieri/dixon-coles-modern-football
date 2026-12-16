# Beyond Europe · International model evaluation

Protocol 1.0.0, snapshot 15 December 2026. All 19 primary competitions completed their [domestic evaluation periods](../results/tables/international_model_evaluation/data_split_summary.csv). Development supplied 20,153 matches. Validation generated 41,320 configuration records for 5,165 matches. Test generated 15,645 records for 5,215 matches. [Researcher approval](study3_researcher_approval.md) and [execution log](study3_execution_log.md) document scope, environment and reconstruction.

## Descriptive performance

A compares Independent Poisson with unweighted Dixon–Coles. B compares unweighted with validation-selected weighted Dixon–Coles. Gains subtract candidate loss from baseline loss on identical fixtures. Positive values indicate lower observed loss. Match weighting is primary. League weighting averages the 19 league means. Improved, worse and tied count competitions using unrounded gains.

|Pair and metric|Paired n|Coverage|Baseline|Candidate|Match gain|League gain|Improved / worse / tied|
|---|---:|---:|---:|---:|---:|---:|---:|
|A log loss|5,127|98.31%|1.042480|1.041363|0.001117|0.001191|15 / 4 / 0|
|B log loss|5,124|98.26%|1.041635|1.033173|0.008462|0.007663|15 / 2 / 2|
|A RPS|5,127|98.31%|0.214891|0.214815|0.0000765|0.0000780|13 / 6 / 0|
|B RPS|5,124|98.26%|0.214870|0.212108|0.0027627|0.0023850|15 / 2 / 2|

For log loss the relative match-weighted reductions were 0.107% and 0.812%. The two zero-decay leagues account for the two exact B ties. The smaller pairwise cohort for B arises from three UAE fixtures. On the 5,124 three-way IDs the A log-loss gain was 0.001121. B used exactly those IDs. [Paired results](../results/tables/international_model_evaluation/pairwise_performance_differences.csv) include model availability, relative changes and individual loss direction counts. [Pooled results](../results/tables/international_model_evaluation/pooled_descriptive_performance.csv) include both weighting schemes and scopes.

## Competition summary

Validation common counts use eight configurations. Days are selected half-lives. **All six model loss columns use the three-way intersection**. P, DC and W denote Poisson, unweighted DC and weighted DC. LL denotes natural log loss. Each adjacent gain column uses its own pairwise IDs. In UAE, subtracting displayed LL or RPS values will therefore not reproduce A. The [machine-readable summary](../results/tables/international_model_evaluation/cross_league_model_summary.csv) retains full precision.

|Code|Validation common|ξ|Days|Test eligible|A n (%)|B n (%)|Three n|P LL|DC LL|W LL|A gain|B gain|P RPS|DC RPS|W RPS|A gain|B gain|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|ALG|238/240|0.0009|770.2|240|239 (99.6)|239 (99.6)|239|0.995727|0.995227|0.990820|+0.0004994|+0.0044073|0.195699|0.195700|0.194423|-0.0000008|+0.0012775|
|AUS|167/169|0.005|138.6|156|152 (97.4)|152 (97.4)|152|1.104264|1.105252|1.109581|-0.0009882|-0.0043293|0.237923|0.238033|0.240072|-0.0001097|-0.0020394|
|BRA|379/380|0.0009|770.2|380|379 (99.7)|379 (99.7)|379|1.023413|1.023871|1.020768|-0.0004576|+0.0031031|0.208656|0.208676|0.207510|-0.0000201|+0.0011665|
|BRB|378/380|0.0009|770.2|380|376 (98.9)|376 (98.9)|376|1.059152|1.059107|1.058309|+0.0000453|+0.0007976|0.213438|0.213430|0.213177|+0.0000085|+0.0002523|
|CHL|238/240|0.0018|385.1|240|239 (99.6)|239 (99.6)|239|1.023263|1.021555|0.998808|+0.0017083|+0.0227469|0.224889|0.224733|0.217536|+0.0001561|+0.0071976|
|CHN|230/240|0.0036|192.5|240|232 (96.7)|232 (96.7)|232|1.079124|1.075989|1.070074|+0.0031351|+0.0059146|0.224924|0.224768|0.224246|+0.0001560|+0.0005222|
|ECU|234/240|0.0009|770.2|311|309 (99.4)|309 (99.4)|309|1.073454|1.070610|1.067320|+0.0028436|+0.0032898|0.221493|0.221183|0.219559|+0.0003096|+0.0016237|
|IND|154/156|0.0018|385.1|91|83 (91.2)|83 (91.2)|83|1.059494|1.055993|1.058518|+0.0035011|-0.0025255|0.206778|0.206535|0.208213|+0.0002431|-0.0016779|
|J2|379/380|0.0018|385.1|380|376 (98.9)|376 (98.9)|376|1.097847|1.095622|1.094091|+0.0022244|+0.0015310|0.226248|0.226085|0.225253|+0.0001635|+0.0008318|
|JPN|378/380|0.0018|385.1|380|379 (99.7)|379 (99.7)|379|1.073658|1.072964|1.058366|+0.0006945|+0.0145979|0.226814|0.226815|0.221619|-0.0000015|+0.0051961|
|K1|211/228|0.0009|770.2|228|227 (99.6)|227 (99.6)|227|1.088141|1.086127|1.084865|+0.0020135|+0.0012630|0.230676|0.230485|0.230031|+0.0001907|+0.0004547|
|K2|127/234|0|∞|273|228 (83.5)|228 (83.5)|228|1.072322|1.069425|1.069425|+0.0028973|+0.0000000|0.218484|0.218269|0.218269|+0.0002147|+0.0000000|
|MAR|240/240|0.005|138.6|240|239 (99.6)|239 (99.6)|239|1.008216|1.008404|0.977913|-0.0001877|+0.0304909|0.200755|0.200958|0.192022|-0.0002035|+0.0089359|
|MEX|306/306|0.005|138.6|306|306 (100.0)|306 (100.0)|306|1.015629|1.015596|1.002209|+0.0000333|+0.0133867|0.210052|0.210041|0.205014|+0.0000111|+0.0050267|
|QAT|91/132|0|∞|132|132 (100.0)|132 (100.0)|132|1.030809|1.032439|1.032439|-0.0016293|+0.0000000|0.232367|0.232482|0.232482|-0.0001147|+0.0000000|
|SAU|303/305|0.0009|770.2|306|304 (99.3)|304 (99.3)|304|0.927409|0.925835|0.906354|+0.0015742|+0.0194804|0.183886|0.183871|0.177890|+0.0000155|+0.0059809|
|THA|236/240|0.0018|385.1|240|238 (99.2)|238 (99.2)|238|1.016999|1.012875|0.993628|+0.0041240|+0.0192477|0.196306|0.195930|0.190769|+0.0003762|+0.0051604|
|UAE|139/182|0.0009|770.2|182|180 (98.9)|177 (97.3)|177|0.979988|0.979503|0.977646|+0.0003761|+0.0018573|0.193130|0.193097|0.191779|+0.0000206|+0.0013180|
|USA|493/493|0.005|138.6|510|509 (99.8)|509 (99.8)|509|1.061165|1.060946|1.050606|+0.0002192|+0.0103392|0.225229|0.225163|0.221074|+0.0000661|+0.0040890|

![Test gains by league](../results/figures/international_model_evaluation/05_gains.png)

## Validation and feature lock

The intersection contained 4,921 matches (95.28%). The six daily decay values in ascending order were selected by 2, 7, 5, 1, 4 and 0 leagues. The fixed eight-way sample determines each [validation curve](../results/tables/international_model_evaluation/validation_decay_results.csv). Sort by full-precision log loss and smaller decay on exact ties. Test predictions use the frozen [selection](../results/tables/international_model_evaluation/selected_decay_parameters.csv). Zero decay and unweighted DC had identical validation statuses and zero maximum absolute H/D/A difference across all leagues. The same check passed in the K2 and Qatar tests at selected zero decay.

The [pre-test feature file](../results/tables/international_model_evaluation/pretest_explanatory_features.csv) retains Task 15 development-plus-validation percentages, means and variability. All 19 have complete validation dependence and residual summaries. Median signed rho and median of absolute rho use one unweighted estimate per successful date, 1,759 dates overall and 42–162 per league. Validation residuals are observed proportions minus normalized Poisson means on the eight-way IDs. Store mean absolute and root mean squared residuals and the signed and absolute (r00 + r11 − r10 − r01)/4 contrast. Weighting gains use those same validation IDs. No test parameter or residual enters the feature file.

## Coverage and limitations

Of 41,320 validation records, 40,773 succeeded. Nineteen unseen-team matches account for 152 unavailable forecasts. The 156 iteration-limit failures account for 394 unavailable rows. One Chile weighted forecast on 15 March 2024 at ξ = 0.007 failed when penaltyblog rejected a negative raw grid. The cached generic invalid_probabilities status retains its original message. The detailed failure_kind and diagnosed_invalid_grid fields distinguish that failure from normalized H/D/A errors. There were no normalized probability failures.

Common validation coverage was particularly limited for K2 (127/234), Qatar (91/132) and UAE (139/182). Missing forecasts can materially change the population used for selection. All leagues remain included. The [coverage table](../results/tables/international_model_evaluation/prediction_coverage.csv) reports separate counts by configuration.

Test yielded 15,459 successful forecasts. Poisson covered 5,189 fixtures, DC 5,127 and weighted DC 5,143. Twenty-six unseen-team fixtures prevented 78 forecasts. There were 36 iteration-limit failures affecting 108 forecasts and no invalid test probabilities. All valid results joined the next eligible history regardless of prediction status. No imputation, fallback or optimization retry was used.

## Low-score diagnostics

Across three-way test fixtures 39.657% ended 0–0, 1–0, 0–1 or 1–1. Predicted mass was 39.145% for Poisson, 39.144% for DC and 38.662% for weighted DC. At fixed DC rates the direct correction averaged approximately +0.385 percentage points in each of 0–0 and 1–1 and −0.385 points in each of 1–0 and 0–1. The maximum absolute combined raw mass discrepancy in primary validation and test was 3.33 × 10⁻¹⁶, below 10⁻¹². Recover raw cell mass by multiplying the normalized cell by raw grid mass. Compare with exp(−λ−μ) times 1, λ, μ and λμ. Combined differences between separately fitted models reflect different scoring rates and truncation normalization. Keep [validation diagnostics](../results/tables/international_model_evaluation/validation_low_score_diagnostics.csv) and [retrospective diagnostics](../results/tables/international_model_evaluation/low_score_diagnostics.csv) separate.

## Supplementary Argentina

|Code|Validation common|ξ|Days|Test eligible|A n (%)|B n (%)|Three n|P LL|DC LL|W LL|A gain|B gain|P RPS|DC RPS|W RPS|A gain|B gain|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|ARG|479/480|0.0009|770.2|480|419 (87.3)|478 (99.6)|419|1.041949|1.040227|1.038170|+0.0017216|+0.0018312|0.207529|0.207334|0.206579|+0.0001959|+0.0007753|

Argentina remains previously_examined. Its [separate assessment](../results/tables/international_model_evaluation/argentina/) used 2,216 development matches and 480 each for validation and test, generating 3,840 and 1,440 records. One validation and two test fixtures involved unseen teams. The eight-way common validation cohort contained 479 fixtures with identical zero-decay forecasts. In test, 15 unsuccessful Poisson fits prevented 59 forecasts. This explains the different pairwise cohorts and limits the interpretation of A. The B gain uses 478 matches, whereas all three displayed losses use 419. No earlier forecasts were replaced and Argentina contributes to no primary summary.

## Handover

Use the [evaluation tables](../results/tables/international_model_evaluation/), [eight figures](../results/figures/international_model_evaluation/) and [notebook](../notebooks/14_international_model_evaluation.ipynb) with the approved scope. Future work should retain the coverage warnings, partial independent verification, venue uncertainty and jurisdiction dependencies. No association, hypothesis test, uncertainty estimate, alternative-history analysis or replication conclusion is part of this evaluation.
