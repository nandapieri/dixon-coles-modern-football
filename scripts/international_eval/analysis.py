"""Write-once validation features and descriptive reporting on verified fits."""
import numpy as np
import pandas as pd

from dixon_coles_modern.evaluation import evaluation_summary, select_decay, PROBABILITY_COLUMNS
from dixon_coles_modern.cross_league_analysis import summarize_rho, poisson_residuals
from dixon_coles_modern.inference import match_losses
from dixon_coles_modern.extended_evaluation import SCORE_COLUMNS, SCORELINES, VALIDATION_SPECS
from .engine import PROFILE, ROOT, require, retrieve, destination, atomic, sample
from .locks import authorize, seal, verify

METRICS = ["log_loss","rps"]
MODELS = ["poisson","dixon_coles","dixon_coles_weighted"]


def write(folder, name, table):
    path = folder / (name+".csv")
    data = table.to_csv(index=False,lineterminator="\n").encode()
    if path.exists():
        require(path.read_bytes()==data, "Existing output differs "+str(path))
    else:
        atomic(path,data)
    return path.name


def add_losses(p):
    p = p.copy()
    ok = p.status.eq("ok")
    values = match_losses(p.loc[ok,"observed_outcome"],p.loc[ok,list(PROBABILITY_COLUMNS)])
    for k,v in values.items():
        require(np.isfinite(v).all(),"Nonfinite loss, stop for review")
        p.loc[ok,k] = v
    return p


def check_zero(g):
    a,b = [g[g.model.eq(m) & g.decay_xi.eq(0)].set_index("match_id").sort_index() for m in MODELS[1:]]
    require(a.index.equals(b.index),"Zero decay IDs")
    diff = a.status.ne(b.status).sum()
    ok = a.status.eq("ok") & b.status.eq("ok")
    cols = list(PROBABILITY_COLUMNS)
    error = (a.loc[ok,cols]-b.loc[ok,cols]).abs().to_numpy().max()
    require(diff==0 and error<=1e-8,f"Zero decay review required, {diff} status differences, error {error}")
    return dict(zero_max_abs_error=error,zero_status_differences=diff,zero_common_n=int(ok.sum()))


def low_scores(g):
    h,a = g.expected_home_goals.to_numpy(),g.expected_away_goals.to_numpy()
    base = np.exp(-h-a)[:,None]*np.column_stack([np.ones(len(g)),h,a,h*a])
    prob = g[list(SCORE_COLUMNS)].to_numpy()
    mass = g.raw_grid_mass.to_numpy()[:,None]
    raw = prob*mass
    error = np.max(abs(raw.sum(axis=1)-base.sum(axis=1)))
    require(error<=1e-12,f"Direct mass review {error}")
    obs = np.column_stack([(g.full_time_home_goals==i)&(g.full_time_away_goals==j) for i,j in SCORELINES])
    rows = []
    for i,cell in enumerate(["00","10","01","11","combined"]):
        def avg(x):
            return (x[:,i] if i<4 else x.sum(axis=1)).mean()
        rows.append(dict(cell=cell,n=len(g),observed=avg(obs),predicted=avg(prob),
                         residual=avg(obs)-avg(prob),fixed_rate_rho_off=avg(base/mass),
                         direct_change=avg(prob-base/mass),max_raw_mass_error=error))
    return rows


def empirical(arg):
    prefix = "argentina_supplementary" if arg else "international_scoring_profiles"
    table = pd.read_csv(PROFILE/(prefix+("_profile" if arg else "_pretest")+".csv"))
    if arg:
        from scripts.profiles.describe import stability
        cycles = pd.read_csv(PROFILE/"argentina_supplementary_cycles.csv")
        cycles["period"] = np.where(cycles.season.astype(str)=="2025","validation","development")
        from scripts.profiles.describe import profile, pretest_only
        data = pd.read_csv(ROOT/"data/processed/international_matches_candidates.csv",low_memory=False)
        pre = pretest_only(data[data.code.eq("ARG")])
        stats = stability(cycles,profile(pre[pre.period.eq("development")]))
    else:
        stats = pd.read_csv(PROFILE/"international_scoring_stability.csv")
    wide = stats.pivot(index="league",columns="metric",values=["sd","minimum","maximum","span","validation_minus_development"])
    wide.columns = [f"historical_{b}_{a}" for a,b in wide.columns]
    return table.merge(wide,on="league",validate="one_to_one")


