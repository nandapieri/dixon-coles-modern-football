# Beyond Europe · Study 3 research protocol

Internal freeze 1.0.0 · 16 December 2026 · audited snapshot 15 December 2026. Researcher approval is required before Task 17. See the [freeze record](study3_protocol_freeze.md), [hypotheses](study3_hypotheses.md), [analysis plan](study3_statistical_analysis_plan.md) and [sensitivity plan](study3_sensitivity_analysis_plan.md).

## Population

Use the [20 competition records](../results/tables/study3_protocol/frozen_competition_sample.csv) and [120 cycle records](../results/tables/study3_protocol/frozen_period_assignments.csv) including slot counts, exclusions, dates and stages. Labels denote domestic cycles. Each row below gives the first through fourth development labels, then validation and test.

|Primary codes|Development|Validation|Test|
|---|---|---|---|
|BRA CHN|2021–24|2025|2026|
|BRB CHL ECU JPN J2 USA K1 K2|2020–23|2024|2025|
|MEX SAU THA ALG QAT UAE IND AUS|2020/21–2023/24|2024/25|2025/26|
|MAR|2019/20–2022/23|2023/24|2024/25|

Primary counts are 20,153 / 5,165 / 5,215, or 30,533 in total. ARG is previously_examined with 2,216 / 480 / 480 in 2021–24 / 2025 / 2026. Any later evaluation of those 3,176 matches must use separate outputs and remain outside every primary estimate, hypothesis and external validation claim. The ten held codes remain excluded. Use the eleven frozen Study 2 profiles and results for reference only. Never refit or overwrite European or earlier Argentine outputs.

Apply [eligibility criteria](study3_data_eligibility_assessment.md) and [Task 15 decisions](international_candidate_selection.md) without reopening selection. Require six consecutive closed cycles, accounted slots, reliable identities, connected repeated team histories, ordered actual play dates and traceable regulation results. Retain regular points rounds, both Mexican league halves and integral league groups including qualification groups. Exclude knockout, promotion and interdivision ties, separate cups, transitional tournaments, awards, unresolved identities or scores and incomplete abandoned or cancelled games. Keep the dated corrections and exclusions in the original ledger. The five volume flags remain diagnostic. Structural completeness and partial external controls suffice. Independent verification is incomplete. Unknown venues, relocated teams, amended schedules and uncertain resumption or postponement dates limit interpretation. Any material issue stops execution for review.

## Prediction contract for a later task

Use only the frozen [adapters](../src/dixon_coles_modern/models.py) and [diagnostic implementation](../src/dixon_coles_modern/extended_evaluation.py) under penaltyblog 1.13.1. Independent log scoring rates use the team's attack plus opponent defence and an additive home term for the home rate. Sum of attacks equals team count. Dixon–Coles multiplies probabilities at 00, 10, 01 and 11 by 1−λμρ, 1+μρ, 1+λρ and 1−ρ respectively for home and away rates λ and μ. Use library initializations, bounds and gradients, SLSQP, 1,000 iterations and ftol 1e−8 as in the [registry](../results/tables/study3_protocol/model_configuration_registry.csv). No venue reparameterization, outside covariates, alternative distributions, priors or shared ratings.

Fit each configuration independently within a code, once per prediction date, on all eligible earlier dates starting with development. Use corrected dates throughout, ignoring kickoff times. Forecast all fixtures on a day before adding any of its results. Validation expands through earlier validation dates. Test adds all validation and earlier test dates. An unavailable prediction leaves the fixture eligible for subsequent training. Identify every unseen side and preserve model, date, training fingerprint, status and reason including optimization failures. No retries, substitutions, imported strengths or imputation. The primary roster has 19 validation and 26 test fixtures with a previously unseen side, counting a fixture once and excluding Argentina.

Check the raw 20 × 20 grid (0–19 per side) for finite nonnegative cells and total mass in (0, 1 + 1e−6]. Use library normalization. Require finite H/D/A probabilities in [0,1] summing to one with absolute tolerance 1e−10 and zero relative tolerance. Never clip. Invalid predictions remain unavailable. A zero observed probability gives infinite log loss. Stop affected selection or inference for review on nonfinite loss or empty required cohort, without deleting such losses.

## Validation lock

Weight each training fixture by exp(−ξ × age in calendar days from forecast date). Compare 0, 0.0009, 0.0018, 0.0036, 0.005 and 0.007 on identical successful validation IDs across Poisson, unweighted DC and all six weighted fits. Use [select_decay](../src/dixon_coles_modern/evaluation.py) ordering by full-precision validation log loss then smaller ξ for exact ties. Replace historical European partition labels in new metadata with the actual domestic cycle. Check zero-weight-decay versus unweighted DC on common successful predictions with maximum absolute H/D/A difference ≤1e−8 and audit status differences. Stop on disagreement. Half-life is ln(2)/ξ days or infinity at zero. Persist all selections, common IDs and diagnostics before any test fit. Hold ξ fixed throughout testing. No grid revision or selection using test outcomes.
