"""Study 3 resampling kernels. Calendar bins have the approved Monday origin."""
import pickle
from pathlib import Path
import numpy as np
import pandas as pd
from dixon_coles_modern import european_resampling as er
from dixon_coles_modern.inference import holm_adjust, centered_p_value
from .base import ORIGIN, B, SEED, H, METRICS, CONF, metadata, atomic, require, digest, encode


class Store:
    """Atomic results keyed by analysis inputs, method, unit and statistical family."""
    def __init__(self, path, extra):
        self.path=Path(path)
        self.identity=metadata(__file__) | extra
        self.hits=self.new=0

    def get(self,key,fn):
        path=self.path/(key+".bin")
        if path.exists():
            data=path.read_bytes()
            require(digest(data[64:])==data[:64].decode(),"Checkpoint corruption "+str(path))
            meta,value=pickle.loads(data[64:])
            require(meta==self.identity,"Incompatible checkpoint "+str(path))
            self.hits+=1
            return value
        value=fn()
        data=pickle.dumps((self.identity,value),protocol=5)
        atomic(path,digest(data).encode()+data)
        self.new+=1
        return value


def calendar(frame,weeks=1,sync=False,n=B):
    # Rebase only the block labels passed to Study 2. Original fixture dates stay intact.
    offset=(pd.to_datetime(frame.date)-ORIGIN).dt.days//7
    pairs=frame.assign(week_start=er.ANCHOR+pd.to_timedelta(7*offset,unit="D"))
    return er.temporal_draws(pairs,weeks,sync,n,SEED)


def ci(values):
    values=np.asarray(values,dtype=float)
    a=er.interval(values)
    good=values[np.isfinite(values)]
    return dict(**a,valid_fraction=len(good)/len(values),se=good.std(ddof=1) if len(good)>1 else np.nan,
                degenerate=bool(len(good) and np.ptp(good)==0))


def cluster_weights(units,n=B):
    groups,indices=np.unique(units,return_inverse=True)
    draws=np.random.default_rng(SEED).integers(len(groups),size=(n,len(groups)))
    counts=np.zeros(draws.shape,dtype=int)
    np.add.at(counts,(np.arange(n)[:,None],draws),1)
    return counts[:,indices]


def family(metric,stat,member):
    return next(f["family"] for f in CONF["families"] if f["statistic"]==stat and
                f["metric"]==metric and member in f["tests"].split())


def adjust(rows):
    table=pd.DataFrame(rows).copy()
    require(len(table)==32,"Unexpected number of registered tests")
    for f in CONF["families"]:
        g=table[table.family==f["family"]]
        require(sorted(g.member)==sorted(f["tests"].split()),"Family members")
        raw=g.p_value
        table.loc[g.index,"adjusted_p"]=np.where(raw.isna(),np.nan,holm_adjust(raw.fillna(1)))
        table.loc[g.index,"family_size"]=len(g)
        table.loc[g.index,"correction"]=f["correction"]
    return table


def estimate(draws,mean,tests):
    result=ci(draws)
    if tests:
        result["p_value"]=centered_p_value(mean,draws)
    return result


def group_average(values,units):
    return np.stack([values[...,units==u].mean(axis=-1) for u in np.unique(units)],axis=-1)


def measures(g,y,distributions,point,weights,meta,tests,individual=False):
    """Estimate pooled gains and optional individual pointwise intervals."""
    output=[]
    n=g["n"].to_numpy()
    base=g["baseline"].to_numpy()
    for name in weights:
        w=n if name=="match_weighted" else np.ones(len(g))
        if name=="equal_jurisdiction":
            w=1/g.groupby("jurisdiction").n.transform("size").to_numpy()
        obs=np.average(y,weights=w)
        baseline=np.average(base,weights=w)
        result=estimate(distributions[name],obs,tests)
        output.append(dict(**meta,weighting=name,baseline=baseline,candidate=baseline-obs,
                           gain=obs,relative_pct=100*obs/baseline if baseline else np.nan,
                           improved=int((y>0).sum()),worsened=int((y<0).sum()),tied=int((y==0).sum()),
                           **result))
    return output


def compare_data(x,b,k,three=False):
    mask=b["common_three" if three else "pair_"+k]
    pairs=b[mask].copy()
    require(not pairs.empty,"Empty required pair cohort")
    for m in METRICS:
        pairs[m+"_difference"]=pairs[k+m+"_gain"]
    require(set(pairs.league)==set(x.league),"Lost paired league")
    return pairs.sort_values(["league","date","match_id"])


def interval_columns(name,draw):
    return {name+"_"+k:v for k,v in ci(draw).items()}


