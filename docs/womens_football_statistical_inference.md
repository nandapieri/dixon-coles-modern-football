# Task 26 — Women's football statistical inference

## Execution and estimands

Study 4 v1.0.0 inputs and all 25 Task 24 output-manifest entries were verified before inference. The frozen candidate SHA-256 remained `c92bd62c56bd6d1cfa7124097354b34b410908cae0bbf61bfcf249dd50541250`; the archived predictions were not changed. The Task 24 selected decay values and failures were reused without fitting or retrying any model.

The paired gain is baseline loss minus candidate loss, so positive values favour the candidate. A compares Poisson with Dixon-Coles; B compares Dixon-Coles with selected weighted Dixon-Coles. Log loss is primary and uses each comparison's pairwise successful fixtures (988 for A and 974 for B). Secondary RPS uses the frozen three-model common sample (974 for both A and B). Equal-competition estimates average the eight competition-specific means on the applicable sample. Weekly block intervals resample occupied Monday–Sunday blocks independently within competition, with 10,000 draws, linear percentile 95% intervals, and centered two-sided plus-one bootstrap p-values. Holm correction uses the four frozen two-member A/B performance families. No sensitivity result entered those confirmatory families.

The Study 4 seed namespace was registered before the analysis using PCG64: weekly, alternative-block, and whole-competition-pair resampling seed 20261222; permutation seed 20261223. The checkpoint store is local under `data/processed/study4_inference_v1.0.0_20261223b` and is keyed to the frozen inputs and analysis code.

## Primary pooled results

| Comparison | Metric | Weighting | Paired n | Baseline | Candidate | Gain | Relative gain | Weekly 95% CI | Raw p | Holm p |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | Log loss | Match | 988 | 0.94562 | 0.93198 | 0.01364 | 1.44% | [0.00877, 0.01867] | 0.00010 | 0.00020 |
| A | Log loss | Equal competition | 988 | 0.94664 | 0.93136 | 0.01528 | 1.61% | [0.00989, 0.02104] | 0.00010 | 0.00020 |
| A | RPS | Match | 974 | 0.18861 | 0.18742 | 0.00119 | 0.63% | [0.00076, 0.00164] | 0.00010 | 0.00020 |
| A | RPS | Equal competition | 974 | 0.18974 | 0.18835 | 0.00139 | 0.73% | [0.00088, 0.00199] | 0.00010 | 0.00020 |
| B | Log loss | Match | 974 | 0.93299 | 0.87813 | 0.05486 | 5.88% | [0.03557, 0.07373] | 0.00010 | 0.00020 |
| B | Log loss | Equal competition | 974 | 0.93266 | 0.88115 | 0.05151 | 5.52% | [0.02530, 0.07478] | 0.00040 | 0.00040 |
| B | RPS | Match | 974 | 0.18742 | 0.17102 | 0.01640 | 8.75% | [0.01059, 0.02204] | 0.00010 | 0.00020 |
| B | RPS | Equal competition | 974 | 0.18835 | 0.17269 | 0.01565 | 8.31% | [0.00829, 0.02252] | 0.00010 | 0.00020 |

All four primary log-loss and four secondary RPS estimates are positive; all eight weekly intervals exclude zero and all Holm-adjusted p-values are below 0.001. The A effect is small in practical terms, especially for RPS. B is larger, but its gains are concentrated and materially less uniform by competition. Statistical support does not remove the prediction-coverage limitation below.

## Competition-level estimates

Point estimates and weekly block intervals are descriptive, not competition-specific tests. Every competition has at least 14 occupied weekly blocks in each pair sample.

