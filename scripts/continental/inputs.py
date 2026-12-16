"""Read the approved archives. No fitting or selection entry points."""
import json
import warnings
import numpy as np
import pandas as pd
from scripts.international_eval.engine import preflight, destination, ROOT, sha
from scripts.international_eval.locks import verify
from scripts.validate_study3_protocol import require, CONFIG, MANIFEST, DATA

T = ROOT / "results/tables"
EU = T / "european_cross_league_analysis"
REG = T / "study3_protocol"
OUT = T / "international_cross_league_analysis"
FIG = ROOT / "results/figures/international_cross_league_analysis"
METRICS = ("log_loss","rps")
MODELS = ("poisson","dixon_coles","dixon_coles_weighted")
GOALS, LOW = "avg_total_goals","dc_low_score_pct"
SIGNED, ABS, CONTRAST = "validation_dc_rho_median","validation_dc_rho_median_abs","validation_poisson_abs_contrast"
V = "validation_common_pct"
CONF = json.loads((ROOT/CONFIG).read_text())
H = CONF["hypotheses"]


def read(folder, name, **kwargs):
    # Preserve the binary float represented by each archived decimal.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="The 'float_precision' argument is deprecated.*")
        return pd.read_csv(folder/(name+".csv"),float_precision="round_trip",low_memory=False,**kwargs)


def guard():
    preflight()
    for arg in (False,True):
        for name in ("validation_selection","pretest_feature","execution"):
            verify(destination(arg),name)


