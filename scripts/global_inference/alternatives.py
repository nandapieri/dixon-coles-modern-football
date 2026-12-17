"""Evaluate histories against identical held-out IDs without touching the primary archive."""
from .base import (require,metadata,read,sha,pd,np,json,REFITS,PRE,CONF,ROOT,encode)
from .histories import ALT
from .stats import Store,compute
from scripts.continental.inputs import MODELS, METRICS


def verify_files(folder,phase):
    hashes=json.loads((folder/(phase+".lock")).read_bytes())
    for name,value in hashes.items():
        require(sha(folder/(name+".csv"))==value,"Altered scenario "+str(folder))


def load_variant(folder):
    for phase in ("validation","test"):
        verify_files(folder,phase)
    p=read(folder,"test_predictions")
    require(p.training_last_date.lt(p.date).all() and p.period.eq("test").all(),"Test ordering")
    feat=read(folder,"features").iloc[0]
    choice=read(folder,"grid").query("selected").iloc[0]
    require(feat.selected_decay_xi==choice.decay_xi and
            p.loc[p.model.eq(MODELS[2]),"decay_xi"].eq(choice.decay_xi).all(),"Alternative decay")
    b=p.loc[p.model.eq("poisson"),["league","match_id","date"]].set_index("match_id")
    for m in METRICS:
        panel=p.pivot(index="match_id",columns="model",values=m)
        for i,k in enumerate("AB"):
            left,right=panel[MODELS[i]],panel[MODELS[i+1]]
            b[k+m+"_gain"]=left-right
            b[k+m+"_base"]=left
            b["pair_"+k]=(left-right).notna()
    b["common_three"]=b.pair_A & b.pair_B
    require(b.common_three.any(),"Empty test intersection")
    return b.reset_index(),feat,choice


def matched_rows(primary,other,k):
    primary=primary.set_index("match_id")
    other=other.set_index("match_id")
    require(other.index.is_unique and primary.index.is_unique and other.index.isin(primary.index).all(),
            "Invalid match identifiers")
    ids=other.index[other["pair_"+k] & primary.loc[other.index,"pair_"+k]]
    require(len(ids)>0,"Empty matched cohort")
    return primary.loc[ids],other.loc[ids]


def run_alternatives(cache,x,primary):
    plan=read(ALT,"before_fit",keep_default_na=False)
    grid,perf,features,pooled,associations,blocks=[],[],[],[],[],[]
    plan["final_status"]=plan.status.replace({"eligible":"completed"})
    seals=[]
    for name in REFITS:
        a=plan[plan.variant==name]
        lost=a[a.status.eq("infeasible")].league.tolist()
        members=a[a.status.eq("eligible")].league.tolist()
        scope="partial" if lost else "complete"
        active=x[~x.league.isin(lost)].copy()
        changed=active.copy()
        p=primary[primary.league.isin(active.league)].copy()
        parts=[p[~p.league.isin(members)]]
        for c in members:
            folder=ALT/name/c
            for phase in ["validation","test"]:
                seals.append(dict(variant=name,league=c,phase=phase,sha256=sha(folder/(phase+".lock"))))
            b,f,choice=load_variant(folder)
            parts.append(b)
            for h in CONF["hypotheses"]:
                changed.loc[changed.league.eq(c),h["feature"]]=f[h["feature"]]
            features.append(dict(variant=name,**f.to_dict()))
            grid.append(dict(variant=name,primary_decay=x.loc[x.league.eq(c),"selected_decay_xi"].item(),
                             **choice.to_dict()))
        other=pd.concat(parts,ignore_index=True)
        fingerprint=sha(ALT/"before_fit.csv")+str([s["sha256"] for s in seals if s["variant"]==name])
        store=Store(cache,dict(driver=metadata(__file__)["source"],variant_input=fingerprint))
        for k in "AB":
            left,right=matched_rows(p,other,k)
            for c in members:
                before=p[p.league.eq(c)]
                after=other[other.league.eq(c)]
                pa=before[before["pair_"+k]]
                pb=after[after["pair_"+k]]
                base=left[left.league.eq(c)]
                alt=right[right.league.eq(c)]
                require(len(base)>0 and base.index.equals(alt.index),"Comparison IDs")
                for m in METRICS:
                    col=k+m+"_gain"
                    perf.append(dict(variant=name,league=c,comparison=k,metric=m,
                        eligible_primary=len(before),eligible_variant=len(after),paired_primary=len(pa),paired_variant=len(pb),
                        coverage_primary=100*len(pa)/len(before),coverage_variant=100*len(pb)/len(after),
                        gain_primary=pa[col].mean(),gain_variant=pb[col].mean(),matched=len(base),
                        matched_primary=base[col].mean(),matched_variant=alt[col].mean(),
                        matched_change=(alt[col]-base[col]).mean()))
            # Keep full eligible denominators when restricting pair masks.
            for label,g,data in [("variant",changed,other),("matched_variant",changed,other),
                                 ("matched_primary",active,p)]:
                tmp=data.copy()
                if label!="variant":
                    tmp["pair_"+k]=tmp.match_id.isin(left.index)
                res=compute(store,g,tmp,name,k,omitted=label)
                for target,items in [(pooled,res[0]),(associations,res[2]),(blocks,res[3])]:
                    for r in items:
                        r["cohort"]=r.pop("omitted")
                        r["scope"]=scope
                        r["affected"]=" ".join(sorted(members))
                        target.append(r)
        print(name,scope,store.hits,"cached",store.new,"new",flush=True)
    for table,measure,keys in [(pooled,"gain",["weighting"]),(associations,"estimate",["hypothesis","statistic"])]:
        keys=["variant","comparison","metric"]+keys
        baseline={tuple(r[k] for k in keys):r[measure] for r in table if r["cohort"]=="matched_primary"}
        for r in table:
            if r["cohort"]=="matched_variant":
                r["matched_change"]=r[measure]-baseline[tuple(r[k] for k in keys)]
    return dict(alternative_history_feasibility=plan,alternative_history_selected_decay=pd.DataFrame(grid),
        alternative_history_features=pd.DataFrame(features),alternative_history_performance=pd.DataFrame(perf),
        alternative_history_associations=pd.DataFrame(associations),
        alternative_history_sensitivity_summary=pd.DataFrame(pooled),
        alternative_history_blocks=pd.DataFrame(blocks),alternative_history_locks=pd.DataFrame(seals))
