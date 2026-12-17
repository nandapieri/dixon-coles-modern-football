"""Prespecified changed-history cohorts and isolated chronological date checkpoints."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from time import monotonic
import argparse
from .base import (ROOT,CACHE,REFITS,check,require,metadata,save,fixed,encode,sha,pd,np)
from scripts.profiles.selection import connected,workload
from scripts.profiles.describe import pretest_only,profile,stability
from scripts.international_eval import engine as eng
from scripts.international_eval.analysis import add_losses,selection,pair_summary

ALT=CACHE/"alternative"
TARGETS={"china":("CHN",),"mls":("USA",),"korea":("K1","K2"),
         "japan":("JPN","J2"),"thailand":("THA",)}


def alter(g,name):
    y,c=g.cycle_year,g.code
    if name=="sangmu":
        a=g.copy()
        for side in ["home_team","away_team"]:
            a.loc[c.eq("K1") & a[side].eq("Sangju Sangmu"),side]="Gimcheon Sangmu FC"
        return a
    if name=="pandemic":
        drop=y.eq(2020)|(c.eq("MAR")&y.eq(2019))|(c.eq("CHN")&y.eq(2021))
    elif name=="hubs":
        drop=g.venue_context.isin(["centralised","Orlando_hub"])
    elif name=="relocation":
        drop=g.venue_context.isin(["possible_relocation","Unite_round"])
    elif name=="regular":
        drop=g.competition_stage.isin(["championship","qualification_group","relegation_group"])
    else:
        drop=c.isin(TARGETS[name]) & (y.isin([2021,2022]) if name=="china" else y.eq(2020))
    return g.loc[~drop].copy()


def assess(g):
    dev=g[g.period.eq("development")]
    if dev.cycle_year.nunique()<2:
        return "fewer than two development cycles"
    if not connected(dev) or min(workload(dev).values())<2:
        return "insufficient development connectivity or repetition"
    if g.melt(id_vars="date",value_vars=["home_team","away_team"]).duplicated(["date","value"]).any():
        return "double booking"
    last=pd.Timestamp.min
    for _,a in g.groupby("cycle_year"):
        if not connected(a) or a.date.min()<=last:
            return "disconnected or overlapping cycle"
        if a.period.iloc[0]!="development":
            counts=workload(g[g.date<a.date.min()])
            if np.median([counts[t] for t in workload(a)])<=0:
                return "insufficient history at evaluation opening"
        last=a.date.max()
    if not {"test","validation"}<=set(g.period):
        return "empty scheduled period"
    return ""


def plans():
    original=eng.sample()
    rows=[]
    tasks=[]
    for name in REFITS:
        changed=alter(original,name)
        for c,g in original.groupby("code"):
            a=changed[changed.code.eq(c)]
            if a.equals(g):
                continue
            folder=ALT/name/c
            reason=assess(a)
            diff=g.loc[~g.index.isin(a.index) | g.home_team.ne(a.home_team.reindex(g.index)) |
                       g.away_team.ne(a.away_team.reindex(g.index))]
            save(folder/"affected.csv",diff[["match_id","period","match_date","home_team","away_team"]])
            save(folder/"cohort.csv",a[["match_id","period","match_date","home_team","away_team","competitive_cycle_id"]])
            row=dict(variant=name,league=c,affected=len(diff),removed=len(g)-len(a),
                     development_cycles=a[a.period.eq("development")].cycle_year.nunique(),
                     validation=int(a.period.eq("validation").sum()),test=int(a.period.eq("test").sum()),
                     cohort_sha256=sha(folder/"cohort.csv"),affected_sha256=sha(folder/"affected.csv"),
                     status="infeasible" if reason else "eligible",reason=reason)
            rows.append(row)
            if not reason:
                tasks.append((name,c,a))
    require({r["variant"] for r in rows}==set(REFITS),"Missing scenario")
    plan=pd.DataFrame(rows)
    save(ALT/"before_fit.csv",plan)
    return plan,tasks


def run_period(folder,g,meta,phase,xi=None):
    records,dates=[],[]
    hits=0
    specs=eng.specifications(phase,xi)
    for path,info,h,t,s in eng.jobs(g,phase,specs,meta):
        isolated=folder/"fits"/path.relative_to(eng.CACHE)
        result,hit=eng.checkpoint(isolated,info,lambda:eng.compute(info,h,t,s))
        hits+=hit
        require([r["match_id"] for r in result["records"]]==list(t.match_id),"ID mismatch")
        dates.append(info|result["diagnostics"])
        records.extend(dict(**r,fit_id=info["fit_id"]) for r in result["records"])
    fits=pd.DataFrame(dates)
    data=pd.DataFrame(records).merge(fits,on="fit_id",validate="many_to_one").merge(
        g[["match_id","competitive_cycle_id","home_team","away_team","full_time_home_goals",
           "full_time_away_goals","observed_result"]],on="match_id",validate="many_to_one")
    require(len(data)==len(specs)*g.period.eq(phase).sum(),"Prediction count")
    p=add_losses(data.rename(columns={"observed_result":"observed_outcome"}))
    save(folder/(phase+"_predictions.csv"),p)
    save(folder/(phase+"_fits.csv"),fits)
    print(folder.parent.name,folder.name,phase,len(fits),"dates/configs",hits,"cached",flush=True)
    return p,fits


def commit_phase(folder,phase,files):
    hashes={key:sha(folder/(key+".csv")) for key in files}
    fixed(folder/(phase+".lock"),encode(hashes))


def run(name,c,g,meta,phase):
    folder=ALT/name/c
    meta=meta|dict(variant=name,cohort=sha(folder/"cohort.csv"))
    fixed(folder/"implementation.json",encode(meta))
    val_files=["validation_predictions","validation_fits","grid","features","common"]
    test_files=["test_predictions","test_fits","performance"]
    if phase=="validation":
        if (folder/"validation.lock").exists():
            commit_phase(folder,phase,val_files)
            return
        p,f=run_period(folder,g,meta,phase)
        grid,ids,features=selection(p,f)
        pre=pretest_only(g)
        empirical=profile(pre)
        cycles=profile(pre,True)
        cycles["period"]=np.where(cycles.season==pre[pre.period.eq("validation")].season.iloc[0],
                                  "validation","development")
        variations=stability(cycles,profile(pre[pre.period.eq("development")]))
        for r in variations.itertuples():
            features["historical_"+r.metric+"_sd"]=r.sd
        save(folder/"features.csv",empirical.merge(pd.DataFrame([features]),on="league"))
        save(folder/"common.csv",pd.DataFrame(dict(match_id=ids)))
        save(folder/"grid.csv",grid)
        commit_phase(folder,phase,val_files)
    else:
        require((folder/"validation.lock").exists(),"Validation not sealed")
        commit_phase(folder,"validation",val_files)
        if (folder/"test.lock").exists():
            commit_phase(folder,phase,test_files)
            return
        xi=pd.read_csv(folder/"features.csv").selected_decay_xi.item()
        p,f=run_period(folder,g,meta,phase,xi)
        if xi==0:
            from scripts.international_eval.analysis import check_zero
            check_zero(p)
        comparisons,_,_=pair_summary(p)
        save(folder/"performance.csv",pd.DataFrame(comparisons))
        commit_phase(folder,phase,test_files)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--workers",type=int,default=5)
    parser.add_argument("--plan",action="store_true")
    args=parser.parse_args()
    check()
    meta=eng.preflight()|metadata(__file__)
    plan,tasks=plans()
    print(plan.groupby(["variant","status"]).size(),flush=True)
    if args.plan:
        return
    start=monotonic()
    with ProcessPoolExecutor(args.workers) as pool:
        for phase in ["validation","test"]:
            futures=[pool.submit(run,n,c,g,meta,phase) for n,c,g in sorted(tasks,key=lambda x:-len(x[2]))]
            for i,future in enumerate(as_completed(futures)):
                future.result()
                print(phase,i+1,"of",len(tasks),round(monotonic()-start,1),"seconds",flush=True)


if __name__=="__main__":
    main()