def association_result(x,y,conditional,clusters,tests):
    point=er.association_statistics(x,y)
    slope=float(point["slope"])
    row=dict(slope=slope,intercept=y.mean()-x.mean()*slope,r_squared=float(point["pearson"])**2)
    if tests:
        p=er.permutation_test(x,y)
        row.update(perm_n=p["permutation_replications"],perm_method=p["permutation_method"],
                   perm_seed=p["permutation_seed"])
    samples={}
    if clusters is not None:
        samples["cluster"]=er.association_bootstrap(x,y,clusters=clusters)
    else:
        samples["pairs"]=er.association_bootstrap(x,y)
        samples["conditional"]=er.association_statistics(x,conditional)
    results=[]
    for stat in ("pearson","spearman"):
        result=dict(**row,statistic=stat,estimate=float(point[stat]))
        if tests:
            result["p_value"]=p[stat]
        for kind,draw in samples.items():
            result.update(interval_columns(kind,draw[stat]))
            result.update(interval_columns(kind+"_slope",draw["slope"]))
        results.append(result)
    return results


def compute(store,frame,fixtures,variant,comparison,section="all",weeks=1,sync=False,cluster=False,
            omitted="",three=False):
    k=comparison
    primary=variant=="primary"
    mode="cluster" if cluster else ("sync" if sync else "within")+str(weeks)
    x=frame.sort_values("league").reset_index(drop=True)
    b=fixtures[fixtures.league.isin(x.league)]
    pairs=compare_data(x,b,k,three)
    key=f"{variant}/{omitted or 'all'}/{k}/{mode}"
    groups=pairs.groupby("league",sort=True)
    counts=groups.size()
    require(list(counts.index)==list(x.league),"Ordering")
    units=x.jurisdiction.to_numpy()
    summary=dict(variant=variant,omitted=omitted,method=mode,comparison=k,
                 included=" ".join(x.league),excluded=" ".join(sorted(set(CONF["primary"])-set(x.league))),
                 competitions=len(x),jurisdictions=len(set(units)),eligible=len(b),paired=len(pairs),
                 coverage_pct=100*len(pairs)/len(b),bootstrap_seed=SEED)
    individual=[]
    pooled=[]
    assoc=[]
    if cluster:
        multiplicity=cluster_weights(units)
        blocks=[]
    else:
        def make():
            d=calendar(pairs,weeks,sync)
            with np.errstate(divide="ignore",invalid="ignore"):
                league=d["sums"]/d["counts"][:,:,None]
            return dict(match_weighted=er.pooled_draws(d,"match_weighted"),equal_competition=er.pooled_draws(d,"equal_competition"),league=league,occupied=d["occupied"],calendar=d["calendar_blocks"])
        draws=store.get(key+"/calendar",make)
        summary.update(min_blocks=min(draws["occupied"]),calendar_blocks=draws["calendar"],
                       sparse=min(draws["occupied"])<10)
        blocks=[dict(variant=variant,omitted=omitted,comparison=k,method=mode,league=c,occupied=n,sparse=n<10)
                for c,n in zip(x.league,draws["occupied"])]
    for j,m in enumerate(METRICS):
        gain=groups[m+"_difference"].mean().to_numpy()
        baseline=groups[k+m+"_base"].mean().to_numpy()
        local=summary|dict(metric=m)
        if cluster:
            w=multiplicity*counts.to_numpy()
            dist=dict(match_weighted=(w@gain)/w.sum(axis=1),
                      equal_competition=(multiplicity@gain)/multiplicity.sum(axis=1))
            conditional=None
        else:
            conditional=draws["league"][:,:,j]
            dist={q:draws[q][:,j] for q in ["match_weighted","equal_competition"]}
            if variant=="jurisdiction_mean":
                dist["equal_jurisdiction"]=group_average(conditional,units).mean(axis=1)
        if section in ("pooled","all"):
            g=pd.DataFrame(dict(n=counts.values,baseline=baseline,jurisdiction=units))
            for weighting in dist:
                name=key+"/"+m+"/"+weighting
                row=store.get(name,lambda:measures(g,gain,dist,None,[weighting],local,primary)[0])
                pooled.append(row)
            if primary:
                for i,c in enumerate(x.league):
                    def single():
                        n=counts.iloc[i]
                        eligible=int((b.league==c).sum())
                        return dict(league=c,comparison=k,metric=m,eligible=eligible,paired=n,
                                    coverage_pct=100*n/eligible,baseline=baseline[i],candidate=baseline[i]-gain[i],
                                    gain=gain[i],relative_pct=100*gain[i]/baseline[i],
                                    occupied=draws["occupied"][i],sparse=draws["occupied"][i]<10,
                                    **ci(conditional[:,i]))
                    individual.append(store.get(key+"/"+m+"/league/"+c,single))
        if section=="pooled":
            continue
        for h in H:
            if h["outcome"][0]!=k:
                continue
            first=h["id"]=="H1" and m=="log_loss"
            if (section=="h1" and not first) or (section=="secondary" and first):
                continue
            predictor=x[h["feature"]].to_numpy()
            y=gain
            cond=conditional
            if variant=="jurisdiction_mean":
                predictor,y,cond=[group_average(t,units) for t in (predictor,y,cond)]
            result=store.get(key+"/"+m+"/"+h["id"],lambda:association_result(
                predictor,y,cond,units if cluster else None,primary))
            for r in result:
                assoc.append(dict(**local,hypothesis=h["id"],feature=h["feature"],n=len(y),**r))
    return pooled,individual,assoc,blocks
