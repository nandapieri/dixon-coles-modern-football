"""Coverage, roster and chronology diagnostics, without model inputs or fitting."""
from collections import Counter
import unicodedata
import re
import pandas as pd

from .normalize import ROUND_ROBIN
from .sources import TABLE, LICENSES


def export(name, data):
    pd.DataFrame(data).to_csv(TABLE / (name+".csv"), index=False)


def chronology(g):
    known = g.kickoff_utc.replace("",pd.NA).dropna()
    return dict(missing_clock=len(g)-len(known), simultaneous_rows=int(known.duplicated(False).sum()),
                out_of_order=int((known < known.shift()).sum()),
                inferred_clock=int(g.clock_basis.eq("London_assumed").sum()))


def structural(code, year, rows):
    """Check all relevant slots before excluding administrative results."""
    g = rows[rows.screened | rows["flags"].eq("abandoned_awarded")]
    sides = Counter(g.home_team) + Counter(g.away_team)
    n = len(sides)
    if n < 2:
        return "unverified"
    if code == "MEX":
        groups = list(g.groupby("tournament"))
        if len(groups) != 2:
            return "incomplete"
        for _, half in groups:
            pairs = {tuple(sorted(pair)) for pair in zip(half.home_team, half.away_team)}
            if len(pairs) != len(half) or len(pairs) != n*(n-1)//2 or n != 18:
                return "incomplete"
        return "structural"
    if code == "USA" and year >= 2021:
        return "structural" if set(sides.values()) == {34} else "incomplete"
    if code in ROUND_ROBIN | {"CHL","CHN"} and g.competition_stage.eq("regular").all():
        pairs = set(zip(g.home_team,g.away_team))
        return "structural" if len(pairs) == len(g) == n*(n-1) else "incomplete"
    if code == "K2" and 2020 <= year <= 2025:
        reps = 4 if year in (2021, 2022) else 3
        counts = Counter(tuple(sorted(pair)) for pair in zip(g.home_team,g.away_team))
        return "structural" if len(counts) == n*(n-1)//2 and set(counts.values()) == {reps} else "incomplete"
    return "unverified"


def cycle_rows(d,cfg):
    for (code,year,label), g in d[d.primary_source].groupby(["code","cycle_year","competitive_cycle_id"]):
        valid = g[g.screened]
        trusted = g[~g["flags"].str.contains("untrusted_league_link")]
        played = trusted[trusted.match_status.isin(["reported","FT","PEN","AET"])]
        end = cfg.loc[code,"end_year"]
        period = {end:"test",end-1:"validation"}.get(year, "development" if end-5 <= year <= end-2 else "archive")
        status = structural(code, year, g)
        if code == "USA" and year == 2026:
            status = "open"
        yield dict(code=code, year=year, cycle=label, period=period,
                   recorded_start=played.match_date.min(), recorded_end=played.match_date.max(),
                   screened_start=valid.match_date.min(), screened_end=valid.match_date.max(),
                   raw=len(g), linked=len(trusted), reported=len(played), screened=len(valid),
                   review=int(valid.quality_status.eq("review").sum()), quarantine=len(g)-len(valid),
                   clubs=len(set(valid.home_team)|set(valid.away_team)), completeness=status,
                   **chronology(valid))


def names(d):
    def key(s):
        return re.sub("[^a-z0-9]","",unicodedata.normalize("NFKD",s.casefold()).encode("ascii","ignore").decode())
    data = pd.concat([d[["code","source",side+"_team",side+"_id","match_date","flags"]].rename(
        columns={side+"_team":"team",side+"_id":"source_team_id"}) for side in ("home","away")])
    data["untrusted"] = data["flags"].str.contains("untrusted_league_link")
    ids = data.groupby(["code","source","team","source_team_id"],dropna=False).agg(
        first=("match_date","min"), last=("match_date","max"), appearances=("team","size"),
        untrusted=("untrusted","sum")).reset_index()
    ids["comparison_key"] = ids.team.map(key)
    ids["collision"] = ids.duplicated(["code","source","comparison_key"], False) | ids.comparison_key.eq("")
    return ids


def compare(d):
    """Conservative same-date score multisets, and exact normalized team joins as a separate check."""
    def clean(name):
        return re.sub("[^a-z0-9]","",unicodedata.normalize("NFKD",name.lower()).encode("ascii","ignore").decode())
    g = d[d.match_status.isin(["reported","FT"]) & ~d["flags"].str.contains("untrusted_league_link")].copy()
    g["pair"] = list(zip(g.match_date,g.home_team.map(clean),g.away_team.map(clean)))
    g["score"] = list(zip(pd.to_numeric(g.raw_hg,errors="coerce"),pd.to_numeric(g.raw_ag,errors="coerce")))
    for (code,y), a in g.groupby(["code","cycle_year"]):
        left = a[a.primary_source]
        if left.empty:
            continue
        def signatures(x):
            return Counter(zip(x.match_date,x.score))
        for src, right in a[~a.primary_source].groupby("source"):
            exact = left[~left.pair.duplicated(False)].merge(right[~right.pair.duplicated(False)],on="pair")
            yield dict(code=code, year=y, primary=left.source.iloc[0], comparator=src,
                       primary_reports=len(left), comparator_reports=len(right),
                       date_score_overlap=sum((signatures(left)&signatures(right)).values()),
                       exact_pair_date=len(exact), same_score=int(exact.score_x.eq(exact.score_y).sum()),
                       different_score=int(exact.score_x.ne(exact.score_y).sum()),
                       independence="shared upstream possible" if src=="HF" else "not established")


