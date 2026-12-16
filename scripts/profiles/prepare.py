"""Build the provisional candidate file without computing any scoring profiles."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import unicodedata
import pandas as pd

from .rules import (ADMIN, ALIASES, AUDIT, CANDIDATES, END, HELD, INITIAL, OUT, POOL, ROOT,
                    RULES, SLOTS, STAGE, admissible, cycle_label, period, phase_labels)

SIDES = ["home_team","away_team"]


def write(frame,name):
    frame.to_csv(OUT/(name+".csv"),index=False,float_format="%.12g",lineterminator="\n")


def check(ok, label):
    if not ok:
        raise ValueError(label)


def brasil(d):
    """Match by season, home and away. No score-based linkage."""
    mapping = pd.read_csv(Path(__file__).with_name("serie_b.csv")).set_index("hf").openfootball
    b = d[d.code.eq("BRB") & d.cycle_year.between(2020,2025)]
    a = b[b.primary_source & b.screened].copy()
    a["row_index"] = a.index
    for side in SIDES:
        a[side] = a[side].map(mapping)
    z = a.merge(b[b.source.eq("OF")],on=["cycle_year",*SIDES],validate="one_to_one")
    check(len(z)==2280,"Brazil B identity mapping")
    played = z.match_status_y.eq("reported")
    for field in ["raw_hg","raw_ag"]:
        check(z.loc[played,field+"_x"].astype(float).eq(z.loc[played,field+"_y"].astype(float)).all(),
              "Brazil B score conflict")
    changed = played & z.match_date_x.ne(z.match_date_y)
    check((pd.to_datetime(z.loc[changed,"match_date_x"])-pd.to_datetime(z.loc[changed,"match_date_y"])).dt.days.abs().eq(1).all(),
          "Date conflict exceeds reviewed interval")
    # RSSSF Brasil has a complete 2025 results list and partial earlier results.
    evidence = []
    controls = {}
    for year in [2021,2023,2024,2025]:
        f = ROOT / f"data/raw/task15/rsssfbrasil/{year}.htm"
        data = f.read_bytes()
        count = 0
        for line in data.decode("latin1" if year<2024 else "utf-8-sig").splitlines():
            if year==2025 and line.startswith("[") and len(line.strip())==8:
                day = pd.to_datetime(line.strip()+str(year),format="[%b %d]%Y").date().isoformat()
            if re.match(r"^[^ \[\d].+?\s+\d-\d\s+",line):
                count += 1
            if year == 2025:
                m = re.match(r"^([^ \[\d].+?)\s+(\d)-(\d)\s+(.+?/\w\w)",line)
                if m:
                    controls[club(m[1]),club(m[4])] = (day,int(m[2]),int(m[3]))
        evidence.append(dict(file=str(f.relative_to(ROOT)),source="RSSSF Brasil",date="2026-12-15",
            url=f"https://www.rsssfbrasil.com/tablesae/br{year}l2.htm",
            sha256=hashlib.sha256(data).hexdigest(),result_lines=count,
            use="all pair dates and results" if year==2025 else "partial reference only"))
    for row in b[b.primary_source & b.screened & b.cycle_year.eq(2025)].itertuples():
        check(controls[club(row.home_team),club(row.away_team)] ==
              (row.match_date,float(row.raw_hg),float(row.raw_ag)), "RSSSF Brasil 2025 mismatch")
    write(pd.DataFrame(evidence),"additional_sources")
    write(z.assign(compared=played,adjusted=changed).groupby("cycle_year").agg(
          matched_pairs=("row_index","size"),compared_results=("compared","sum"),
          corrected_dates=("adjusted","sum")).reset_index(),"brazil_b_reconciliation")
    return z.loc[changed].set_index("row_index").match_date_y


def club(t):
    key = unicodedata.normalize("NFKD",t).encode("ascii","ignore").decode().split("/")[0].lower()
    return {"athletico":"atletico paranaense","atletico":"atletico goianiense",
            "america":"palmeiras","operario":"operario-pr","botafogo":"botafogo sp",
            "chapecoense":"chapecoense-sc"}.get(key,key)


def workload(g):
    return Counter(g.home_team)+Counter(g.away_team)


def slots(g,c,y):
    check(len(g)==SLOTS[c][y-END[c]+5],f"Unaccounted slots {c} {y} {len(g)}")
    def pairs(x,reps=2):
        counter = Counter(tuple(sorted(pair)) for pair in zip(x.home_team,x.away_team))
        n = len(workload(x))
        check(len(counter)==n*(n-1)//2 and set(counter.values())=={reps},f"Pair grid {c} {y}")
        if reps==2:
            check(not x.duplicated(SIDES).any(),f"Home/away mismatch {c} {y}")
    if c=="USA":
        if y==2020:
            exceptions = {"FC Dallas":22,"Seattle Sounders":22,"Los Angeles FC":22,
                "Real Salt Lake":22,"Los Angeles Galaxy":22,"Sporting Kansas City":21,
                "Minnesota United":21,"Colorado Rapids":18}
            counts = workload(g)
            check(len(counts)==26 and {k:v for k,v in counts.items() if v!=23}==exceptions,"MLS 2020")
        else:
            check(set(workload(g).values())=={34},"MLS appearances")
    elif c=="AUS":
        check(set(workload(g).values())=={27 if y==2023 else 26},"A-League workload")
    elif c=="ARG":
        for name,x in g.groupby("tournament"):
            n = {2021:13,2022:14,2023:14,2024:14}.get(y,16)
            if name.startswith("Liga"):
                n = len(workload(x))-1
            check(set(workload(x).values())=={n} and len(workload(x))==len(workload(g)),f"Argentina {name}")
    elif c=="MEX":
        check(g.tournament.nunique()==2,"Mexico half missing")
        for _,half in g.groupby("tournament"):
            pairs(half,1)
    elif c=="K2":
        pairs(g,4 if y in (2021,2022) else 3)
    elif c=="K1":
        for stage,x in g.groupby("competition_stage"):
            pairs(x,(2 if y==2020 else 3) if stage=="regular" else 1)
        check(len(workload(g))==12 and set(workload(g).values())=={27 if y==2020 else 38},"K1 split")
    elif c=="CHN" and y==2021:
        check(set(workload(g).values())=={22} and len(workload(g))==16 and
              set(workload(g[g.competition_stage=="group"]).values())=={14},"China groups")
    else:
        for _,phase in g.groupby("competition_stage"):
            pairs(phase,1 if c=="IND" and y==2025 else 2)


def resolve(d):
    dates = brasil(d)
    ledger = d[["code","source","locator","match_id","competitive_cycle_id","quality_status","flags"]].copy()
    ledger["action"] = "excluded"
    ledger["reason"] = "outside_window"
    ledger.loc[~d.code.isin(POOL),"reason"] = "competition_hold"
    ledger.loc[~d.primary_source,"reason"] = "comparison_source"
    ledger.loc[d["flags"].str.contains("untrusted_league_link"),"reason"] = "untrusted_league_link"
    ledger["resolution"] = ""
    batches = []
    audit = []
    for c in POOL:
        for y in range(END[c]-5,END[c]+1):
            main = d.primary_source & (d.source.eq("FD")|d.api_id.ne(""))
            supplement = d.source.eq("HF") & d.source_match_id.eq("374508") & d.code.eq("ARG")
            a = d[d.code.eq(c) & d.cycle_year.eq(y) & (main|supplement)].copy()
            a["competition_stage"] = phase_labels(a,c,y)
            scope = a.competition_stage.isin(["regular","group","championship","relegation_group","qualification_group"])
            ledger.loc[a.index[~scope],"reason"] = "outside_league_stage"
            a = a[scope].copy()
            if c=="ALG":
                for i,r in a[a.match_status.eq("PST")].iterrows():
                    match = a[(a.home_team==r.home_team)&(a.away_team==r.away_team)&
                              (a.match_status=="FT")&(a.match_date>r.match_date)]
                    check(len(match)==1,"Algeria postponement")
                    ledger.loc[i,["reason","resolution"]] = ["postponed_placeholder",match.locator.iloc[0]]
                a = a[~a.match_status.eq("PST")].copy()
            a["staging_date"] = a.match_date
            a["staging_stage"] = d.loc[a.index,"competition_stage"]
            a["staging_quality"] = a.quality_status
            a["resolution"] = ""
            def note(mask,description):
                a.loc[mask,"resolution"] += description+"|"
            note(a.staging_stage.ne(a.competition_stage),"stage_by_calendar_and_roster")
            note(a.quality_status.ne("screened"),"stage_and_slot_review")
            note(~a.primary_source,"LPF_round_10_HF_replacement")
            for side in SIDES:
                a[side] = a[side].replace(ALIASES.get(c,{}))
                if c=="K1" and y==2020:
                    a[side] = a[side].replace({"Gimcheon Sangmu FC":"Sangju Sangmu"})
                note(a[side].ne(d.loc[a.index,side]),"corrected_"+side)
            idx = a.index.intersection(dates.index)
            a.loc[idx,"match_date"] = dates.loc[idx]
            note(a.index.isin(idx),"OpenFootball_local_date")
            if c=="CHL" and y==2023:
                resumed = a.home_team.eq("Universidad de Chile") & a.away_team.eq("U. Catolica")
                check(resumed.sum()==1,"Chile resumption")
                a.loc[resumed,"match_date"] = "2023-06-28"
                note(resumed,"RSSSF_completion_date")
            a["staging_kickoff"] = a.kickoff_utc
            a.loc[a.clock_basis.ne("UTC")|a.staging_date.ne(a.match_date),"kickoff_utc"] = ""
            a["venue_context"] = "unknown"
            if (c=="IND" and y<=2021) or (c=="CHN" and y==2021):
                a["venue_context"] = "centralised"
            if c=="CHN" and y==2022:
                a.loc[a.match_date.lt("2022-08-01"),"venue_context"] = "centralised"
            if c=="USA" and y==2020:
                a.loc[a.match_date.between("2020-07-08","2020-07-23"),"venue_context"] = "Orlando_hub"
            if c=="AUS":
                a.loc[a.match_date.between("2024-01-12","2024-01-14")|a.match_date.between("2024-11-22","2024-11-24"),"venue_context"]="Unite_round"
                if y in (2020,2021):
                    a.loc[a.home_team.eq("Wellington Phoenix"),"venue_context"]="possible_relocation"
            slots(a,c,y)
            remove = a["flags"].isin(["administrative","played_reversed"]) if c=="CHN" else pd.Series(False,index=a.index)
            for day,team in ADMIN.get(c,[]):
                mask = a.staging_date.eq(day)&a.raw_home.eq(team)
                remove |= mask
            ledger.loc[a.index[remove],"reason"] = "administrative_or_disputed"
            g = a[~remove].copy()
            check(admissible(g).all(),f"unresolved match {c} {y} {g.loc[~admissible(g),'locator'].tolist()[:3]}")
            g["quality_status"] = "structural_candidate"
            g["eligibility_status"] = "supplementary" if c=="ARG" else "recommended"
            g["period"] = period(y,END[c])
            g["resolution"] = g.resolution.str.rstrip("|")
            for name,col in zip(("regulation_home_goals","regulation_away_goals"),("raw_hg","raw_ag")):
                g[name] = g[col].astype(float).astype(int)
            diff = g.regulation_home_goals-g.regulation_away_goals
            g["observed_result"] = diff.clip(-1,1).map({-1:"A",0:"D",1:"H"})
            check((g.raw_result.eq("")|g.raw_result.eq(g.observed_result)).all(),"FD outcome disagreement")
            g["match_status"] = "regulation_result"
            g["staging_status"] = d.loc[g.index,"match_status"]
            g["screened"] = True
            g["competitive_cycle_id"] = cycle_label(c,y)
            if c=="ARG" and y<2025:
                g["official_season_id"] = g.tournament.str.strip()+" "+str(y)
            if c=="IND" and y==2025:
                g["official_season_id"] = "ISL 2025/26"
            ledger.loc[g.index,"action"] = "included"
            ledger.loc[g.index,"reason"] = "qualified"
            ledger.loc[g.index,"resolution"] = g.resolution
            audit.append(dict(code=c,year=y,cycle=cycle_label(c,y),period=period(y,END[c]),
                         slots=len(a),excluded_slots=int(remove.sum()),usable=len(g),
                         first=g.match_date.min(),last=g.match_date.max(),clubs=len(workload(g)),
                         weeks=pd.to_datetime(g.match_date).dt.to_period("W-SUN").nunique(),
                         dates=g.match_date.nunique(),centralised_or_relocated=int(g.venue_context.ne("unknown").sum()),
                         unknown_neutral=int(g.neutral_venue.eq("unknown").sum()),
                         stage=" + ".join(sorted(g.competition_stage.unique()))))
            batches.append(g)
    g = pd.concat(batches).sort_values(["code","match_date","kickoff_utc","match_id"])
    check(not g.match_id.duplicated().any(),"duplicate match ID")
    check(ledger.reason.eq("administrative_or_disputed").sum()==sum(map(len,ADMIN.values()))+9,"administrative ledger changed")
    for c,group in g.groupby("code"):
        days = group.groupby("cycle_year").match_date.agg(["min","max"])
        check(len(days)==6 and not (days["min"]<=days["max"].shift()).any(),"overlap "+c)
        check(not group.melt(id_vars="match_date",value_vars=SIDES).duplicated(["match_date","value"]).any(),"double booking "+c)
    return g,ledger,pd.DataFrame(audit)