def selection(g, fits):
    require(g.period.eq("validation").all() and fits.period.eq("validation").all(),"Validation only")
    require(set(g.configuration)=={s.name for s in VALIDATION_SPECS},"Eight configurations required")
    audit = check_zero(g)
    metrics, ids = evaluation_summary(g)
    require(np.isfinite(metrics[METRICS]).all().all(),"Nonfinite validation")
    xi,_ = select_decay(metrics)
    metrics["league"] = g.league.iloc[0]
    metrics["cycle"] = g.competitive_cycle_id.iloc[0]
    metrics["selected"] = metrics.model.eq(MODELS[2]) & metrics.decay_xi.eq(xi)
    metrics["half_life_days"] = np.log(2)/metrics.decay_xi
    metrics.loc[metrics.model.ne(MODELS[2]),"half_life_days"] = np.nan
    metrics["coverage_pct"] = 100*metrics.n_predicted/metrics.n_expected
    metrics["common_pct"] = 100*metrics.n_scored/metrics.n_expected
    metrics["zero_selected"] = xi==0
    for k,v in audit.items():
        metrics[k] = v
    for k in METRICS:
        metrics["validation_weighting_"+k+"_gain"] = metrics.loc[metrics.model.eq(MODELS[1]),k].item()-metrics[k]
        metrics.loc[metrics.model.ne(MODELS[2]),"validation_weighting_"+k+"_gain"] = np.nan
    common = g[g.match_id.isin(ids)]
    poisson = common[common.model.eq("poisson")]
    residuals = [x["residual"] for x in low_scores(poisson)[:4]]
    rho = summarize_rho(fits[fits.model.eq(MODELS[1])])
    feature = dict(league=g.league.iloc[0],validation_common_n=len(ids),selected_decay_xi=xi,
                   half_life_days=np.log(2)/xi if xi else np.inf,validation_fit_dates=fits.date.nunique(),
                   empirical_source="Task 15 development + validation",rho_source="successful validation DC dates",
                   residual_source="normalized Poisson, validation eight-way intersection")
    feature.update({"validation_dc_"+k:v for k,v in rho.items()})
    feature.update({"validation_poisson_"+k:v for k,v in poisson_residuals(residuals).items()})
    for k in METRICS:
        key = "validation_weighting_"+k+"_gain"
        feature[key] = metrics.loc[metrics.selected,key].item()
    return metrics,ids,feature


def diagnostics(p, fits, common):
    rows = []
    for (code,phase,spec),g in p.groupby(["league","period","configuration"]):
        f = fits[fits.configuration.eq(spec)&fits.league.eq(code)&fits.period.eq(phase)]
        counts = g.status.value_counts()
        rows.append(dict(league=code,period=phase,configuration=spec,eligible=len(g),
                         available=counts.get("ok",0),coverage_pct=100*g.status.eq("ok").mean(),
                         common_n=g.match_id.isin(common).sum(),fit_dates=len(f),
                         failed_dates=f.fit_status.ne("ok").sum(),
                         **{x:counts.get(x,0) for x in ["unseen_team","fit_failed","invalid_grid",
                                                       "invalid_probabilities","numerical_failure"]}))
    return pd.DataFrame(rows)


