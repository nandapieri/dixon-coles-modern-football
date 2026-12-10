# Geographical scope of the Dixon–Coles studies

## Research sequence

1. **Study 1 evaluated the original five leagues.** The Premier League, La Liga, Bundesliga, Serie A and Ligue 1 were used to compare Independent Poisson, unweighted Dixon–Coles and time-weighted Dixon–Coles. The extension was designed to examine why gains varied across scoring environments by sampling a wider range of observed low-score frequencies. [Original evaluation](multi_league_results.md)
2. **Task 10 profiled 23 competitions.** The profile covered 22 European competitions and Argentina, with 49,570 historical matches and 41,415 pre-test matches. The original five served as references. Among other eligible European competitions, the shortlist took two high, two low and two intermediate four-scoreline frequencies. Argentina added a different calendar and tournament structure. [Scoring profiles and selection](scoring_profile_analysis.md)
3. **Task 11 evaluated 12 competitions.** The evaluation retained the original five and added six European competitions plus Argentina. The completed 12-competition Task 12 analysis compared predictive gains with pre-test features and examined the Argentine case alongside selected European contrasts. [Extended evaluation](extended_model_evaluation.md) · [Task 12 analysis](cross_league_analysis.md)
4. **Task 12B fixes Study 2’s scope to European football.** The decision was made after Task 11 had finished, while Task 12 was underway, and after initial model performance had been examined. The 11-to-1 geographical imbalance and the plan for a separate international study motivated the change. Argentina’s predictive results were not a selection criterion. The decision was made with prior exposure to the data and results. It has no preregistered or independent-validation status.
5. **Study 3 will investigate international generalization.** Argentine data, forecasts, diagnostics and the original case study are retained with the 12-competition archive. Argentina has already been evaluated and is an examined case for Study 3. It cannot serve as untouched external validation. Before inspecting model performance in additional non-European competitions, Study 3 should specify its hypotheses, competition selection criteria and evaluation methodology. [Archived Argentine case study](cross_league_analysis.md#argentina)

## Fixed Study 2 sample

| Country | Competition | Stage |
| --- | --- | --- |
| England | Premier League | Original |
| Spain | La Liga | Original |
| Germany | Bundesliga | Original |
| Italy | Serie A | Original |
| France | Ligue 1 | Original |
| Spain | Segunda División | Extension |
| Italy | Serie B | Extension |
| Portugal | Primeira Liga | Extension |
| England | League One | Extension |
| Netherlands | Eredivisie | Extension |
| Germany | 2. Bundesliga | Extension |

The sample comprises 11 competitions across seven countries, with five original competitions and six extensions. The supplementary geographical comparison documents the effect of this scope choice. The sample is fixed regardless of those results.

## Hypothesis hierarchy

The original primary hypothesis remains that Dixon–Coles improves more over Independent Poisson where low-score outcomes are more frequent. The primary feature is the pre-test percentage of 0–0, 1–0, 0–1 and 1–1 outcomes. The primary outcome is the 2025/26 pairwise Comparison A log loss gain. Scoring intensity remains a related original question. Rho and Poisson residual relationships are secondary and exploratory because they followed inspection of Task 11 results. Temporal weighting is a separate secondary question. The original five competitions were examined before the extension was designed, and the six new competitions’ results were available before the scope refinement. [European analysis and Task 13 handover](european_cross_league_analysis.md)
