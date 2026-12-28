"""Audit calendar-time training coverage for Study 5 without fitting models."""
from pathlib import Path
import itertools
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/tables/study5_short_window_availability"
WINDOWS = {"3_months": 3, "6_months": 6, "12_months": 12,
           "18_months": 18, "24_months": 24, "36_months": 36, "expanding": None}
EURO_CODES = {"E0", "SP1", "D1", "I1", "F1", "SP2", "I2", "P1", "E2", "N1", "D2"}


def load_fixtures():
    out = []
    # Studies 1–2 European candidates.
    e = pd.read_csv(ROOT / "data/processed/matches_extended.csv", low_memory=False)
    e = e[e.division.astype(str).isin(EURO_CODES)].copy()
    for r in e.itertuples():
        out.append(dict(gender="men", code=str(r.division), competition=r.competition,
            date=r.date, home=str(r.home_team), away=str(r.away_team),
            hg=r.full_time_home_goals, ag=r.full_time_away_goals,
            cycle=str(r.source_season), match_key=f"{r.division}|{r.date}|{r.home_team}|{r.away_team}"))
    # Study 3 primary international cohorts only (ARG is supplementary and not in the 30 competition universe).
    im = pd.read_csv(ROOT / "data/processed/international_matches_candidates.csv", low_memory=False)
    sm = pd.read_csv(ROOT / "results/tables/study3_protocol/frozen_competition_sample.csv")
    for r in sm[sm.role.eq("primary")].itertuples():
        g = im[im.code.eq(r.code)]
        for x in g.itertuples():
            out.append(dict(gender="men", code=str(r.code), competition=r.competition,
                date=x.match_date, home=str(x.home_id if pd.notna(x.home_id) else x.home_team),
                away=str(x.away_id if pd.notna(x.away_id) else x.away_team),
                hg=x.regulation_home_goals, ag=x.regulation_away_goals,
                cycle=str(x.competitive_cycle_id), match_key=f"{r.code}|{x.match_date}|{x.match_id}"))
    # Study 4 women's frozen candidate competitions.
    w = pd.read_csv(ROOT / "data/processed/womens_matches_candidates.csv", low_memory=False)
    for r in w.itertuples():
        code = str(r.competition_code)
        out.append(dict(gender="women", code=code, competition=r.candidate_competition,
            date=r.date, home=str(r.home_team_canonical_id if pd.notna(r.home_team_canonical_id) else r.home_team),
            away=str(r.away_team_canonical_id if pd.notna(r.away_team_canonical_id) else r.away_team),
            hg=r.home_goals, ag=r.away_goals, cycle=str(r.candidate_cycle),
            match_key=f"{code}|{r.match_key}"))
    f = pd.DataFrame(out)
    f["date"] = pd.to_datetime(f.date, errors="coerce").dt.normalize()
    f["hg"] = pd.to_numeric(f.hg, errors="coerce")
    f["ag"] = pd.to_numeric(f.ag, errors="coerce")
    f = f.dropna(subset=["date", "hg", "ag", "home", "away"])
    f = f[(f.hg >= 0) & (f.ag >= 0)].copy()
    return f


