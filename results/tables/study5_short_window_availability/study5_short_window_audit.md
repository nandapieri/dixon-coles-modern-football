# Study 5 short historical window feasibility audit

## Method

The audit reuses the 38 Task 28 competition IDs and scored candidate match tables. Each observed candidate fixture date is treated as a prediction-date anchor. Training history includes only scored fixtures strictly before that date; same-day fixtures are excluded. Calendar windows use exact date offsets of 3, 6, 12, 18, 24 and 36 months. Expanding history includes every earlier candidate match in the available archive. Match counts and team observations are reported at each fixture-date anchor. No minimum-match threshold is imposed. A team has zero history when it has no prior appearance in that interval.

## Interpretation and recommendations

Across competition-level medians, men's training counts rise from 88 matches and 10 team observations in the 3-month window to 883.5 matches and 67.5 team observations in the 36-month window; women's medians rise from 43.5 and 6.5 to 318 and 45.2. The median zero-history team-slot share across competitions is 1.6% for men's 3-month and 4.4% for women's 3-month windows, falling to 0.8% and 1.1% for 36 months. These are descriptive medians across competition summaries, not pooled player/team eligibility rates.

The all-window candidate intersection contains 54,839 men's fixtures out of a 55,049-fixture union, and 5,795 women's fixtures out of 5,869. Pairwise intersections are retained by gender and competition as well as overall. Short windows create date-dependent cold starts around off-seasons, long competition breaks, and team entry. Use the monthly coverage and date-gap summaries to distinguish recurring off-season patterns from data gaps. The intersection is a candidate common evaluation set, not a model-ready set.

For chronological evaluation, the revised matrix reports actual candidate out-of-sample fixtures, dates and represented cycles by competition and window. All 38 competitions have at least two represented out-of-sample candidate cycles per window in this screen. This supports chronological multi-season evaluation in principle, but the table does not guarantee complete schedules, stable formats, enough team-level observations, or model estimability. Compare all windows on their exact common fixture intersection and preserve window-specific coverage alongside any later score comparison.

## Limitations

The source archives have different historical depth and provider conventions. Study 3/4 candidate curation may omit otherwise available raw rows. The expanding window starts at each archive's first retained scored match, not necessarily the competition's true historical beginning. Fixture-date anchors use every scored candidate date, not an independently reconstructed official calendar. Team IDs are provider canonical IDs when available and source names otherwise; cross-provider identity is not reconciled here. Promotion status is not consistently represented, so zero-history counts identify cold-start teams without attributing the cause. This is a coverage audit only: no model fitting, thresholding, competition selection, data acquisition or protocol freeze occurred.
