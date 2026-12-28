# Study 5 historical data availability audit

## Scope and method

This inventory reuses the Studies 3 and 4 frozen competition universes and processed candidate tables. It does not acquire data or fit models. Men's availability is limited to the Study 3 candidate archive; women's availability uses the Study 4 candidate archive and the Task 22B cycle audit. A cycle is counted complete only where the existing audit supplies expected fixture counts and retained scored rows meet them, or where the men's cycle is part of the frozen Study 3 split. Other observed cycles remain unverified.

## Findings

The competition-level CSV records observed dates, cycle IDs, match counts, scored counts, complete cycles, incomplete/unverified cycles and calendar-year runs separately for men and women. The window matrix screens 1, 2, 3, 5 and 10 season histories. The evaluation matrix screens 2–5 rolling-origin folds using a minimum of one complete training cycle plus one evaluation cycle per fold. These are coverage screens, not model feasibility guarantees.

Study 3 men's data are intentionally recent and typically provide only four development cycles plus validation and test; this supports shorter windows, while a 10-season design is generally outside the archive. Women's histories vary substantially: some Task 22B competitions have several audited complete cycles, while others have only a few. The underlying candidate data are provider-specific and cannot be treated as a harmonized 38-competition panel.

## Design recommendations

1. Start Study 5 with a descriptive eligibility screen based on contiguous complete seasons and source-specific schedule reconciliation.
2. Compare window lengths only on the intersection of identical out-of-sample fixture keys, with the same forecast dates and evaluation seasons for every window. The present matrix flags potential coverage only; it does not calculate fixture intersections.
3. Keep men’s and women’s coverage summaries separate. Report format changes, pandemic seasons, promotion/relegation stages, incomplete schedules and provider limits before choosing any experimental cohort.
4. Treat 10-year windows as a likely acquisition requirement for most current Studies 1–4 cohorts. Additional historical data acquisition is outside this audit and remains necessary if a 10-year comparison is a central objective.
5. Do not select competitions or freeze protocol from these aggregate screens. Manual review of cycle calendars, source revisions, match status and repeated/renamed teams remains required.

## Limitations

Processed candidates are curated and may exclude rows present in raw sources. Men’s archived candidates are not a full historical census. Women’s expected fixture schedules are not independently verified in all sources. “Contiguous” currently describes calendar years represented in the available match rows, not proof that all intervening competition cycles are complete. Rolling-origin fold feasibility is an upper-bound screen and does not guarantee enough warm-up matches, stable competition formats, or identical fixture intersections.