| Competition | A LL n / coverage | A LL gain [95% CI] | A RPS n / coverage | A RPS gain [95% CI] | B LL n / coverage | B LL gain [95% CI] | B RPS gain [95% CI] |
|---|---:|---:|---:|---:|---:|---:|
| Australia — A-League Women | 58 / 82.9% | 0.0092 [−0.0036, 0.0283] | 53 / 75.7% | 0.00146 [−0.00022, 0.00451] | 53 / 75.7% | −0.0501 [−0.1955, 0.0461] | −0.01608 [−0.05486, 0.01198] |
| Brazil — Brasileirão Feminino A1 | 116 / 96.7% | 0.0003 [−0.0024, 0.0035] | 116 / 96.7% | 0.00005 [−0.00019, 0.00034] | 116 / 96.7% | 0.0065 [−0.0186, 0.0290] | 0.00189 [−0.00621, 0.00873] |
| England — WSL | 104 / 78.8% | 0.0038 [−0.0083, 0.0208] | 104 / 78.8% | −0.00016 [−0.00075, 0.00043] | 104 / 78.8% | 0.0000 [0, 0] | 0.00000 [0, 0] |
| Germany — Frauen-Bundesliga | 128 / 97.0% | −0.0018 [−0.0109, 0.0073] | 126 / 95.5% | −0.00010 [−0.00065, 0.00043] | 126 / 95.5% | 0.0331 [0.0116, 0.0562] | 0.00770 [0.00056, 0.01527] |
| Norway — Toppserien | 63 / 70.0% | 0.0099 [−0.0011, 0.0196] | 58 / 64.4% | 0.00071 [−0.00003, 0.00134] | 58 / 64.4% | 0.2186 [0.0890, 0.3374] | 0.07325 [0.03343, 0.10997] |
| Spain — Liga F | 240 / 100.0% | 0.0005 [−0.0002, 0.0012] | 238 / 99.2% | 0.00004 [−0.00002, 0.00010] | 238 / 99.2% | 0.0623 [0.0227, 0.0971] | 0.02287 [0.00993, 0.03453] |
| Sweden — Damallsvenskan | 167 / 91.8% | 0.0140 [0.0048, 0.0278] | 167 / 91.8% | 0.00048 [0.00008, 0.00093] | 167 / 91.8% | 0.1417 [0.0714, 0.2213] | 0.03560 [0.01529, 0.05733] |
| USA — NWSL | 112 / 61.5% | 0.0864 [0.0533, 0.1217] | 112 / 61.5% | 0.00865 [0.00534, 0.01240] | 112 / 61.5% | 0.0000 [0, 0] | 0.00000 [0, 0] |

NWSL has the largest A gains. B gains are largest in Norway and Sweden, followed by Spain; WSL and NWSL have zero B gain because selected decay is zero and the weighted forecasts equal unweighted Dixon-Coles. A-League Women has a negative B point estimate, with broad uncertainty.

## Sensitivity analyses

All are descriptive with pointwise block intervals and no additional hypothesis tests. They do not replace the primary analysis.

- **Four-cycle history:** omitting NWSL, Brazil A1, and A-League Women jointly leaves five competitions. A LL gain is 0.00460 [0.00086, 0.00901], while A RPS is 0.000149 [−0.000029, 0.000327]. B LL is 0.07986 [0.05490, 0.10509] and B RPS is 0.02396 [0.01635, 0.03154]. Omitting NWSL alone leaves A LL 0.00434 [0.00111, 0.00815] and B LL 0.06199 [0.04032, 0.08323]. Omitting Brazil or Australia separately leaves both LL intervals positive; the complete estimates are in `sensitivity_inference.csv`.
- **A-League Women:** its separate exclusion matches the Australia-only four-cycle sensitivity. B gains increase slightly because its negative, imprecise B estimate is removed.
- **Leave one out:** every omission retains positive match-weighted LL and RPS point estimates and intervals for both A and B. B LL ranges from 0.03689 [0.01927, 0.05335] when Sweden is omitted to 0.06199 [0.04032, 0.08323] when NWSL is omitted. Removing Toppserien gives B LL 0.04450 [0.02566, 0.06303].
- **Common samples:** A on the 974-fixture three-model intersection is 0.01405 LL [0.00915, 0.01920] and 0.00119 RPS. Pairwise A LL is 988 fixtures. Frozen secondary RPS uses the common-three sample for both comparisons; pairwise RPS alternatives are retained separately in the sensitivity output. B LL and RPS already use the same 974-fixture intersection.
- **Temporal blocks:** B match-weighted LL remains 0.05486 with two-week CI [0.03549, 0.07366] and four-week CI [0.03452, 0.07592]. The one-week primary interval is [0.03557, 0.07373]. A and RPS results are likewise in the sensitivity table.
- **Post-hoc joint exclusion:** excluding Damallsvenskan, Toppserien and Liga F from B leaves 511 paired games. Match-weighted LL gain is 0.00443 [−0.01209, 0.01754]; equal-competition LL gain is −0.00210 [−0.03248, 0.01837]. Both RPS intervals also include zero. This is post-hoc and not confirmatory; it shows that the large B pooled gain is concentrated in these three competitions.
- **Post-hoc Rosengård exclusion:** 26 eligible Swedish test fixtures involve Rosengård; 22 had paired predictions and are removed from the relevant inference sample. With those 22 paired fixtures removed, B LL is 0.03855 [0.02114, 0.05542] and RPS 0.01292 [0.00741, 0.01819] on 952 pairs. Gains attenuate but remain positive in this descriptive check. A LL is 0.01337 [0.00841, 0.01853] on 966 pairs. No prediction was changed and no new test family was created.

