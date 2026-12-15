"""Fixture-level diagnostics for the two North American stage cutoffs."""
from collections import Counter
import pandas as pd


def boundaries(d):
    data = d[d.code.isin(["MEX","USA"]) & d.source.eq("FD") & d.cycle_year.ge(2020)]
    for (code,cycle,tournament), g in data.groupby(["code","competitive_cycle_id","tournament"]):
        regular = g[g.competition_stage.eq("regular")]
        if regular.empty:
            continue
        post = g[g.competition_stage.eq("postseason")]
        pairs = Counter(tuple(sorted(pair)) for pair in zip(regular.home_team,regular.away_team))
        degree = Counter(regular.home_team)+Counter(regular.away_team)
        need = 17 if code=="MEX" else 34
        bad = {name for name,n in degree.items() if n!=need}
        yield dict(code=code,cycle=cycle,tournament=tournament,regular_slots=len(regular),
                   clubs=len(degree),clubs_off_target=len(bad),min_games=min(degree.values()),
                   max_games=max(degree.values()),last_regular=regular.match_date.max(),
                   first_postseason=post.match_date.min(),postseason_rows=len(post),
                   late_candidates=sum((h in bad and a in bad) or
                                       (code=="MEX" and tuple(sorted((h,a))) not in pairs)
                                       for h,a in zip(post.home_team,post.away_team)),
                   method="local date bracket and unordered pairs" if code=="MEX" else "Decision Day and club workload")


def rescheduled(d):
    a = d[d.source.eq("HF") & d.api_id.ne("")]
    for row in a[a.match_status.eq("PST")].itertuples():
        candidates = a[(a.code==row.code)&(a.home_team==row.home_team)&(a.away_team==row.away_team)&
                       (a.cycle_year==row.cycle_year)&(a.match_date>row.match_date)&(a.match_status=="FT")]
        yield dict(code=row.code,cycle=row.competitive_cycle_id,locator=row.locator,
                   scheduled=row.match_date,possible_replacement=" ".join(candidates.match_date),
                   replacement_ids=" ".join(candidates.locator),status="review" if len(candidates) else "unresolved")


def conflicts(d):
    g = d[d.match_status.isin(["reported","FT"]) & ~d["flags"].str.contains("untrusted_league_link")]
    matches = g[g.primary_source].merge(g[~g.primary_source], on=["code","match_date","home_team","away_team"])
    different = (pd.to_numeric(matches.raw_hg_x,errors="coerce")!=pd.to_numeric(matches.raw_hg_y,errors="coerce")) | (
        pd.to_numeric(matches.raw_ag_x,errors="coerce")!=pd.to_numeric(matches.raw_ag_y,errors="coerce"))
    return matches.loc[different,["code","match_date","source_x","locator_x","source_y","locator_y",
                                  "competition_stage_x","flags_x","flags_y"]]