def validation(folder,arg,p,fits):
    metrics,features,common,low = [],[],[],[]
    for code,g in p.groupby("league"):
        m,ids,feature = selection(g,fits[fits.league.eq(code)])
        metrics.append(m)
        features.append(feature)
        common.extend(ids)
        for config,b in g[g.match_id.isin(ids)].groupby("configuration"):
            low.extend(dict(league=code,period="validation",configuration=config,**r) for r in low_scores(b))
    m = pd.concat(metrics)
    table = empirical(arg).merge(pd.DataFrame(features),on="league",validate="one_to_one")
    require(len(table)==len(features) and table.validation_dc_rho_median.notna().all(),"Incomplete features")
    p["common_eight"] = p.match_id.isin(common)
    ids = p[p.common_eight & p.model.eq("poisson")][["league","date","match_id"]]
    files = [write(folder,name,data) for name,data in [
        ("validation_predictions",p),("validation_fits",fits),("validation_decay_results",m),
        ("validation_common_sample",ids),("selected_decay_parameters",m[m.selected]),
        ("validation_coverage",diagnostics(p,fits,common)),("validation_low_score_diagnostics",pd.DataFrame(low))]]
    seal(folder,"validation_selection",files)
    feat = write(folder,"pretest_explanatory_features",table)
    seal(folder,"pretest_feature",[feat,"validation_selection_manifest.csv"])
    print("Selected",len(table),"competitions,",len(ids),"common fixtures",flush=True)


def finalize(step,arg):
    folder = destination(arg)
    phase = "validation" if step=="select" else "test"
    choices = authorize(phase,arg)
    p,f = retrieve(phase,arg,choices)
    p = add_losses(p)
    if phase=="validation":
        validation(folder,arg,p,f)
    else:
        report(folder,arg,p,f)

def pair_summary(g):
    require(g.period.eq("test").all() and set(g.model)==set(MODELS),"Expected three test models")
    ok = g[g.status.eq("ok")]
    index = g.match_id.unique()
    require(len(g)==len(index)*3 and not g.duplicated(["model","match_id"]).any(),"Incomplete test panel")
    available = {m:set(ok.loc[ok.model.eq(m),"match_id"]) for m in MODELS}
    all_ids = set.intersection(*available.values())
    require(all_ids,"Empty common test cohort")
    code = g.league.iloc[0]
    rows = []
    summary = dict(league=code,eligible=len(index),common_three=len(all_ids),
                   common_three_pct=100*len(all_ids)/len(index))
    for metric in METRICS:
        panel = g.pivot(index="match_id",columns="model",values=metric)
        for m in MODELS:
            summary[m+"_"+metric] = panel.loc[sorted(all_ids),m].mean()
        for letter,left,right in zip("AB",MODELS,MODELS[1:]):
            pair = available[left] & available[right]
            for scope,ids in [("pairwise",pair),("common_three",all_ids)]:
                baseline,candidate = (panel.loc[sorted(ids),m] for m in (left,right))
                delta = baseline-candidate
                require(np.isfinite(delta).all() and len(ids)>0,"Invalid paired losses")
                b = baseline.mean()
                gain = delta.mean()
                rows.append(dict(league=code,metric=metric,comparison=letter,scope=scope,
                    baseline=left,candidate=right,eligible=len(index),n=len(ids),
                    baseline_available=len(available[left]),candidate_available=len(available[right]),
                    coverage_pct=100*len(ids)/len(index),baseline_loss=b,candidate_loss=candidate.mean(),
                    gain=gain,relative_pct=100*gain/b if b else np.nan,
                    improved=int((delta>0).sum()),worsened=int((delta<0).sum()),tied=int((delta==0).sum())))
                if scope=="pairwise":
                    summary[letter+"_n"] = len(ids)
                    summary[letter+"_coverage_pct"] = 100*len(ids)/len(index)
                    summary[letter+"_"+metric+"_delta"] = gain
    return rows, summary, all_ids


def pool(table):
    rows = []
    keys = ["metric","comparison","scope"]
    for key,g in table.groupby(keys):
        for mode,weight in [("matches",g.n),("competitions",None)]:
            means = {k:np.average(g[k],weights=weight) for k in ["baseline_loss","candidate_loss","gain"]}
            rows.append(dict(zip(keys,key)) | means | dict(weighting=mode,n=g.n.sum(),
                        relative_pct=100*means["gain"]/means["baseline_loss"] if means["baseline_loss"] else np.nan,
                        improved=int((g.gain>0).sum()),worsened=int((g.gain<0).sum()),tied=int((g.gain==0).sum())))
    return pd.DataFrame(rows)


