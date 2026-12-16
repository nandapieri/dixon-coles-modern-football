"""Descriptive associations, performance estimands and frozen prediction restrictions."""
import numpy as np
import pandas as pd
from dixon_coles_modern.cross_league_analysis import association, valid_pairs
from .inputs import (GOALS, LOW, SIGNED, ABS, CONTRAST, H, METRICS, EU, read, require, V, CONF)

SDG = "historical_avg_total_goals_sd"
SDL = "historical_dc_low_score_pct_sd"
FEATURES = [GOALS,LOW,SIGNED,ABS,CONTRAST,"validation_poisson_mae","validation_poisson_rmse",
            "validation_poisson_contrast","draw_pct",SDG,SDL,"selected_decay_xi",V,
            "score_0_0_pct","score_1_0_pct","score_0_1_pct","score_1_1_pct"]
OUTCOMES = [f"{k}_{m}_delta" for k in "AB" for m in METRICS]


def relation(g,x,y):
    a = association(g[x],g[y])
    valid = valid_pairs(g[x],g[y])
    slope = intercept = np.nan
    if a["status"]=="ok":
        slope,intercept = np.polyfit(valid.x,valid.y,1)
    return dict(feature=x,outcome=y,**a,slope=slope,intercept=intercept,r_squared=a["pearson"]**2,
                missing_n=len(g)-len(valid),missing_units=" ".join(g.loc[~g.index.isin(valid.index),"league"]))


def hypotheses(g, sample):
    require("ARG" not in set(g.league),"Supplementary Argentina")
    return pd.DataFrame([dict(sample=sample,id=h["id"],metric=m,expectation=h["expectation"],
                             **relation(g,h["feature"],h["outcome"].replace("log_loss",m)))
                         for m in METRICS for h in H])


def compare(x,e):
    a = hypotheses(x,"International")
    ref = hypotheses(e,"Europe")
    archive = read(EU,"european_cross_league_associations")
    archive = archive[(archive["sample"]=="all_11") & archive.period.eq("pretest")]
    ref = ref.merge(archive,left_on=["feature","outcome"],right_on=["predictor","outcome"],
                    suffixes=("","_archived"),validate="one_to_one")
    require(len(ref)==12,"European reference")
    for col in ("pearson","spearman"):
        require(np.allclose(ref[col],ref[col+"_archived"],atol=1e-12,rtol=0),"Frozen European estimate "+col)
    data = a.merge(ref[["id","metric","pearson_archived","spearman_archived","n","slope","intercept","r_squared"]],
                   on=["id","metric"],suffixes=("","_europe"),validate="one_to_one")
    for k in ("pearson","spearman"):
        data["europe_"+k] = data.pop(k+"_archived")
        data["difference_"+k] = data[k]-data["europe_"+k]
        data["same_sign_"+k] = np.sign(data[k])==np.sign(data["europe_"+k])
    return data


def exploratory(x):
    pairs = []
    coverage = [(V,k) for k in ["selected_decay_xi","validation_poisson_mae","validation_poisson_rmse",
                                 "validation_poisson_contrast",CONTRAST]]
    for metric in METRICS:
        a,b = [f"{k}_{metric}_delta" for k in "AB"]
        pairs.extend((k,a) for k in [GOALS,"draw_pct","validation_poisson_mae","validation_poisson_rmse"])
        pairs.extend((k,b) for k in ["selected_decay_xi","half_life_days",
                                     "validation_weighting_"+metric+"_gain",SDG,SDL])
        coverage.extend([(V,b),("A_pair_coverage_pct",a),("B_pair_coverage_pct",b)])
    return tuple(pd.DataFrame([relation(x,i,j) for i,j in p]).assign(scope="exploratory") for p in (pairs,coverage))


def aggregate(g):
    cols = FEATURES+OUTCOMES+[f"{k}_{m}_base" for k in "AB" for m in METRICS]
    a = g.groupby("jurisdiction")[cols].mean()
    a["members"] = g.groupby("jurisdiction").league.agg(" ".join)
    a["region"] = g.groupby("jurisdiction").region.first()
    return a.reset_index().rename(columns={"jurisdiction":"league"})


def pooled(g,k,m):
    gain = g[f"{k}_{m}_delta"]
    baseline = g[f"{k}_{m}_base"]
    w = g[k+"_paired_matches"]
    record = dict(eligible=g.test_n.sum(),paired=w.sum(),coverage_pct=100*w.sum()/g.test_n.sum(),
                  improved=int((gain>0).sum()),worsened=int((gain<0).sum()),tied=int((gain==0).sum()),
                  improved_pct=100*(gain>0).mean())
    for name,weights in [("match",w),("equal",None)]:
        base = np.average(baseline,weights=weights)
        value = np.average(gain,weights=weights)
        record.update({name+"_gain":value,name+"_baseline":base,name+"_candidate":base-value,
                       name+"_relative_pct":100*value/base if base else np.nan})
    return record


