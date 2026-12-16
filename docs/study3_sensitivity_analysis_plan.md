# Study 3 · Prespecified sensitivity analyses

The [registry](../results/tables/study3_protocol/sensitivity_analysis_registry.csv) lists the reference analysis and variants. Vary one condition at a time. Report changes in coverage, composition, pooled gains, H1–H6 estimates and uncertainty where defined. Never replace the primary result with a more favorable variant.

## Reuse frozen predictions

Keep all 19 as reference. Separately omit the five flagged leagues (K2, QAT, UAE, IND, AUS), India alone for its shortened test, and the second tiers (BRB, J2, K2). Omit one competition, one jurisdiction and one inventory region in turn. Use each multinational league once. Brazil, Japan and South Korea each share a jurisdiction across two tiers. Preserve the A-League inventory classification of Oceania.

Use the three-model intersection and separately restrict each comparison to leagues with ≥95% test pair coverage. Examine coverage versus gains by scatter and descriptive correlations. Compare available and missing fixture dates, stages, venue contexts, prior appearances, unseen teams and retrospective result characteristics. Do not recover missing probabilities. For B repeat H5 and H6 among strictly positive selected decay values. Zero remains in the primary sample.

Restrict test only to fixtures with unknown venue context (no specific context flag) and separately remove final championship, qualification and relegation groups. All neutrality labels remain unknown. Report unchanged samples explicitly. These restrictions cannot measure the effect of removing training disruptions.

## Dependence and calendar

Compare match and equal-league weighting with equal jurisdiction weighting. Average features and league gains separately within each jurisdiction before unweighted jurisdiction analysis. For clustered intervals draw 16 jurisdictions with replacement 10,000 times, taking every league row of each selected jurisdiction with its multiplicity. Recompute pooled estimands and associations on replicated rows. Retain the original number of clusters for each subset.

Use Monday 26 August 2024, the Monday of the earliest primary test week, as common origin. For k = 1, 2, 4 form nonoverlapping blocks by floor((date − origin in days)/(7k)). Retain partial occupied blocks. Repeat independent resampling for two and four weeks. For each k also draw the sorted union of occupied block IDs with replacement, drawing its original length and sharing that index sequence across all competitions. Missing league-block combinations contribute zero counts and sums. If a required denominator vanishes, omit that draw for the affected statistic and report the count. Mark an empty distribution infeasible. Synchronization only captures dependence during actual overlap.

The latest first test date is 6 March 2026 (China), after the earliest last test date of 12 May 2025 (Morocco). The intersection is empty even before prediction failures. No all-league common-date restriction is feasible. Do not manufacture a calendar-aligned subset.

## Alternative fits reserved for approved future work

Apply the following edits to the frozen candidate rows only. Keep all other leagues unchanged. Keep original cycle endpoints, validation and test assignments. Never backfill from earlier seasons.

|Variant|Records removed or changed|
|---|---|
|Pandemic schedule proxy|Remove development cycle starting in 2020 for all such starters, first two cycles for MAR and 2021 for CHN. Leave BRA unchanged.|
|Centralised|Remove venue_context centralised and Orlando_hub throughout.|
|Relocation and special rounds|Remove possible_relocation and Unite_round throughout.|
|Regular points scope|Remove championship, qualification_group and relegation_group throughout. Keep first-phase groups.|
|China|Drop 2021 and 2022 together.|
|MLS|Drop 2020 only.|
|Korea|Drop 2020 in K1 and K2.|
|Japan|Drop interrupted 2020 in J1 and J2.|
|Thailand|Drop extended 2020/21.|
|Sangmu continuity|Within K1 rename Sangju Sangmu to Gimcheon Sangmu FC on both sides. Never transfer K2 data.|

These are reduced-history or altered-scope checks. Require at least two retained development cycles, repeated appearances for every development club, connected development and retained cycle schedules, no double bookings, positive median prior appearances at each later cycle opening and nonempty common validation and test cohorts. Mark a failed variant infeasible for the affected league, identify it and avoid presenting a changed roster as a matched comparison. Rebuild pre-test features, date histories and unseen flags. Refit all configurations for affected codes with the same optimizer and grid. Reselect decay on that variant’s eight-way validation intersection only, freeze it and evaluate retained test dates chronologically including earlier retained test outcomes. Report within-variant paired estimates and compare with primary predictions on intersecting test IDs. Keep separate caches, manifests and outputs. No variant is fitted during protocol preparation.