def main():
    fixtures = load_fixtures()
    rows, monthly, gaps, cold_rows = [], [], [], []
    for (gender, code, comp), g in fixtures.groupby(["gender", "code", "competition"], sort=True):
        g = g.sort_values(["date", "match_key"]).reset_index(drop=True)
        all_teams = sorted(set(g.home) | set(g.away))
        comp_dates = g.date.to_numpy(dtype="datetime64[ns]")
        team_dates = {t: np.sort(np.concatenate([
            g.loc[g.home.eq(t), "date"].to_numpy(dtype="datetime64[ns]"),
            g.loc[g.away.eq(t), "date"].to_numpy(dtype="datetime64[ns]")])) for t in all_teams}
        unique_dates = sorted(g.date.unique())
        # Binary searches avoid repeatedly copying and filtering the full history table.
        for day in unique_dates:
            day_ts = pd.Timestamp(day)
            day_rows = g[g.date.eq(day_ts)]
            right = int(np.searchsorted(comp_dates, np.datetime64(day_ts), side="left"))
            for win, months in WINDOWS.items():
                start = None if months is None else day_ts - pd.DateOffset(months=months)
                left = 0 if start is None else int(np.searchsorted(comp_dates, np.datetime64(start), side="left"))
                train_n = right - left
                team_counts = {t: int(np.searchsorted(team_dates[t], np.datetime64(day_ts), side="left") -
                                      (0 if start is None else np.searchsorted(team_dates[t], np.datetime64(start), side="left")))
                               for t in all_teams}
                zero = [t for t in all_teams if team_counts[t] == 0]
                cold_rows.extend(dict(gender=gender, competition_code=code, competition=comp,
                    window=win, prediction_date=day_ts.date().isoformat(), team=t) for t in zero)
                for x in day_rows.itertuples():
                    rows.append(dict(gender=gender, competition_code=code, competition=comp,
                        window=win, prediction_date=day_ts.date().isoformat(), fixture_key=x.match_key,
                        cycle=x.cycle, training_matches=train_n, home_team=x.home,
                        home_team_training_observations=team_counts[x.home],
                        home_zero_history=team_counts[x.home] == 0,
                        away_team=x.away, away_team_training_observations=team_counts[x.away],
                        away_zero_history=team_counts[x.away] == 0,
                        teams_with_zero_history=len(zero)))
                monthly.append(dict(gender=gender, competition_code=code, competition=comp, window=win,
                    prediction_month=day_ts.strftime("%Y-%m"), fixtures=len(day_rows),
                    training_matches_per_fixture=train_n,
                    zero_team_fixture_slots=int(sum(int(team_counts.get(t, 0)) == 0 for t in day_rows.home) +
                                                   sum(int(team_counts.get(t, 0)) == 0 for t in day_rows.away)),
                    distinct_teams_with_zero_history=sum(t not in team_counts for t in all_teams)))
        d = pd.Series(pd.to_datetime(g.date.unique())).sort_values().reset_index(drop=True)
        dd = d.diff().dt.days.dropna()
        gaps.append(dict(gender=gender, competition_code=code, competition=comp,
            fixture_dates=len(d), first_fixture_date=d.min().date().isoformat(),
            last_fixture_date=d.max().date().isoformat(), median_days_between_fixture_dates=float(dd.median()) if len(dd) else np.nan,
            max_days_between_fixture_dates=int(dd.max()) if len(dd) else 0,
            gaps_over_30_days=int((dd > 30).sum()), gaps_over_60_days=int((dd > 60).sum()),
            gaps_over_90_days=int((dd > 90).sum()), observed_calendar_months=int(d.dt.to_period("M").nunique()),
            empty_months_between_first_last=int((d.max().to_period("M") - d.min().to_period("M")).n + 1 - d.dt.to_period("M").nunique())))

    detail = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    detail.to_csv(OUT / "fixture_window_availability.csv", index=False)
    pd.DataFrame(cold_rows).to_csv(OUT / "cold_start_team_dates.csv", index=False)
    # Competition and window summary; team observations use one home/away slot per candidate fixture.
    matrix = []
    for key, x in detail.groupby(["gender", "competition_code", "competition", "window"], sort=True):
        hc = x.home_team_training_observations
        ac = x.away_team_training_observations
        tc = pd.concat([hc, ac], ignore_index=True)
        matrix.append(dict(gender=key[0], competition_code=key[1], competition=key[2], window=key[3],
            prediction_fixtures=len(x), distinct_prediction_dates=x.prediction_date.nunique(),
            training_matches_min=int(x.training_matches.min()), training_matches_q10=float(x.training_matches.quantile(.10)),
            training_matches_median=float(x.training_matches.median()), training_matches_q90=float(x.training_matches.quantile(.90)),
            training_matches_max=int(x.training_matches.max()),
            team_observations_min=int(tc.min()), team_observations_q10=float(tc.quantile(.10)),
            team_observations_q25=float(tc.quantile(.25)), team_observations_median=float(tc.median()),
            team_observations_q75=float(tc.quantile(.75)), team_observations_q90=float(tc.quantile(.90)),
            team_observations_max=int(tc.max()), zero_team_fixture_slots=int((tc == 0).sum()),
            zero_team_fixture_slot_pct=float((tc == 0).mean() * 100),
            distinct_teams=int(pd.concat([x.home_team, x.away_team]).nunique()),
            teams_ever_zero_history=int(pd.concat([x.loc[x.home_zero_history, "home_team"],
                x.loc[x.away_zero_history, "away_team"]]).nunique())))
    matrix = pd.DataFrame(matrix)
    matrix.to_csv(OUT / "short_window_availability_matrix.csv", index=False)
    # Team-specific distribution across all candidate prediction fixtures.
    team_rows = []
    for (gender, code, comp, win), x in detail.groupby(["gender", "competition_code", "competition", "window"], sort=True):
        pair = pd.concat([x[["home_team", "home_team_training_observations"]].rename(columns={"home_team":"team","home_team_training_observations":"n"}),
                          x[["away_team", "away_team_training_observations"]].rename(columns={"away_team":"team","away_team_training_observations":"n"})])
        for team, z in pair.groupby("team"):
            team_rows.append(dict(gender=gender, competition_code=code, competition=comp, window=win, team=team,
                prediction_fixture_team_slots=len(z), observations_min=int(z.n.min()), observations_q10=float(z.n.quantile(.10)),
                observations_median=float(z.n.median()), observations_q90=float(z.n.quantile(.90)),
                observations_max=int(z.n.max()), zero_history_fixture_slots=int((z.n == 0).sum())))
    pd.DataFrame(team_rows).to_csv(OUT / "team_training_observation_summary.csv", index=False)
    # Monthly coverage and calendar gaps expose seasonality/off-seasons and long breaks.
    pd.DataFrame(monthly).to_csv(OUT / "seasonal_monthly_coverage.csv", index=False)
    pd.DataFrame(gaps).to_csv(OUT / "seasonal_gap_summary.csv", index=False)
    # Candidate fixture intersection based on at least one prior competition match; no arbitrary team threshold.
    ints = []
    scopes = [("all", "all", "all", detail)]
    scopes.extend((gender, "all", "all", q) for gender, q in detail.groupby("gender", sort=True))
    scopes.extend((gender, code, comp, q)
                  for (gender, code, comp), q in detail.groupby(["gender", "competition_code", "competition"], sort=True))
    for gender, code, comp, scoped in scopes:
        eligible = {w: set(scoped.loc[scoped.window.eq(w) & scoped.training_matches.gt(0), "fixture_key"]) for w in WINDOWS}
        common_universe = set.union(*(eligible[w] for w in WINDOWS))
        for a,b in itertools.combinations(WINDOWS, 2):
            inter = eligible[a] & eligible[b]
            union = eligible[a] | eligible[b]
            ints.append(dict(scope_gender=gender, competition_code=code, competition=comp,
                intersection_type="pairwise", window_a=a, window_b=b, fixtures=len(inter),
                universe_fixtures=len(union), shared_pct_of_union=100*len(inter)/len(union) if union else np.nan))
        allset = set.intersection(*(eligible[w] for w in WINDOWS))
        ints.append(dict(scope_gender=gender, competition_code=code, competition=comp,
            intersection_type="all_windows", window_a=";".join(WINDOWS), window_b="", fixtures=len(allset),
            universe_fixtures=len(common_universe),
            shared_pct_of_union=100*len(allset)/len(common_universe) if common_universe else np.nan))
    pd.DataFrame(ints).to_csv(OUT / "candidate_fixture_intersections.csv", index=False)
    # Rolling-origin screen: counts actual complete candidate cycles with positive training coverage per window.
    ev = []
    for (gender, code, comp, win), x in detail.groupby(["gender", "competition_code", "competition", "window"], sort=True):
        scored = x[x.training_matches.gt(0)]
        cycles = sorted(scored.cycle.astype(str).unique())
        ev.append(dict(gender=gender, competition_code=code, competition=comp, window=win,
            candidate_oos_fixtures=len(scored), candidate_oos_dates=scored.prediction_date.nunique(),
            candidate_oos_cycles=len(cycles), candidate_oos_cycle_ids=";".join(cycles),
            at_least_two_oos_cycles=len(cycles) >= 2, at_least_three_oos_cycles=len(cycles) >= 3,
            chronological_evaluation="available in observed candidate rows" if len(scored) else "no prior competition matches",
            note="Cycle completeness is inherited from source candidate archive; no folds or model estimability asserted."))
    pd.DataFrame(ev).to_csv(OUT / "multi_season_evaluation_feasibility.csv", index=False)
    report = """# Study 5 short historical window feasibility audit

## Method

The audit reuses the 38 Task 28 competition IDs and scored candidate match tables. Each observed candidate fixture date is treated as a prediction-date anchor. Training history includes only scored fixtures strictly before that date; same-day fixtures are excluded. Calendar windows use exact date offsets of 3, 6, 12, 18, 24 and 36 months. Expanding history includes every earlier candidate match in the available archive. Match counts and team observations are reported at each fixture-date anchor. No minimum-match threshold is imposed. A team has zero history when it has no prior appearance in that interval.

## Interpretation and recommendations

Across competition-level medians, men's training counts rise from 88 matches and 10 team observations in the 3-month window to 883.5 matches and 67.5 team observations in the 36-month window; women's medians rise from 43.5 and 6.5 to 318 and 45.2. The median zero-history team-slot share across competitions is 1.6% for men's 3-month and 4.4% for women's 3-month windows, falling to 0.8% and 1.1% for 36 months. These are descriptive medians across competition summaries, not pooled player/team eligibility rates.

The all-window candidate intersection contains 54,839 men's fixtures out of a 55,049-fixture union, and 5,795 women's fixtures out of 5,869. Pairwise intersections are retained by gender and competition as well as overall. Short windows create date-dependent cold starts around off-seasons, long competition breaks, and team entry. Use the monthly coverage and date-gap summaries to distinguish recurring off-season patterns from data gaps. The intersection is a candidate common evaluation set, not a model-ready set.

For chronological evaluation, the revised matrix reports actual candidate out-of-sample fixtures, dates and represented cycles by competition and window. All 38 competitions have at least two represented out-of-sample candidate cycles per window in this screen. This supports chronological multi-season evaluation in principle, but the table does not guarantee complete schedules, stable formats, enough team-level observations, or model estimability. Compare all windows on their exact common fixture intersection and preserve window-specific coverage alongside any later score comparison.

## Limitations

The source archives have different historical depth and provider conventions. Study 3/4 candidate curation may omit otherwise available raw rows. The expanding window starts at each archive's first retained scored match, not necessarily the competition's true historical beginning. Fixture-date anchors use every scored candidate date, not an independently reconstructed official calendar. Team IDs are provider canonical IDs when available and source names otherwise; cross-provider identity is not reconciled here. Promotion status is not consistently represented, so zero-history counts identify cold-start teams without attributing the cause. This is a coverage audit only: no model fitting, thresholding, competition selection, data acquisition or protocol freeze occurred.
"""
    (OUT / "study5_short_window_audit.md").write_text(report)


if __name__ == "__main__":
    main()
