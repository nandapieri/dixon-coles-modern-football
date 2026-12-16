"""Descriptive pre-test profiles and comparisons. Never reads prediction archives."""
import hashlib
import numpy as np
import pandas as pd
from dixon_coles_modern.scoring_profiles import scoring_profiles, SCORES, GOALS

from .rules import ROOT, OUT, CANDIDATES, END, POOL, period, cycle_label
from .prepare import check, write

EUROPE = "E0 SP1 D1 I1 F1 SP2 I2 P1 E2 N1 D2".split()
REFERENCE = ROOT / "results/tables/scoring_profiles_pretest.csv"
LOW = ["score_"+s+"_pct" for s in SCORES]
STABILITY = ["avg_total_goals","dc_low_score_pct",*LOW,"draw_pct","goal_difference"]
COMMON = STABILITY + ["avg_home_goals","avg_away_goals","sd_total_goals","var_total_goals",
                     "vmr_total","goalless_pct","under_2_5_pct","over_2_5_pct","home_away_ratio"]
KEYS = ["country","league","competition"]


def pretest_only(frame):
    for (code,year),g in frame.groupby(["code","cycle_year"]):
        check(code in END and g.period.eq(period(year,END[code])).all(),"incorrect period")
        check(g.competitive_cycle_id.eq(cycle_label(code,year)).all(),"incorrect cycle")
        check(g.research_status.eq("previously_examined" if code=="ARG" else "new").all(),"research status")
    p = frame[frame.period.isin(["development","validation"])].copy()
    check(not p.match_id.duplicated().any(),"duplicate pre-test identifier")
    p["league"]=p.code
    p["date"]=pd.to_datetime(p.match_date)
    p["season"]=p.competitive_cycle_id
    p["source_season"]=p.competitive_cycle_id
    for goal,side in zip(GOALS,["home","away"]):
        p[goal]=pd.to_numeric(p["regulation_"+side+"_goals"])
    return p


def ratio(a,b):
    return a/b if b else np.nan


def extras(g):
    h,a = (g[k] for k in GOALS)
    total = h+a
    return dict(n_teams=len(set(g.home_team)|set(g.away_team)),
                matches_per_cycle=len(g)/g.season.nunique(),region=g.region.iloc[0],
                research_status=g.research_status.iloc[0],neutral_unknown_pct=100*g.neutral_venue.eq("unknown").mean(),
                flagged_venue_matches=g.venue_context.ne("unknown").sum(),
                var_home_goals=h.var(),var_away_goals=a.var(),vmr_home=ratio(h.var(),h.mean()),
                vmr_away=ratio(a.var(),a.mean()),goal_covariance=h.cov(a),
                goal_correlation=h.corr(a) if h.nunique()>1 and a.nunique()>1 else np.nan,
                home_win_pct=100*h.gt(a).mean(),away_win_pct=100*h.lt(a).mean(),
                btts_pct=100*(h.gt(0)&a.gt(0)).mean(),under_1_5_pct=100*total.lt(2).mean(),
                clean_sheet_pct=50*(h.eq(0).mean()+a.eq(0).mean()),
                either_clean_sheet_pct=100*(h.eq(0)|a.eq(0)).mean(),
                home_clean_sheet_pct=100*a.eq(0).mean(),away_clean_sheet_pct=100*h.eq(0).mean(),
                home_win_minus_away_pp=100*(h.gt(a).mean()-h.lt(a).mean()))


def common(p):
    p=p.copy()
    p["goal_difference"]=p.avg_home_goals-p.avg_away_goals
    p["home_away_ratio"]=p.avg_home_goals/p.avg_away_goals.replace(0,np.nan)
    p["over_2_5_pct"]=100-p.under_2_5_pct
    p["var_total_goals"]=p.sd_total_goals**2
    p["vmr_total"]=p.var_total_goals/p.avg_total_goals.replace(0,np.nan)
    return p


def profile(p,by_cycle=False):
    check(len(p)>0 and p.period.isin(["development","validation"]).all(),"test or empty input")
    keys=KEYS+(["season","source_season"] if by_cycle else [])
    ref=scoring_profiles(p,by_season=by_cycle).drop(columns=["goals_rank","dc_rank"],errors="ignore")
    more=[dict(zip(keys,k))|extras(g) for k,g in p.groupby(keys)]
    return common(ref.merge(pd.DataFrame(more),on=keys,validate="one_to_one"))


def stability(cycles,dev):
    rows=[]
    for league,g in cycles.groupby("league"):
        for key in STABILITY:
            x=g[key]
            val=g.loc[g.period.eq("validation"),key].item()
            development=dev.loc[dev.league.eq(league),key].item()
            rows.append(dict(league=league,metric=key,n_cycles=len(x),sd=x.std(),minimum=x.min(),
                             maximum=x.max(),span=x.max()-x.min(),development=development,
                             validation=val,validation_minus_development=val-development))
    return pd.DataFrame(rows)


