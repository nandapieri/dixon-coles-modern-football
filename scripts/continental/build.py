"""Reproduce the Task 18 descriptive tables from verified local archives."""
from pathlib import Path
from .inputs import (OUT, H, METRICS, CONF, REG, V, read, guard, international, europe,
                     combine, manifest, require, pd, np)
from .describe import (compare, hypotheses, exploratory, aggregate, performance, sensitivity, influence)
from .diagnostics import availability, redistribution, cases


def build(folder=OUT):
    guard()
    x,b,v = international()
    arg,_,_ = international(True)
    e = europe()
    combined = combine(x,e)
    j = aggregate(x)
    require(len(j)==16,"Jurisdiction count")
    comp = compare(x,e)
    exp,cov = exploratory(x)
    sens = sensitivity(x,b)
    composition,clusters,reasons = availability(v,b)
    cells,retro,links = redistribution(x,b)
    pooled_cells = []
    for cell,g in cells.groupby("cell"):
        values = {k:np.average(g[k],weights=g.n) for k in g.columns
                  if k not in ["league","cell","n","max_raw_mass_error"]}
        pooled_cells.append(dict(cell=cell,fixtures=g.n.sum(),**values,
                                 A_narrower=int(g.A_narrowing.gt(0).sum()),
                                 B_narrower=int(g.B_narrowing.gt(0).sum())))
    illustrations,argent = cases(combined,arg)
    registry = read(REG,"sensitivity_analysis_registry")
    registry["task18"] = registry.id.map(lambda k:"descriptive" if k in set(sens.variant)|{"missing"}
        else "infeasible" if k=="calendar" else "deferred")
    require(b.groupby("league").date.min().max()>b.groupby("league").date.max().min(),"Calendar check")
    coverage = x[["league","validation_n","validation_common_n",V,"selected_decay_xi",
                  "test_n","A_pair_coverage_pct","B_pair_coverage_pct"]].copy()
    coverage["excluded"] = coverage.validation_n-coverage.validation_common_n
    for status in ["fit_failed","unseen_team","invalid_probabilities"]:
        coverage[status+"_fixtures"] = coverage.league.map(
            v[v.status.eq(status)].groupby("league").match_id.nunique()).fillna(0).astype(int)
    # Export eligible IDs including failed rows. Each metric retains its own baseline and gain.
    fields = ["league","date","match_id","pair_A","pair_B","common_three","competition_stage","venue_context"]
    fields += [k+m+suffix for k in "AB" for m in METRICS for suffix in ["_base","_gain"]]
    ledger = b[fields].copy()
    ledger["week_start"] = pd.to_datetime(ledger.date).dt.to_period("W-SUN").dt.start_time
    ledger["block_index"] = (ledger.week_start-pd.Timestamp(CONF["inference"]["anchor"])).dt.days//7
    tables = dict(international_competition_features=x,international_hypothesis_associations=comp,
        international_descriptive_regressions=comp[["id","metric","feature","outcome","n","slope","intercept","r_squared"]],
        international_exploratory_associations=exp,
        european_international_performance_comparison=performance([("Europe",e),("International",x),("Combined",combined)]),
        european_international_hypothesis_comparison=comp,combined_competition_features=combined,
        combined_descriptive_associations=hypotheses(combined,"Combined supplementary"),
        regional_descriptive_summary=performance(combined.groupby("region")),jurisdiction_level_summary=j.rename(columns={"league":"jurisdiction"}),
        jurisdiction_level_associations=hypotheses(j,"International jurisdictions"),
        validation_coverage_diagnostics=coverage,prediction_availability_comparison=composition,
        availability_by_date_team_stage=clusters,validation_failure_reasons=reasons,
        coverage_exploratory_associations=cov,international_sensitivity_analysis=sens,
        sensitivity_execution_status=registry,omission_influence=influence(sens),
        international_low_score_redistribution=cells,pooled_scoreline_diagnostics=pd.DataFrame(pooled_cells),retrospective_test_diagnostics=retro,
        retrospective_residual_associations=links,international_comparative_case_studies=illustrations,
        argentina_supplementary_comparison=argent,task19_fixture_index=ledger)
    for k,name in [("league","competition"),("jurisdiction","jurisdiction"),("region","region")]:
        tables["leave_one_"+name+"_out"] = sens[sens.variant.eq(k)]
    folder = Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    outputs = []
    for name,g in tables.items():
        path = folder/(name+".csv")
        g.to_csv(path,index=False,lineterminator="\n")
        outputs.append(path)
    manifest(outputs).to_csv(folder/"task19_input_manifest.csv",index=False,lineterminator="\n")
    return tables


if __name__=="__main__":
    build()
