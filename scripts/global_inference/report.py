"""Compile immutable inference tables. This command never fits models."""
import argparse
from pathlib import Path
from .base import CACHE, OUT, ROOT, INPUT, T, PRE, CONF, metadata, read, save, require, sha, pd, np, check
from .run import infer
from .stats import family, adjust
from .alternatives import run_alternatives


def core(cache):
    (p,l,a,b),store=infer("all", cache/"statistics")
    print("Statistical checkpoints",store.hits,store.new)
    pool=p[p.variant=="primary"].copy()
    main=a[a.variant=="primary"].dropna(axis=1,how="all").copy()
    for t,member,stat in [(pool,"comparison","weighting"),(main,"hypothesis","statistic")]:
        t["member"]=t[member]
        t["family"]=[family(m,s.title() if stat=="statistic" else s,h)
                     for m,s,h in zip(t.metric,t[stat],t.member)]
    keys=["member","family","metric","p_value"]
    fam=adjust(pd.concat([pool[keys],main[keys]],ignore_index=True))
    pool,main=[t.merge(fam,on=keys,validate="1:1") for t in (pool,main)]
    for t,point,idx in [(a,"estimate",["hypothesis","statistic"]),(p,"gain",["weighting"])]:
        fields=["comparison","metric"]+idx
        base=t[t.variant=="primary"].set_index(fields)[point]
        t["change"]=t[point]-t[fields].apply(lambda r:base.get(tuple(r),np.nan),axis=1)
    eu=T/"european_statistical_inference"
    idx=["comparison","metric","statistic","feature"]
    d=main.copy()
    for name,prefix,cols in [("cross_league_association_inference","eu_",["effect_estimate","p_value","p_value_holm","hypothesis"]),
                             ("conditional_association_uncertainty","eu_conditional_",[])]:
        e=read(eu,name).query("sample=='all_11'").rename(columns={"predictor":"feature"})
        cols=cols+["ci_lower","ci_upper"]
        d=d.merge(e[idx+cols].rename(columns={c:prefix+c for c in cols}),on=idx,validate="1:1")
    require(len(d)==24,"European feature alignment")
    d["difference"]=d.estimate-d.eu_effect_estimate
    d["eu_in_pairs"]=d.eu_effect_estimate.between(d.pairs_ci_lower,d.pairs_ci_upper)
    d["eu_in_conditional"]=d.eu_effect_estimate.between(d.conditional_ci_lower,d.conditional_ci_upper)
    ll=d.query("metric=='log_loss' and statistic=='pearson'").sort_values("hypothesis").copy()
    def category(r):
        if not np.isfinite(r.estimate) or r.estimate==0:
            return "insufficient evidence"
        if r.hypothesis=="H1":
            return "nondirectional"
        if r.estimate*r.eu_effect_estimate<0:
            return "directionally inconsistent"
        return "directionally consistent "+("with statistical support" if r.adjusted_p<=.05 else "but statistically uncertain")
    ll["assessment"]=ll.apply(category,axis=1)
    for k in ["pairs","conditional"]:
        ll.loc[ll.hypothesis=="H1",k+"_includes_030"]=bool(
            ll.iloc[0][k+"_ci_lower"]<=.30<=ll.iloc[0][k+"_ci_upper"])
    ep=read(eu,"pooled_model_inference").query("sample=='pairwise' and block_length_weeks==1")
    perf=pool.merge(ep.add_prefix("eu_"),left_on=["metric","comparison","weighting"],
                    right_on=["eu_metric","eu_comparison","eu_weighting"],validate="1:1")
    require(len(perf)==8,"European estimands")
    perf["gain_ratio"]=perf.gain/perf.eu_effect_estimate
    for sample,g in read(PRE,"european_international_performance_comparison").groupby("sample"):
        if sample!="Combined":
            perf[sample+"_positive_decay_pct"]=g.positive_decay_pct.item() if len(g)==1 else g.positive_decay_pct.iloc[0]
    both=pd.concat([p.assign(kind="gain"),a.assign(kind="association")],ignore_index=True)
    results=dict(pooled_performance_inference=pool,competition_performance_inference=l,
        primary_hypothesis_inference=ll.iloc[:1],secondary_hypothesis_inference=ll.iloc[1:],
        secondary_metric_associations=d[d.metric=="rps"],spearman_association_inference=d[d.statistic=="spearman"],
        descriptive_regression_inference=main[main.statistic=="pearson"],statistical_family_results=fam,
        european_international_inference_comparison=d,external_validation_assessment=ll,
        european_pooled_comparison=perf,competition_pairs_bootstrap_summary=main,
        conditional_bootstrap_summary=main,permutation_diagnostics=main,block_inventory=b,
        prediction_reuse_sensitivity=both,bootstrap_diagnostics=pd.concat([both,l.assign(kind="individual")],ignore_index=True))
    for variant,key in [("cluster","jurisdiction_cluster_bootstrap_summary"),
                        ("long_blocks synchronized","temporal_block_sensitivity"),("coverage","coverage_sensitivity_inference")]+[
                        (v,"leave_one_"+label+"_out_inference") for v,label in
                        [("league","competition"),("jurisdiction","jurisdiction"),("region","region")]]:
        results[key]=both[both.variant.isin(variant.split())].dropna(axis=1,how="all")
    return results


def generate(cache=CACHE):
    tables=core(cache)
    tables.update(run_alternatives(cache/"alt_statistics",*check()))
    reg=pd.DataFrame(CONF["sensitivities"])
    reg["status"]="completed"
    reg.loc[reg.id=="calendar","status"]="infeasible"
    reg.loc[reg.id=="regular","status"]="infeasible for full roster, ECU and K1 completed, CHN disconnected"
    reg["evidence"]=reg.id.map(lambda v: "alternative_history_feasibility" if v in set(reg[reg["mode"]=="refit"].id)
        else {"missing":"Task 18 prediction_availability_comparison","calendar":"empty intersection"}.get(v,"prediction_reuse_sensitivity"))
    tables["sensitivity_completion_registry"]=reg
    tables["inference_execution_manifest"]=pd.DataFrame([dict(module=f.name,bootstrap_n=10000,
        permutation_n=100000,origin="2024-08-26",**metadata(f)) for f in sorted(Path(__file__).parent.glob("*.py"))])
    return tables


def publish(cache=CACHE,folder=OUT):
    files=[INPUT]
    for name,table in generate(cache).items():
        path=folder/(name+".csv")
        save(path,table)
        files.append(path)
    save(folder/"publication_input_manifest.csv",pd.DataFrame([dict(
        path=str((OUT/f.name if f.parent==folder else f).relative_to(ROOT)),sha256=sha(f)) for f in files]))
    return [f.name for f in files[1:]]+["publication_input_manifest.csv"]


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--independent",type=Path)
    opt=cli.parse_args()
    if opt.independent:
        folder=opt.independent/"tables"
        names=publish(opt.independent,folder)
        for f in names:
            require(sha(folder/f)==sha(OUT/f),"Failed reproduction "+f)
        print("Independent identical tables",len(names))
    else:
        print("Published",len(publish()))