def scorelines(p):
    check(p.period.isin(["development","validation"]).all(),"test outcome")
    rows=[]
    grid=pd.MultiIndex.from_product([range(int(p[k].max())+1) for k in GOALS],names=GOALS)
    for code,g in p.groupby("code"):
        a=g.groupby(list(GOALS)).size().reindex(grid,fill_value=0).rename("frequency").reset_index()
        rows.append(a.assign(league=code,frequency_pct=100*a.frequency/len(g),denominator=len(g),
                             research_status=g.research_status.iloc[0]))
    return pd.concat(rows,ignore_index=True)


def reference():
    european=pd.read_csv(REFERENCE)
    e=european[european.league.isin(EUROPE)].copy()
    check(len(e)==e.league.nunique()==11 and e.n_matches.sum()==20542,"European reference changed")
    return common(e).assign(region="Europe",sample="Europe")


def compare(primary):
    check(primary.research_status.eq("new").all() and not primary.league.eq("ARG").any(),"supplement mixed")
    cols=KEYS+["sample","region","first_date","last_date","n_matches","n_periods"]+COMMON
    combined=pd.concat([reference()[cols],primary.assign(sample="International")[cols]],ignore_index=True)
    ref=combined[combined["sample"]=="Europe"]
    coverage=[]
    for r in primary.itertuples():
        row={"league":r.league,"region":r.region,"country":r.country}
        for metric in ("avg_total_goals","dc_low_score_pct"):
            value=getattr(r,metric)
            lo,hi=ref[metric].min(),ref[metric].max()
            row[metric]=value
            row[metric+"_position"]="below" if value<lo else "above" if value>hi else "inside"
            row[metric+"_europe_min"]=lo
            row[metric+"_europe_max"]=hi
        coverage.append(row)
    summaries=[]
    associations=[]
    for kind,key in [("sample","sample"),("region","region"),("country","country")]:
        for label,g in combined.groupby(key):
            if kind=="sample":
                x,y=g.avg_total_goals,g.dc_low_score_pct
                associations.append(dict(sample=label,leagues=len(g),pearson=x.corr(y),
                                         spearman=x.rank(method="average").corr(y.rank(method="average"))))
            for metric in COMMON:
                s=g[metric]
                summaries.append(dict(level=kind,group=label,metric=metric,leagues=len(g),matches=g.n_matches.sum(),
                    mean=s.mean(),median=s.median(),sd=s.std(),minimum=s.min(),maximum=s.max(),
                    match_weighted_mean=np.average(s,weights=g.n_matches)))
    return combined,pd.DataFrame(summaries),pd.DataFrame(associations),pd.DataFrame(coverage)


def describe():
    hashes=pd.read_csv(OUT/"selection_inputs.csv").set_index("file").sha256
    for path in (CANDIDATES,OUT/"international_candidate_selection.csv"):
        check(hashlib.sha256(path.read_bytes()).hexdigest()==hashes[path.name],"selection changed")
    p=pretest_only(pd.read_csv(CANDIDATES,keep_default_na=False,low_memory=False))
    primary=p[p.research_status.eq("new")]
    check(set(primary.code)==set(POOL)-{"ARG"} and primary.groupby("code").season.nunique().eq(5).all(),"pre-test coverage")
    overall=profile(primary)
    dev=profile(primary[primary.period.eq("development")])
    val=profile(primary[primary.period.eq("validation")])
    cycles=profile(primary,True)
    cycles["period"]=["validation" if int(y[:4])==END[c]-1 else "development" for c,y in zip(cycles.league,cycles.season)]
    variation=stability(cycles,dev)
    comparison,summary,corr,coverage=compare(overall)
    write(overall,"international_scoring_profiles_pretest")
    write(pd.concat([dev.assign(period="development"),val.assign(period="validation")]),"international_scoring_profiles_by_competition")
    write(cycles,"international_scoring_profiles_by_cycle")
    write(scorelines(primary),"international_scoreline_distributions")
    write(variation,"international_scoring_stability")
    write(comparison,"european_international_profile_comparison")
    write(summary,"regional_scoring_summary")
    write(coverage,"scoring_environment_coverage")
    write(corr,"descriptive_profile_associations")
    arg=p[p.code.eq("ARG")]
    write(profile(arg),"argentina_supplementary_profile")
    write(profile(arg,True),"argentina_supplementary_cycles")
    write(scorelines(arg),"argentina_supplementary_scorelines")


if __name__=="__main__":
    describe()
