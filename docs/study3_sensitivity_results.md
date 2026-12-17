# Study 3 · Registered sensitivity results

Of 29 entries, 27 completed in full. Two full designs were infeasible. All feasible components ran. No additional testing families were created.

## Composition and dependence

The three-model common sample retained 5,124 fixtures and changed H1 to −.004. Equal jurisdiction log-loss gains were .00118 and .00843. Resampling all leagues together within each of 16 jurisdictions gave pointwise 95% match-weighted intervals [.000452, .001842] and [.004817, .012898]. Dependence across jurisdictions can remain. With positive decay alone H5 and H6 were −.176 and .143.

Two- and four-week independent intervals remained positive for both log-loss gains. Sharing calendar draws across competitions yielded the following pointwise intervals. Empty required league denominators invalidated 0, 2 and 113 of 10,000 draws respectively. Calendar dependence can be captured only during overlap.

|Weeks|A|B|
|---|---|---|
|1|−.000040 to .002421|.004296 to .012635|
|2|−.000036 to .002414|.004140 to .012817|
|4|−.000262 to .002781|.004449 to .012490|

|Pearson|Leave one league out|Leave one jurisdiction out|Leave one region out|
|---|---|---|---|
|H1|−.173 to .095|−.173 to .148|−.116 to .163|
|H2|−.161 to .137|−.161 to .137|−.296 to .184|
|H3|−.227 to .044|−.227 to .044|−.292 to .182|
|H4|−.066 to .409|−.066 to .409|−.004 to .387|
|H5|−.319 to −.002|−.365 to −.002|−.376 to −.028|
|H6|−.076 to .284|−.076 to .322|−.055 to .347|

Omitting Qatar moved H1 to −.173 and H4 to .409. Omitting Morocco moved H2 and H3 to −.161 and .044, H5 close to zero and H6 to −.076. Removing the five volume flags left 14 leagues and moved H1, H5 and H6 to −.499, .167 and −.170. A and B gains remained positive at .001165 and .010087. The primary roster remains unchanged.

## Availability

The eight-way validation intersection contained 4,921/5,165 matches. K2 retained 127/234 (54.27%), Qatar 91/132 (68.94%) and UAE 139/182 (76.37%). Entire dates were lost. See [availability comparisons](../results/tables/international_cross_league_analysis/prediction_availability_comparison.csv). Selection and residuals describe surviving fixtures. The signed and absolute ρ summaries weight successful fit dates and may reflect different histories from the intersection. Validation gains may travel poorly to missing dates. Resampling observed pairs cannot correct selection bias.

The registered 95% **test** coverage restriction removed K2 and India. A retained 4,816 pairs, gain .000991 [.000065, .001936]. B retained 4,813, gain .009052 [.005202, .013036]. H2 and H4 changed sign near zero. No validation threshold or imputation was added. Unknown venue context retained every test match. Excluding final groups at evaluation removed 101 eligible fixtures.

## Refit comparisons

All 32 feasible league edits passed chronological checks. Nine selected a different decay. Each variant rebuilt its validation intersection and features before test fitting. The following gains are match weighted on the shared test IDs for each contrast. Changes subtract the primary gain on those IDs. Coverage changes appear separately in [league results](../results/tables/international_statistical_inference/alternative_history_performance.csv).

The opening-cycle restriction produced the largest B change (−.002184). The altered scope in China removed the 2021 connecting rounds, leaving disconnected groups. The partial regular-stage analysis changes Ecuador and K1 and omits China from both sides. The Sangmu edit changes K1 identity only. None of these contrasts identifies a causal effect. A common absolute test calendar is impossible because Morocco ended on 12 May 2025 and China began on 6 March 2026.


|Variant|A pairs|A gain|Change A|B pairs|B gain|Change B|
|---|---:|---:|---:|---:|---:|---:|
|pandemic|5017|0.001065|-0.000101|5017|0.006722|-0.002184|
|hubs|5121|0.001015|-0.000090|5118|0.008343|-0.000058|
|relocation|5127|0.001119|+0.000002|5124|0.008562|+0.000100|
|regular|4794|0.001054|-0.000001|4791|0.008601|+0.000015|
|china|5127|0.001178|+0.000062|5124|0.008091|-0.000371|
|mls|5127|0.001106|-0.000011|5124|0.008508|+0.000046|
|korea|5056|0.001134|-0.000008|5053|0.008478|-0.000103|
|japan|5127|0.001077|-0.000040|5124|0.008813|+0.000351|
|thailand|5127|0.001260|+0.000144|5124|0.007914|-0.000548|
|sangmu|5127|0.001117|+0.000000|5124|0.008415|-0.000047|

## Complete registry

|ID|Rule|Status|
|---|---|---|
|primary|All 19, pairwise, match weighted, one week|completed|
|volume|Exclude K2 QAT UAE IND AUS|completed|
|india|Exclude IND including shortened test|completed|
|top|Exclude BRB J2 K2|completed|
|league|Omit each code in turn|completed|
|jurisdiction|Omit each jurisdiction in turn|completed|
|region|Omit each inventory region in turn|completed|
|three|Common valid forecasts across all three models|completed|
|coverage|Pair coverage >=95 percent by comparison|completed|
|missing|Coverage vs gains and available vs unavailable fixtures|completed|
|equal|Average league means|completed|
|jurisdiction_mean|Average league features and gains within jurisdiction then weight jurisdictions equally|completed|
|cluster|Resample whole jurisdictions with replacement|completed|
|long_blocks|Separate two and four week blocks|completed|
|synchronized|Shared union calendar draws for one, two and four weeks|completed|
|positive|B associations only where selected xi > 0|completed|
|calendar|No all-league common test dates|infeasible|
|context_test|Remove test rows with venue_context other than unknown|completed|
|groups_test|Remove test championship, relegation_group and qualification_group|completed|
|pandemic|Drop opening development cycle for all 2020 starters plus MAR 2019/20 and 2020/21 and CHN 2021|completed|
|hubs|Remove centralised and Orlando_hub records|completed|
|relocation|Remove possible_relocation and Unite_round records|completed|
|regular|Remove championship, relegation_group and qualification_group in every period|infeasible for full roster, ECU and K1 completed, CHN disconnected|
|china|CHN omit 2021 and 2022|completed|
|mls|USA omit 2020|completed|
|korea|K1 and K2 omit 2020|completed|
|japan|JPN and J2 omit 2020|completed|
|thailand|THA omit 2020/21|completed|
|sangmu|K1 merge Sangju Sangmu into Gimcheon Sangmu FC|completed|
