"""Run before profiling. Selection has no interface for scoring characteristics."""
from collections import Counter, defaultdict
import hashlib
import pandas as pd

from .rules import (AUDIT, CANDIDATES, END, HELD, INITIAL, OUT, POOL, RULES, STAGE)
from .prepare import check, resolve, workload, write

ISSUES = {
    "BRA":"CBF controls support FD. Retain the 2024 flood rescheduling flag.",
    "BRB":"Corrected América MG and 43 local dates. Audit clock uncertainty.",
    "CHL":"Corrected resumed derby and excluded two rulings. Exclude lower-tier ties.",
    "JPN":"Regular rounds only. Flag 2020 suspension, membership changes and one reversal.",
    "J2":"Regular rounds only. Exclude promotion playoffs and the 2026 bridge.",
    "MEX":"Paired league phases. Two disciplinary slots outside the result sample.",
    "SAU":"Expanded field. Remove the 2025 Al Orubah ruling.",
    "THA":"Extended first cycle. Retain a flag for the interruption.",
    "ALG":"Three postponements matched. Disputed slots removed. Changing field size.",
    "MAR":"Shift back one cycle. Use completed regular rounds through May 2025.",
    "QAT":"All scheduled pairs present. Small field and uncertain venue status.",
    "UAE":"All scheduled pairs accounted for. Small development sample and four exclusions.",
    "USA":"Use the closed 2020–25 regular schedule. Flag 2020 cancellations and Orlando hub.",
    "K1":"Include both final groups. Short 2020 and Sangmu relocation require sensitivity.",
    "K2":"Complete amended schedules. Flag 2020 and changing repetitions.",
    "AUS":"Regular workloads verified. Two rulings removed. Flag relocation and Unite Round.",
    "CHN":"Integral 2021 groups and all 2022 slots accounted for. Flag hub periods.",
    "ECU":"Regular rounds and integral 2025 groups reconciled. Exclude awarded fixtures.",
    "IND":"Regular workload verified including short single-leg 2025/26. Flag Goa hubs.",
    "ARG":"Previously examined. Replaced missing regular match. Exclude all knockout ties.",
}


def connected(g):
    edges = defaultdict(set)
    for h,a in zip(g.home_team,g.away_team):
        edges[h].add(a)
        edges[a].add(h)
    seen = set()
    todo = list(edges)[:1]
    while todo:
        t = todo.pop()
        if t not in seen:
            seen.add(t)
            todo.extend(edges[t]-seen)
    return bool(seen) and len(seen)==len(edges)


def history(g, lower=None):
    """Count appearances before opening and unseen cases before each match day."""
    previous, counts, records, cycles = set(), Counter(), [], []
    for year,a in g.sort_values("match_date").groupby("cycle_year"):
        sides = workload(a)
        teams = set(sides)
        entering = teams-previous if previous else set()
        prior = pd.Series({t:counts[t] for t in teams})
        first = Counter()
        unseen = 0
        for day,b in a.groupby("match_date"):
            for h,v in zip(b.home_team,b.away_team):
                unseen += int(not counts[h] or not counts[v])
                for team in (h,v):
                    first[team] += int(not counts[team])
            counts.update(workload(b))
        key = dict(code=a.code.iloc[0],cycle=a.competitive_cycle_id.iloc[0],period=a.period.iloc[0])
        for team in sorted(teams):
            entry = "baseline" if not previous else "continuing"
            if team in entering:
                entry = "new_to_cycle"
                if lower is not None and team in lower.get(year-1,set()):
                    entry = "promotion_from_observed_lower_division"
                elif key["code"] in ("SAU","QAT","ALG","MAR","CHL","UAE","THA","CHN","ECU"):
                    entry = "probable_promotion_verify_route"
                elif key["code"] in ("USA","AUS","IND"):
                    entry = "entry_or_reorganisation"
            records.append(dict(**key,team=team,appearances=sides[team],history_at_start=prior[team],
                             cumulative=counts[team],entry=entry,first_seen_in_cycle=bool(first[team])))
        cycles.append(dict(**key,min_history=prior.min(),median_history=prior.median(),
                           min_games=min(sides.values()),median_games=pd.Series(sides).median(),
                           entrants=len(entering),exits=len(previous-teams),unseen_matches=unseen,
                           unseen_teams=len(first.keys() & set(prior[prior==0].index)),
                           turnover_pct=100*len(entering)/len(teams) if previous else None))
        previous=teams
    return records,cycles


