"""Create a read-only historical availability inventory for Study 5."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/tables/study5_historical_availability"


def runs(values):
    vals = sorted(set(values))
    if not vals:
        return []
    out, start, prev = [], vals[0], vals[0]
    for x in vals[1:]:
        if x != prev + 1:
            out.append((start, prev))
            start = x
        prev = x
    out.append((start, prev))
    return out


def main():
    men = pd.read_csv(ROOT / "data/processed/international_matches_candidates.csv", low_memory=False)
    euro = pd.read_csv(ROOT / "data/processed/matches_extended.csv", low_memory=False)
    women = pd.read_csv(ROOT / "data/processed/womens_matches_candidates.csv", low_memory=False)
    sample = pd.read_csv(ROOT / "results/tables/study3_protocol/frozen_competition_sample.csv")
    european_splits = pd.read_csv(ROOT / "results/tables/extended_evaluation/data_split_summary.csv")
    wm = pd.read_csv(ROOT / "results/tables/womens_football_scoring_profiles/task22b/candidate_cycle_audit.csv")
    # These are the already frozen Studies 3 and 4 competition universes; IDs
    # retain the source code where one exists.
    rows = []
    international_codes = set(men.code.dropna().astype(str))
    # Studies 1–2's ten European competitions precede the Study 3 international expansion.
    euro = euro[~euro.division.astype(str).isin(international_codes)].copy()
    euro_codes = {"E0", "SP1", "D1", "I1", "F1", "SP2", "I2", "P1", "E2", "N1", "D2"}
    euro = euro[euro.division.astype(str).isin(euro_codes)]
    euro["cycle_key"] = euro.source_season.astype(str)
    for (div, comp, country), g in euro.groupby(["division", "competition", "country"], dropna=False):
        g["date"] = pd.to_datetime(g.date, errors="coerce")
        score = g[["full_time_home_goals", "full_time_away_goals"]].apply(pd.to_numeric, errors="coerce").notna().all(axis=1)
        cyc = g.groupby("cycle_key").size()
        complete = g.groupby("cycle_key").apply(lambda z: int(z[["full_time_home_goals", "full_time_away_goals"]].apply(pd.to_numeric, errors="coerce").notna().all(axis=1).sum()))
        split = european_splits[european_splits.league.eq(div)]
        complete_ids = sorted(set(split.periods.astype(str).str.split(r" \| ").explode().tolist())) if len(split) else []
        complete_ids = [x for x in complete_ids if x in set(cyc.index.astype(str))]
        dates = g.date.dropna()
        ys = sorted(dates.dt.year.unique().tolist())
        rows.append(dict(gender="men", competition_code=str(div), competition=comp, jurisdiction=country,
            source="matches_extended Study 1–2 Europe", earliest_date=dates.min().date().isoformat() if len(dates) else "",
            latest_date=dates.max().date().isoformat() if len(dates) else "", observed_cycles=len(cyc), complete_cycles=len(complete_ids),
            complete_cycle_ids=";".join(complete_ids), incomplete_or_unverified_cycle_ids=";".join(x for x in cyc.index.astype(str) if x not in complete_ids),
            complete_cycle_matches=sum(int(complete.get(x, 0)) for x in complete_ids),
            observed_matches=len(g), scored_matches=int(score.sum()), calendar_year_runs=";".join(f"{a}-{b}" if a!=b else str(a) for a,b in runs(ys)),
            contiguous_calendar_year_run_count=len(runs(ys)), completeness_basis="season rows preserved; no independent complete-cycle audit located",
            limitations="Historical raw match rows exist; cycle completeness and season boundary need source audit"))
    for gender, frame, cycle_col, date_col, goals in [
        ("men", men, "competitive_cycle_id", "match_date", ("regulation_home_goals", "regulation_away_goals")),
        ("women", women, "candidate_cycle", "date", ("home_goals", "away_goals")),
    ]:
        if gender == "men":
            groups = [(r.code, r.competition, r.jurisdiction, frame[frame.code.eq(r.code)])
                      for r in sample.itertuples() if r.role == "primary"]
        else:
            groups = [(c, n, country, frame[frame.competition_code.eq(c)]) for c,n,country in frame[["competition_code","candidate_competition","country"]].drop_duplicates().itertuples(index=False,name=None)]
        for code, name, country, g in groups:
            g = g.copy()
            g[cycle_col] = g[cycle_col].astype(str)
            g[date_col] = pd.to_datetime(g[date_col], errors="coerce")
            g = g[g[cycle_col].ne("nan")]
            cycles=[]
            for cyc, x in g.groupby(cycle_col, sort=False):
                scored = x[list(goals)].apply(pd.to_numeric, errors="coerce").notna().all(axis=1)
                n = len(x); ns = int(scored.sum())
                cycles.append((cyc, x, n, ns))
            if not cycles:
                continue
            # Women use documented expected fixture counts where available.
            expected_map = {}
            if gender == "women":
                wa = wm[wm.competition.eq(name)]
                expected_map = {str(r.cycle): int(r.expected_regular_fixtures) for r in wa.itertuples() if pd.notna(r.expected_regular_fixtures)}
            complete, partial = [], []
            for cyc,x,n,ns in cycles:
                expected = expected_map.get(cyc)
                if expected is not None and ns >= expected:
                    complete.append(cyc)
                elif gender == "men":
                    # Study 3's frozen lists define the cycles used in each split.
                    frozen = sample[sample.code.eq(code)]
                    listed = set()
                    for col in ("development", "validation", "test"):
                        for item in frozen[col].fillna("").astype(str):
                            listed.update(item.split())
                    if cyc in listed:
                        complete.append(cyc)
                    else:
                        partial.append(cyc)
                else:
                    partial.append(cyc)
            dates = g[date_col].dropna()
            years = sorted(dates.dt.year.unique().tolist())
            run_text = ";".join(f"{a}-{b}" if a != b else str(a) for a,b in runs(years))
            rows.append(dict(gender=gender, competition_code=code, competition=name, jurisdiction=country,
                source="international_candidates" if gender=="men" else "women_candidates",
                earliest_date=dates.min().date().isoformat() if len(dates) else "", latest_date=dates.max().date().isoformat() if len(dates) else "",
                observed_cycles=len(cycles), complete_cycles=len(complete), complete_cycle_ids=";".join(complete),
                incomplete_or_unverified_cycle_ids=";".join(partial), complete_cycle_matches=sum(ns for cyc,x,n,ns in cycles if cyc in complete),
                observed_matches=len(g), scored_matches=int(g[list(goals)].apply(pd.to_numeric,errors="coerce").notna().all(axis=1).sum()),
                calendar_year_runs=run_text, contiguous_calendar_year_run_count=len(runs(years)),
                completeness_basis="women expected fixtures in Task 22B audit; otherwise unverified" if gender=="women" else "Study 3 frozen split cycles; archive limited to Study 3 candidates",
                limitations="Cycles are provider-reported; schedule completeness, historical gaps, and format changes need source-level review"))
    inv = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    inv.to_csv(OUT / "competition_availability.csv", index=False)
    win=[]
    for r in inv.itertuples():
        for n in (1,2,3,5,10):
            feasible = r.complete_cycles >= n
            win.append(dict(gender=r.gender,competition_code=r.competition_code,competition=r.competition,training_window_years=n,
                feasible_from_available_complete_cycles=feasible,complete_seasons_available=r.complete_cycles,
                same_fixture_comparison_possible=feasible and bool(r.latest_date), status="feasible" if feasible else "insufficient complete cycles",
                note="Feasibility is historical coverage only; no model fit or final eligibility decision."))
    pd.DataFrame(win).to_csv(OUT / "window_feasibility.csv",index=False)
    ev=[]
    for r in inv.itertuples():
        for window in (1,2,3,5,10):
            for folds in (2,3,4,5):
                required = window + folds
                possible = r.complete_cycles >= required
                ev.append(dict(gender=r.gender,competition_code=r.competition_code,competition=r.competition,
                    training_window_years=window,rolling_origin_evaluation_folds=folds,
                    feasible_from_complete_cycles=possible,minimum_complete_cycles_required=required,
                    out_of_sample_evaluation="possible in principle" if possible else "insufficient seasons",
                    identical_fixtures_across_windows="candidate only; requires keyed intersection",
                    note="Training-window-specific common fixture intersection not computed in this availability screen."))
    pd.DataFrame(ev).to_csv(OUT / "evaluation_feasibility.csv",index=False)
    report = """# Study 5 historical data availability audit\n\n## Scope and method\n\nThis inventory reuses the Studies 3 and 4 frozen competition universes and processed candidate tables. It does not acquire data or fit models. Men's availability is limited to the Study 3 candidate archive; women's availability uses the Study 4 candidate archive and the Task 22B cycle audit. A cycle is counted complete only where the existing audit supplies expected fixture counts and retained scored rows meet them, or where the men's cycle is part of the frozen Study 3 split. Other observed cycles remain unverified.\n\n## Findings\n\nThe competition-level CSV records observed dates, cycle IDs, match counts, scored counts, complete cycles, incomplete/unverified cycles and calendar-year runs separately for men and women. The window matrix screens 1, 2, 3, 5 and 10 season histories. The evaluation matrix screens 2–5 rolling-origin folds using a minimum of one complete training cycle plus one evaluation cycle per fold. These are coverage screens, not model feasibility guarantees.\n\nStudy 3 men's data are intentionally recent and typically provide only four development cycles plus validation and test; this supports shorter windows, while a 10-season design is generally outside the archive. Women's histories vary substantially: some Task 22B competitions have several audited complete cycles, while others have only a few. The underlying candidate data are provider-specific and cannot be treated as a harmonized 38-competition panel.\n\n## Design recommendations\n\n1. Start Study 5 with a descriptive eligibility screen based on contiguous complete seasons and source-specific schedule reconciliation.\n2. Compare window lengths only on the intersection of identical out-of-sample fixture keys, with the same forecast dates and evaluation seasons for every window. The present matrix flags potential coverage only; it does not calculate fixture intersections.\n3. Keep men’s and women’s coverage summaries separate. Report format changes, pandemic seasons, promotion/relegation stages, incomplete schedules and provider limits before choosing any experimental cohort.\n4. Treat 10-year windows as a likely acquisition requirement for most current Studies 1–4 cohorts. Additional historical data acquisition is outside this audit and remains necessary if a 10-year comparison is a central objective.\n5. Do not select competitions or freeze protocol from these aggregate screens. Manual review of cycle calendars, source revisions, match status and repeated/renamed teams remains required.\n\n## Limitations\n\nProcessed candidates are curated and may exclude rows present in raw sources. Men’s archived candidates are not a full historical census. Women’s expected fixture schedules are not independently verified in all sources. “Contiguous” currently describes calendar years represented in the available match rows, not proof that all intervening competition cycles are complete. Rolling-origin fold feasibility is an upper-bound screen and does not guarantee enough warm-up matches, stable competition formats, or identical fixture intersections.\n"""
    (OUT / "study5_historical_availability_audit.md").write_text(report)

if __name__ == "__main__":
    main()