def report(folder,arg,p,f):
    # No validation selection is performed in the test reporting path.
    pre = pd.read_csv(folder/"pretest_explanatory_features.csv")
    v = pd.read_csv(folder/"validation_predictions.csv",low_memory=False,keep_default_na=False)
    vf = pd.read_csv(folder/"validation_fits.csv",low_memory=False)
    rows,summary,low,performance,common = [],[],[],[],[]
    for code,g in p.groupby("league"):
        paired,s,ids = pair_summary(g)
        if g.loc[g.model.eq(MODELS[2]),"decay_xi"].iloc[0]==0:
            s.update(check_zero(g))
        summary.append(s)
        rows.extend(paired)
        common.extend(ids)
        for m,b in g[g.match_id.isin(ids)].groupby("model"):
            low.extend(dict(league=code,configuration=m,period="test_retrospective",**r) for r in low_scores(b))
            performance.append(dict(league=code,model=m,scope="common_three",n=len(b),
                               log_loss=b.log_loss.mean(),rps=b.rps.mean()))
    p["common_three"] = p.match_id.isin(common)
    for letter,left,right in zip("AB",MODELS,MODELS[1:]):
        successful = p.status.eq("ok") & p.model.isin([left,right])
        paired_ids = p.loc[successful,"match_id"].value_counts()
        p["pair_"+letter] = p.match_id.isin(paired_ids[paired_ids.eq(2)].index)
    pairs = pd.DataFrame(rows)
    summary = pd.DataFrame(summary).merge(pre[["league","selected_decay_xi","half_life_days",
        "validation_common_n"]],on="league",validate="one_to_one")
    fit_history = pd.concat([vf,f],ignore_index=True)
    rho = fit_history[fit_history.rho.notna() & fit_history.fit_status.eq("ok")]
    keys = ["league","period","configuration"]
    rho_summary = pd.DataFrame([dict(zip(keys,k))|summarize_rho(b) for k,b in rho.groupby(keys)])
    full = pd.concat([v,p],ignore_index=True)
    bad = full[full.status.ne("ok")].copy()
    # penaltyblog rejects some raw grids before our adapter can inspect them.
    bad["failure_kind"] = bad.status.replace({"invalid_probabilities":"invalid_normalized_probabilities"})
    bad.loc[bad.error.str.contains("goal_matrix",na=False),"failure_kind"] = "invalid_grid"
    coverage = pd.concat([pd.read_csv(folder/"validation_coverage.csv"),diagnostics(p,f,common)])
    detail = bad.groupby(["league","period","configuration","failure_kind"]).size()
    for kind in ("invalid_grid","invalid_normalized_probabilities"):
        coverage["diagnosed_"+kind] = [detail.get((x.league,x.period,x.configuration,kind),0) for x in coverage.itertuples()]
    data = sample(arg)
    split = data.groupby(["league","period","competitive_cycle_id"]).agg(
        eligible=("match_id","size"),first=("match_date","min"),last=("match_date","max"),
        dates=("date","nunique")).reset_index()
    files = [write(folder,name,table) for name,table in [
        ("test_predictions_international",p),("fixture_level_losses",p[["league","match_id","date",
            "model","fit_id","status","log_loss","rps","pair_A","pair_B","common_three"]]),
        ("model_performance_international",pd.DataFrame(performance)),
        ("pairwise_performance_differences",pairs),("pooled_descriptive_performance",pool(pairs)),
        ("low_score_diagnostics",pd.DataFrame(low)),("optimization_diagnostics",fit_history),
        ("rho_fit_history",rho),("rho_summary",rho_summary),("prediction_coverage",coverage),
        ("unseen_team_diagnostics",bad[bad.status.eq("unseen_team")][["league","period","date","match_id",
            "home_team","away_team","home_prior","away_prior","error"]].drop_duplicates()),
        ("prediction_failures",bad[["league","date","period","configuration","match_id","status","failure_kind","error","fit_id"]]),
        ("data_split_summary",split),("cross_league_model_summary",summary)]]
    seal(folder,"execution",files+["validation_selection_manifest.csv","pretest_feature_manifest.csv"])
    print("Finalized",folder,len(p),"test records",flush=True)
