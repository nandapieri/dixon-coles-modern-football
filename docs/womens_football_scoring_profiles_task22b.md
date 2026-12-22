# Study 4 revised pretest profiles — Task 22B

These are revised development-only profiles for the Task 22B eligibility windows. The original Task 22 profile tables remain unchanged. The profile method is the existing Study 2/3 match-weighted `scoring_profiles` utility. No validation/test outcome profile or model was produced; profiles had no role in the eligibility review.

| Competition | Development matches | Goals/match | Home goals | Away goals | Home goal advantage | Draws | 0–0 | 1–0 | 0–1 | 1–1 | Combined |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Australia — A-League Women | 108 | 3.22 | 1.73 | 1.49 | +0.24 | 14.81% | 3.70% | 8.33% | 5.56% | 5.56% | 23.15% |
| Brazil — Brasileirão Feminino A1 | 240 | 3.12 | 1.81 | 1.31 | +0.50 | 14.17% | 4.58% | 10.42% | 7.50% | 7.08% | 29.58% |
| England — WSL | 395 | 3.13 | 1.65 | 1.48 | +0.17 | 16.71% | 4.30% | 7.85% | 8.10% | 8.10% | 28.35% |
| Germany — Frauen-Bundesliga | 528 | 3.40 | 1.79 | 1.61 | +0.17 | 14.58% | 3.79% | 9.28% | 7.77% | 5.49% | 26.33% |
| Norway — Toppserien | 486 | 3.15 | 1.77 | 1.38 | +0.39 | 20.16% | 4.73% | 7.82% | 8.44% | 8.85% | 29.84% |
| Spain — Liga F | 1,026 | 3.14 | 1.74 | 1.40 | +0.34 | 19.49% | 4.29% | 8.67% | 6.53% | 10.23% | 29.73% |
| Sweden — Damallsvenskan | 628 | 2.96 | 1.64 | 1.32 | +0.32 | 18.15% | 5.41% | 10.99% | 7.96% | 8.76% | 33.12% |
| USA — NWSL | 252 | 2.56 | 1.42 | 1.14 | +0.27 | 27.38% | 7.54% | 10.71% | 9.92% | 11.51% | 39.68% |

“Combined” is the sum of the four individual scoreline percentages. Between-season sample standard deviations of average total goals are in `between_season_variability.csv`; windows with two development seasons have limited precision. Full per-cycle measures and denominators are in `development_profiles_by_cycle.csv`.

The amended eligibility decision extends Liga F (from five to six cycles) and Damallsvenskan (from four to six cycles), and adds Germany, Norway and Australia. Existing Spain, WSL, NWSL and Brazil profile values remain based on their same Task 22 development periods. The revised profile tables are kept under `results/tables/womens_football_scoring_profiles/task22b/` so the earlier Task 22 results remain available and unchanged.