def performance(groups):
    rows = []
    for label,g in groups:
        counts = g.selected_decay_xi.value_counts()
        summary = dict(sample=label,competitions=len(g),jurisdictions=g.jurisdiction.nunique(),
                       small_group=len(g)<4,positive_decay_pct=100*g.selected_decay_xi.gt(0).mean(),
                       validation_common_pct=100*g.validation_common_n.sum()/g.validation_n.sum())
        for k in CONF["decay_grid"]:
            summary[f"xi_{k:g}_n"] = counts.get(k,0)
        for col in [GOALS,LOW,SIGNED,ABS,"draw_pct",CONTRAST]:
            for stat in ("mean","median","min","max","std"):
                summary[col+"_"+stat] = getattr(g[col],stat)()
        for k in "AB":
            for m in METRICS:
                rows.append(dict(**summary,comparison=k,metric=m,**pooled(g,k,m)))
    return pd.DataFrame(rows)


def restrict(x,fixtures,variant):
    frame = fixtures
    if variant=="context_test":
        frame = fixtures[fixtures.venue_context.eq("unknown")]
    if variant=="groups_test":
        frame = fixtures[~fixtures.competition_stage.isin(["championship","qualification_group","relegation_group"])]
    if variant=="context_test" and len(frame)==len(fixtures):
        return x
    y = x.set_index("league").copy()
    y["test_n"] = frame.groupby("league").size()
    for k in "AB":
        g = frame[frame["common_three" if variant=="three" else "pair_"+k]].groupby("league")
        y[k+"_paired_matches"] = g.size()
        y[k+"_pair_coverage_pct"] = 100*g.size()/y.test_n
        for metric in METRICS:
            y[k+"_"+metric+"_delta"] = g[k+metric+"_gain"].mean()
            y[k+"_"+metric+"_base"] = g[k+metric+"_base"].mean()
    return y.reset_index()


def variants(x,fixtures):
    yield "primary","",x
    yield "volume","",x[~x.league.isin("K2 QAT UAE IND AUS".split())]
    yield "india","",x[x.league.ne("IND")]
    yield "top","",x[x.division.eq(1)]
    for key in ["league","jurisdiction","region"]:
        for omit in sorted(x[key].unique()):
            yield key,omit,x[x[key].ne(omit)]
    for name in ["three","context_test","groups_test"]:
        yield name,"",restrict(x,fixtures,name)
    yield "coverage","",x
    yield "positive","",x[x.selected_decay_xi.gt(0)]
    yield "jurisdiction_mean","",x
    yield "equal","",x


def sensitivity(x,fixtures):
    rows = []
    registered = {s["id"] for s in CONF["sensitivities"] if s["mode"]=="evaluation"} - {"cluster","long_blocks","synchronized"}
    for variant,omit,data in variants(x,fixtures):
        require(variant in registered,"Unknown sensitivity")
        for k in "AB":
            if variant=="positive" and k=="A":
                continue
            g = data[data[k+"_pair_coverage_pct"]>=95] if variant=="coverage" else data
            units = aggregate(g) if variant=="jurisdiction_mean" else g
            for metric in METRICS:
                y = f"{k}_{metric}_delta"
                summary = pooled(g,k,metric)
                for h in H:
                    if h["outcome"][0]!=k:
                        continue
                    rows.append(dict(variant=variant,omitted=omit,metric=metric,id=h["id"],comparison=k,
                        included=" ".join(sorted(g.league)),excluded=" ".join(sorted(set(x.league)-set(g.league))),
                        **summary,unit_gain=units[y].mean(),**relation(units,h["feature"],y)))
    df = pd.DataFrame(rows)
    require(set(df.variant)==registered,"Registry subset mismatch")
    stats = ["pearson","spearman","match_gain","equal_gain","coverage_pct","unit_gain"]
    ref = df.loc[df.variant.eq("primary"),["metric","id",*stats]]
    df = df.merge(ref,on=["metric","id"],suffixes=("","_primary"),validate="many_to_one")
    for stat in stats:
        df["change_"+stat] = df[stat]-df.pop(stat+"_primary")
    return df


def influence(sens):
    rows = []
    omissions = sens[sens.variant.isin(["league","jurisdiction","region"])]
    for (v,m,h),g in omissions.groupby(["variant","metric","id"]):
        for measure in ("pearson","spearman"):
            changes = g["change_"+measure]
            largest = changes.abs().max()
            rows.append(dict(variant=v,metric=m,id=h,statistic=measure,minimum=g[measure].min(),
                             maximum=g[measure].max(),max_absolute_change=largest,
                             most_influential=" | ".join(g.loc[changes.abs().eq(largest),"omitted"])))
    return pd.DataFrame(rows)