def eligibility(cycles,cfg):
    for code,r in cfg.iterrows():
        a = cycles[(cycles.code==code)&(cycles.period!="archive")].sort_values("year")
        grade = r.grade
        complete = int(a.completeness.eq("structural").sum())
        dated = a.dropna(subset=["screened_start"])
        overlap = int((dated.screened_start <= dated.screened_end.shift()).sum())
        if grade == "A" and (complete != 6 or overlap or len(a)!=6):
            grade = "B"
        row = dict(code=code,competition=r.competition,country=r.country,region=r.region,
                   research_status=r.research_status,grade=grade,structural_cycles=complete,
                   overlapping_cycles=overlap, test_status="provisional" if grade=="A" else "hold",
                   rationale=r.review)
        for period in ("development","validation","test"):
            sub = a[a.period.eq(period)]
            row[period] = " ".join(sub.cycle)
            row[period+"_n"] = int(sub.screened.sum())
        row["size_screen"] = row["development_n"]>=800 and min(row["validation_n"],row["test_n"])>=150
        yield row


def checks(d):
    # Independent CBF totals for a limited set of teams, used only for score transcription checks.
    control = {"Flamengo RJ":(76,33),"Palmeiras":(65,30),"Cruzeiro":(63,52),
               "Fluminense":(58,45),"Bahia":(54,48),"Athletico-PR":(57,51),"Santos":(58,53)}
    b = d[(d.source=="FD")&(d.code=="BRA")&(d.cycle_year==2026)&d.screened]
    for team,(gf,ga) in control.items():
        h, a = b[b.home_team==team], b[b.away_team==team]
        matches = len(h)+len(a)
        ok = (matches,h.regulation_home_goals.sum()+a.regulation_away_goals.sum(),
              h.regulation_away_goals.sum()+a.regulation_home_goals.sum()) == (38,gf,ga)
        yield dict(code="BRA",season=2026,club=team,appearances=matches,cbf_appearance_and_score_totals_match=ok)


def report(d,cfg,manifest):
    cycles = pd.DataFrame(cycle_rows(d,cfg))
    candidates = pd.DataFrame(eligibility(cycles,cfg))
    inventory = cfg.reset_index().drop(columns="grade").merge(candidates[["code","grade"]],on="code")
    export("candidate_inventory",inventory)
    export("competition_formats",inventory[["code","calendar","timezone","completion","review","reference"]])
    export("manual_acquisition",inventory[["code","review","reference"]])
    export("source_inventory",[dict(source=k,original_url=v[0],license=v[1],limitations=v[2],
        staged=int(manifest.loc[manifest.source.eq(k),"staged"].sum())) for k,v in LICENSES.items()])
    history = d.assign(played=d.match_status.isin(["FT","reported","PEN","AET"]),
                       untrusted=d["flags"].str.contains("untrusted_league_link"))
    export("historical_coverage",history.groupby(["code","source"]).agg(
        first_record=("match_date","min"),last_record=("match_date","max"),raw=("code","size"),
        result_rows=("played","sum"),untrusted=("untrusted","sum"),screened=("screened","sum")).reset_index())
    export("competitive_cycle_coverage",cycles)
    export("provisional_assignments",cycles[cycles.period.ne("archive")].merge(
        candidates[["code","test_status"]],on="code"))
    export("candidate_eligibility",candidates)
    export("modelling_feasibility",cycles[["code","cycle","clubs","screened","missing_clock",
        "inferred_clock","simultaneous_rows","out_of_order","completeness"]])
    export("team_identity_mapping",names(d))
    export("source_comparisons",list(compare(d)))
    export("cbf_controls",list(checks(d)))
    from .evidence import boundaries, rescheduled, conflicts
    export("stage_boundaries",list(boundaries(d)))
    export("postponements",list(rescheduled(d)))
    export("source_conflicts",conflicts(d))
    export("record_disposition",d.groupby(["code","source","primary_source","quality_status"]).size().reset_index(name="records"))
    export("geographical_coverage",candidates.groupby(["region","research_status","grade"]).size().reset_index(name="competitions"))
    issues = d.assign(issue=d["flags"].replace("", "none").str.split("|",regex=False)).explode("issue")
    export("data_quality_issues",issues.groupby(["code","source","quality_status","issue"]).size().reset_index(name="records"))
    export("stage_inventory",d.groupby(["code","source","competitive_cycle_id","tournament","competition_stage","quality_status"],dropna=False).size().reset_index(name="records"))
    from .figures import figures
    figures(d,cycles,candidates)
    return candidates