def manifest(outputs):
    paths = [ROOT/CONFIG, ROOT/MANIFEST, ROOT/DATA, ROOT/"docs/study3_researcher_approval.md",
             T/"scoring_profiles_by_season.csv",T/"extended_evaluation/data_split_summary.csv",
             T/"cross_league_analysis/argentina_case_study.csv"]
    for folder in (REG,EU,destination(False),destination(True)):
        paths.extend(folder.glob("*.csv"))
    items = [dict(kind="input",path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in sorted(paths)]
    items.extend(dict(kind="derived",path=str((OUT/p.name).relative_to(ROOT)),sha256=sha(p))
                 for p in sorted(outputs))
    return pd.DataFrame(items)


def check_panel(p, key, width, n):
    require(len(p)==n*width and p.match_id.nunique()==n and not p.duplicated(["match_id",key]).any()
            and p.groupby("league")[key].nunique().eq(width).all(),"Missing or duplicate forecast")
    require(p.training_last_date.lt(p.date).all(),"Training cutoff")


def panel(test,loss):
    keys = ["league","date","match_id","model","fit_id","status","pair_A","pair_B","common_three"]
    merged = test.merge(loss,on=keys,validate="one_to_one",suffixes=("","_ledger"))
    require(len(merged)==len(test)==len(loss),"Loss keys")
    for metric in METRICS:
        require(merged[metric].equals(merged[metric+"_ledger"]) and
                np.isfinite(merged[metric]).equals(merged.status.eq("ok")),"Loss mismatch")
    wide = test.pivot(index="match_id",columns="model",values=list(METRICS))
    base = test[test.model.eq("poisson")].set_index("match_id").copy()
    for metric in METRICS:
        for i,k in enumerate("AB"):
            left,right = [wide[metric,m].reindex(base.index) for m in MODELS[i:i+2]]
            base[k+metric+"_base"] = left
            base[k+metric+"_gain"] = left-right
            require(base["pair_"+k].equals((left-right).notna()),"Pair inconsistency")
    require(base.common_three.equals(base.pair_A & base.pair_B),"Three-model IDs")
    return base.reset_index()


def international(arg=False):
    folder = destination(arg)
    x = read(folder,"pretest_explanatory_features").set_index("league").sort_index().copy()
    expected = CONF["supplementary" if arg else "primary"]
    require(set(x.index)==set(expected) and x.index.is_unique,"Roster mismatch")
    roster = read(REG,"frozen_competition_sample").set_index("code").loc[x.index]
    for k in ["jurisdiction","division","development","validation","test","development_n",
              "validation_n","test_n","research_status"]:
        x[k] = roster[k]
    require(x.region.equals(roster.region),"Inventory regions")
    meta = pd.read_csv(ROOT/DATA,usecols=["code","confederation"]).drop_duplicates().set_index("code")
    x["confederation"] = meta.confederation
    x["sample"] = "Argentina" if arg else "International"
    split = read(folder,"data_split_summary").groupby(["league","period"]).eligible.sum().unstack()
    for k,n in zip(("development","validation","test"),(2216,480,480) if arg else (20153,5165,5215)):
        require(split[k].equals(x[k+"_n"]) and split[k].sum()==n,"Period count "+k)
    val = read(folder,"validation_predictions")
    test = read(folder,"test_predictions_international")
    check_panel(val,"configuration",8,x.validation_n.sum())
    check_panel(test,"model",3,x.test_n.sum())
    base = panel(test,read(folder,"fixture_level_losses"))
    valid = val.status.eq("ok").groupby(val.match_id).transform("all")
    ids = set(val.loc[valid,"match_id"])
    require(valid.equals(val.common_eight) and ids==set(read(folder,"validation_common_sample").match_id)
            and len(ids)==(479 if arg else 4921),"Validation intersection")
    selected = read(folder,"selected_decay_parameters").set_index("league").loc[x.index]
    require(selected.n_scored.equals(x.validation_common_n) and selected.decay_xi.equals(x.selected_decay_xi),
            "Selection discrepancy")
    x[V] = 100*x.validation_common_n/x.validation_n
    if not arg:
        for c,n,d in [("K2",127,234),("QAT",91,132),("UAE",139,182)]:
            require((x.at[c,"validation_common_n"],x.at[c,"validation_n"])==(n,d),"Coverage audit")
    fits = read(folder,"optimization_diagnostics")
    rho = read(folder,"rho_fit_history")
    require(set(rho.fit_id)==set(fits.loc[fits.rho.notna(),"fit_id"]) and rho.fit_id.is_unique,"Rho IDs")
    coverage = read(folder,"prediction_coverage")
    extra = {}
    for (period,spec),g in coverage.groupby(["period","configuration"]):
        data = val if period=="validation" else test
        f = fits[(fits.period==period)&(fits.configuration==spec)]
        a = data[data.configuration.eq(spec)]
        idx = g.set_index("league").sort_index().copy()
        require(a[a.status.eq("ok")].groupby("league").size().equals(idx.available),"Availability")
        failed = f.fit_status.ne("ok").groupby(f.league).sum()
        require(failed.equals(idx.failed_dates),"Fit count")
        prefix = period+"_"+spec if period=="validation" else f.model.iloc[0]
        for field in ("coverage_pct","failed_dates","available"):
            extra.setdefault(prefix+"_"+field,{ }).update(idx[field].to_dict())
        extra.setdefault(prefix+"_successful_dates",{}).update((idx.fit_dates-failed).to_dict())
    x = x.join(pd.DataFrame(extra)).copy()
    require(x.validation_dixon_coles_successful_dates.equals(x.validation_dc_rho_fit_n),"Validation rho count")
    pairs = read(folder,"pairwise_performance_differences")
    for k,n in zip("AB",(419,478) if arg else (5127,5124)):
        mask = base["pair_"+k]
        require(mask.sum()==n,"Pair count")
        for metric in METRICS:
            b = pairs[(pairs.scope=="pairwise")&(pairs.metric==metric)&(pairs.comparison==k)].set_index("league").loc[x.index]
            raw = base[mask].groupby("league")[k+metric+"_gain"].agg(["mean","size"])
            require(raw["size"].equals(b.n) and np.allclose(raw["mean"],b.gain,atol=1e-14,rtol=0)
                    and np.allclose(b.baseline_loss-b.candidate_loss,b.gain,atol=1e-14,rtol=0),"Paired loss check")
            x[k+"_paired_matches"] = b.n
            x[k+"_pair_coverage_pct"] = b.coverage_pct
            x[f"{k}_{metric}_delta"] = b.gain
            x[f"{k}_{metric}_base"] = b.baseline_loss
    required = [h[key] for h in H for key in ("feature","outcome")]
    require(np.isfinite(x[required]).all().all(),"Incomplete hypotheses")
    return x.rename_axis("league").reset_index(),base,val


def europe():
    e = read(EU,"european_competition_features").set_index("league")
    require(len(e)==11 and set(e.index)==set(CONF["european_reference"]),"European sample")
    e = e.drop(columns=[c for c in e if c.startswith(("test_","three_")) and c!="test_n"])
    e = e.assign(jurisdiction=e.country,region="Europe",sample="Europe",confederation="UEFA",
                 research_status="reference",division=[{"I2":2,"SP2":2,"D2":2,"E2":3}.get(k,1) for k in e.index])
    splits = read(T/"extended_evaluation","data_split_summary")
    for phase,g in splits.groupby("phase"):
        e[phase] = g.set_index("league").periods
        e[phase+"_n"] = g.set_index("league").n_matches
    e[V] = 100*e.validation_common_n/e.validation_n
    perf = read(EU,"european_model_performance")
    for (k,m),g in perf[perf["sample"]=="pairwise"].groupby(["comparison","metric"]):
        e[k+"_"+m+"_base"] = g.set_index("league").baseline_loss
    seasons = read(T,"scoring_profiles_by_season")
    for k in (GOALS,LOW):
        e["historical_"+k+"_sd"] = seasons[seasons.profile.eq("pretest")].groupby("league")[k].std()
    return e.reset_index()


def combine(x,e):
    c = pd.concat([x,e],ignore_index=True)
    require(len(c)==c.league.nunique()==30 and "ARG" not in set(c.league),"Supplementary overlap")
    return c