## Coverage and missing fixtures

Of 1,148 eligible test fixtures, Poisson produced 1,137 predictions (99.0%), Dixon-Coles 988 (86.1%), and weighted Dixon-Coles 1,022 (89.0%). Pairwise coverage is 988/1,148 (86.1%) for A and 974/1,148 (84.8%) for B. Coverage varies substantially: A/B are 61.5%/61.5% in NWSL, 70.0%/64.4% in Toppserien, 78.8%/78.8% in WSL, and 82.9%/75.7% in A-League Women. Spain is 100.0%/99.2% and Brazil 96.7%/96.7%.

Across test failure records, unique fixture counts by recorded status are 158 fit failures, five invalid-probability cases, and 11 unseen-team cases. Failure reasons are by fixture ID and status, while individual configurations may produce multiple failure rows. Available and unavailable fixture sets differ modestly in observed scoring: across competitions, available A fixtures average 2.87 goals versus 3.02 among A-pair-missing fixtures; B averages are 2.86 versus 2.77. These summaries are descriptive and do not establish missing-at-random behavior. Missing forecasts were not recovered. Source tables without a status field remain status-unreported at source level, as documented at freeze; their included results retain the frozen status basis.

## Flagged contexts and infeasible sensitivities

The registry records four context sensitivities as infeasible using frozen predictions. Removing or reshaping team-count/format history or Brazil's 2020 COVID-disrupted development cycle would change training inputs and require model refits and validation reselection, which Task 26 does not authorize. The Norwegian 2022 split phase is absent from the regular-season candidate data, and no predictions exist for it. The WSL awarded administrative slot has no played score and no forecast. These contexts remain documented rather than being represented by speculative estimates.

## Exploratory associations and men's archive

All six Study 3-harmonized competition associations are exploratory with eight non-randomly selected competitions. H1 (four low scorelines versus A LL gain) has Pearson r=0.803 and exact permutation p=0.0459, but the whole-competition-pair bootstrap interval is broad [−0.587, 0.967]. Its conditional weekly interval is [0.665, 0.861] while holding features fixed. This is not stable evidence. Other adjusted association p-values are 1.0. H2 signed median validation rho and H3 median absolute rho are identical across the eight leagues because every stored median is positive; their rows therefore duplicate one another. Correlations cannot establish a mechanism or independently validate performance.

Against the 30 unique archived men's competitions, Task 25 reported match-weighted descriptive gains of A LL/RPS 0.00116/0.00009 and B 0.00623/0.00218, versus women's primary 0.01364/0.00119 and 0.05486/0.01640. Women's RPS uses the frozen three-model common sample; the men's archive-level RPS summary is not harmonized to that exact sample. Men's archives have much larger volume and different periods and evaluation vintages; they do not supply a matched inference sample. This contrast is neither causal nor a gender effect.

## Reproducibility

The 10,000-draw analysis used Task 19's temporal bootstrap, centered test, interval and Holm utilities with a registered Study 4 seed namespace. Task 24 manifest checks and frozen Study 4 checks passed. `execution_manifest.csv` records the inputs, output tables, script, seed registry and publication figures. `sensitivity_completion_registry.csv` records completed and infeasible work. The execution is resumable through Task 19's checkpoint store. No model fitting, decay selection, data acquisition or protocol modification occurred.