def select(d,g,ledger,audit):
    inventory = pd.read_csv(AUDIT/"candidate_inventory.csv",keep_default_na=False).set_index("code")
    base = pd.read_csv(AUDIT/"candidate_eligibility.csv").set_index("code")
    lower = {"BRA":"BRB","JPN":"J2","K1":"K2"}
    rosters = {(c,y):set(workload(a)) for (c,y),a in g.groupby(["code","cycle_year"])}
    people,turnover,decisions,quality=[],[],[],[]
    held_history = []
    for code,r in inventory.iterrows():
        included = code in POOL
        source = d[d.code.eq(code)]
        outcomes = ledger[ledger.code.eq(code)]
        part = g[g.code.eq(code)]
        item = dict(code=code,competition=r.competition,country=r.country,region=r.region,
                    research_status=r.research_status,prior_grade=r.grade,
                    eligibility="structural" if included else "unresolved",
                    independent_verification="partial" if included else "unresolved",
                    recommendation=("supplementary" if code=="ARG" else "recommend") if included else "hold",
                    reason=ISSUES.get(code,HELD.get(code)),source_reference=r.reference)
        quality.append(dict(code=code,staging=len(source),excluded=int(outcomes.action.eq("excluded").sum()),
                            included=len(part),resolved=int(part.resolution.ne("").sum()),
                            reviewed=int(part.staging_quality.eq("review").sum()),
                            quarantine_restored=int(part.staging_quality.eq("quarantine").sum()),
                            admin_excluded=int(outcomes.reason.eq("administrative_or_disputed").sum()),
                            staging_duplicates=int(source["flags"].str.contains("duplicate").sum()),
                            comparison_records=int((~source.primary_source).sum()),
                            unknown_neutral=int(part.neutral_venue.eq("unknown").sum()),
                            date_only=int(part.kickoff_utc.eq("").sum())))
        if included:
            develop = part[part.period.eq("development")]
            check(connected(develop) and min(workload(develop).values())>1,"weak development history "+code)
            check(all(connected(a) for _,a in part.groupby("cycle_year")),"disconnected cycle "+code)
            records,diags=history(part,{y:clubs for (k,y),clubs in rosters.items() if k==lower.get(code)})
            people.extend(records)
            turnover.extend(diags)
            item["stages"]=" + ".join(sorted(part.competition_stage.unique()))
            item["min_development_history"]=min(workload(develop).values())
            item["median_development_history"]=pd.Series(workload(develop)).median()
            for row in diags[-2:]:
                check(row["median_history"]>0,"no historical continuity "+code)
                for key in ["min_history","median_history","unseen_matches","entrants"]:
                    item[row["period"]+"_"+key]=row[key]
        else:
            item["stages"]="unresolved · "+r.calendar
            years = [int(y[:4]) for y in base.loc[code,"development"].split()]
            provisional = source[source.primary_source & source.screened & source.cycle_year.isin(years)]
            counts = pd.Series(workload(provisional), dtype=int)
            held_history.append(dict(code=code, scope="unverified Task 14B development rows only",
                                     rows=len(provisional), teams=len(counts),
                                     minimum=counts.min(), median=counts.median()))
        for period in ["development","validation","test"]:
            matches=part[part.period.eq(period)]
            item[period]=" ".join(sorted(matches.competitive_cycle_id.unique())) if included else base.loc[code,period]
            item[period+"_n"]=len(matches)
            item[period+"_audit_n"]=int(base.loc[code,period+"_n"])
        item["volume_review"]=included and (item["development_n"]<800 or min(item["validation_n"],item["test_n"])<150)
        decisions.append(item)
    write(pd.DataFrame(held_history),"held_history_screen")
    write(pd.DataFrame(people),"candidate_team_history_diagnostics")
    write(audit.merge(pd.DataFrame(turnover),on=["code","cycle","period"],validate="one_to_one"),"candidate_period_assignments")
    write(pd.DataFrame(quality),"candidate_data_quality_summary")
    write(pd.DataFrame(decisions),"international_candidate_selection")


def prepare():
    OUT.mkdir(exist_ok=True,parents=True)
    check(RULES.is_file(),"Eligibility criteria required")
    d=pd.read_csv(STAGE,keep_default_na=False,low_memory=False)
    g,ledger,audit=resolve(d)
    select(d,g,ledger,audit)
    write(ledger,"candidate_record_resolution_ledger")
    CANDIDATES.parent.mkdir(parents=True,exist_ok=True)
    g.to_csv(CANDIDATES,index=False,lineterminator="\n")
    files=[RULES,STAGE,CANDIDATES,OUT/"international_candidate_selection.csv"]
    write(pd.DataFrame([dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in files]),"selection_inputs")
    return g


if __name__=="__main__":
    prepare()
