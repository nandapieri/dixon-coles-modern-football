"""Build descriptive Task 25 comparisons from archived outputs only."""
from __future__ import annotations

from pathlib import Path
import json

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/tables/mens_womens_comparative_analysis"
WOMEN = ROOT / "results/tables/womens_football_model_evaluation"
EURO_CODES = ["E0", "SP1", "D1", "I1", "F1", "SP2", "I2", "P1", "E2", "N1", "D2"]


def read(path: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / path)


def build() -> dict[str, pd.DataFrame]:
    OUT.mkdir(parents=True, exist_ok=True)
    intl_prof = read("results/tables/international_scoring_profiles/international_scoring_profiles_pretest.csv")
    euro_prof = read("results/tables/scoring_profiles_pretest.csv").query("league in @EURO_CODES").copy()
    assert set(euro_prof.league) == set(EURO_CODES) and not euro_prof.league.duplicated().any()
    male_prof = pd.concat([intl_prof, euro_prof], ignore_index=True)
    assert male_prof.league.nunique() == 30
    male_prof["gender"] = "Men"
    male_prof["profile_source"] = "Study 3 international pretest / archived European pretest"
    women_prof = read("results/tables/womens_football_model_evaluation/pretest_explanatory_features.csv")
    women_prof = women_prof.rename(columns={"league": "competition"})
    women_prof["league"] = women_prof.competition
    women_prof["n_matches"] = women_prof.n_matches
    women_prof["first_date"] = women_prof.development_validation_first_date
    women_prof["last_date"] = women_prof.development_validation_last_date
    women_prof["n_periods"] = pd.NA
    women_prof["gender"] = "Women"
    women_prof["profile_source"] = "Study 4 development + validation"
    profile_cols = ["gender", "league", "n_matches", "first_date", "last_date", "n_periods", "avg_total_goals", "avg_home_goals", "avg_away_goals", "draw_pct", "score_0_0_pct", "score_1_0_pct", "score_0_1_pct", "score_1_1_pct", "dc_low_score_pct", "profile_source"]
    profiles = pd.concat([male_prof.reindex(columns=profile_cols), women_prof.reindex(columns=profile_cols)], ignore_index=True)
    profiles.to_csv(OUT / "harmonized_pretest_profiles.csv", index=False)

    # Men's archived model results: 19 international + 11 European, unique by competition ID.
    im = read("results/tables/international_model_evaluation/cross_league_model_summary.csv")
    irho = read("results/tables/international_model_evaluation/rho_summary.csv")
    ip = intl_prof[["league", "country", "competition"]]
    im = im.merge(ip, on="league", how="left", validate="one_to_one")
    im_rows = []
    for _, r in im.iterrows():
        base_ll_a,base_rps_a=r.poisson_log_loss,r.poisson_rps
        base_ll_b,base_rps_b=r.dixon_coles_log_loss,r.dixon_coles_rps
        def imrho(period, configuration):
            z=irho[(irho.league.eq(r.league))&irho.period.eq(period)&irho.configuration.eq(configuration)]
            return z.rho_median.iloc[0] if len(z) else pd.NA
        wc=f"dixon_coles_weighted_xi_{r.selected_decay_xi:g}"
        im_rows.append(dict(gender="Men", league=r.league, country=r.country, competition=r.competition,
                            selected_xi=r.selected_decay_xi, A_n=r.A_n, B_n=r.B_n,
                            A_ll_gain=r.A_log_loss_delta, A_rps_gain=r.A_rps_delta,
                            B_ll_gain=r.B_log_loss_delta, B_rps_gain=r.B_rps_delta,
                            A_ll_relative_pct=100*r.A_log_loss_delta/base_ll_a,A_rps_relative_pct=100*r.A_rps_delta/base_rps_a,
                            B_ll_relative_pct=100*r.B_log_loss_delta/base_ll_b,B_rps_relative_pct=100*r.B_rps_delta/base_rps_b,
                            common_three_n=r.common_three, poisson_coverage_pct=r.common_three_pct,
                            dc_coverage_pct=r.common_three_pct, weighted_coverage_pct=r.common_three_pct,
                            validation_rho=imrho("validation","dixon_coles"),test_rho=imrho("test","dixon_coles"),
                            validation_weighted_rho=imrho("validation",wc),test_weighted_rho=imrho("test",wc),
                            result_archive="Study 3 international archive"))
    ef = read("results/tables/european_cross_league_analysis/european_competition_features.csv")
    for _, r in ef.iterrows():
        im_rows.append(dict(gender="Men", league=r.league, country=r.country, competition=r.competition,
                            selected_xi=r.selected_decay_xi, A_n=r.A_paired_matches, B_n=r.B_paired_matches,
                            A_ll_gain=r.A_log_loss_delta, A_rps_gain=r.A_rps_delta,
                            B_ll_gain=r.B_log_loss_delta, B_rps_gain=r.B_rps_delta,
                            A_ll_relative_pct=r.A_log_loss_relative_pct,A_rps_relative_pct=r.A_rps_relative_pct,
                            B_ll_relative_pct=r.B_log_loss_relative_pct,B_rps_relative_pct=r.B_rps_relative_pct,
                            common_three_n=r.test_three_model_n, poisson_coverage_pct=r.poisson_coverage_pct,
                            dc_coverage_pct=r.dixon_coles_coverage_pct, weighted_coverage_pct=r.dixon_coles_weighted_coverage_pct,
                            validation_rho=r.validation_dc_rho_median,test_rho=r.test_dc_rho_median,
                            validation_weighted_rho=r.validation_weighted_rho_median,test_weighted_rho=r.test_weighted_rho_median,
                            result_archive="European archived analysis"))
    men_models = pd.DataFrame(im_rows)
    assert len(men_models) == 30 and men_models.league.nunique() == 30
    wp = read("results/tables/womens_football_model_evaluation/paired_comparisons.csv").query("scope == 'pairwise'")
    all_w_pairs=read("results/tables/womens_football_model_evaluation/paired_comparisons.csv")
    common=all_w_pairs.groupby(["scope","comparison","metric"]).apply(
        lambda g: pd.Series(dict(competitions=g.league.nunique(),paired_matches=int(g.n.sum()),
                                 match_weighted_gain=(g.n*g.gain).sum()/g.n.sum(),equal_competition_gain=g.gain.mean())),
        include_groups=False).reset_index()
    common.to_csv(OUT/"women_pairwise_vs_common_three.csv",index=False)
    women_perf = read("results/tables/womens_football_model_evaluation/per_competition_performance.csv")
    wrows=[]
    whist=read("results/tables/womens_football_model_evaluation/rho_fit_history.csv")
    for league,g in wp.groupby("league"):
        val={}
        for _,r in g.iterrows(): val[f"{r.comparison}_{r.metric}_gain"]=r.gain; val[f"{r.comparison}_n"]=r.n
        sub=women_perf[women_perf.league.eq(league)].set_index("model")
        weighted=sub.loc["dixon_coles_weighted"]
        sel=read("results/tables/womens_football_model_evaluation/validation_selections.csv").set_index("league").loc[league]
        h=whist[whist.league.eq(league)]
        vals={}
        for period in ("validation","test"):
            dc=h[(h.period.eq(period)) & h.model.eq("dixon_coles")].rho.dropna()
            weighted_rhos=h[(h.period.eq(period)) & h.model.eq("dixon_coles_weighted") & (h.decay_xi.sub(sel.selected_xi).abs()<1e-10)].rho.dropna()
            vals[f"{period}_rho"]=dc.median() if len(dc) else pd.NA
            vals[f"{period}_weighted_rho"]=weighted_rhos.median() if len(weighted_rhos) else pd.NA
        baseline_a=wp[(wp.league.eq(league))&(wp.comparison.eq("A"))].set_index("metric").baseline
        baseline_b=wp[(wp.league.eq(league))&(wp.comparison.eq("B"))].set_index("metric").baseline
        wrows.append(dict(gender="Women",league=league,country=league.split(" — ")[0],competition=league,
                          selected_xi=sel.selected_xi,A_n=val["A_n"],B_n=val["B_n"],
                          A_ll_gain=val["A_log_loss_gain"],A_rps_gain=val["A_rps_gain"],B_ll_gain=val["B_log_loss_gain"],B_rps_gain=val["B_rps_gain"],
                          A_ll_relative_pct=100*val["A_log_loss_gain"]/baseline_a["log_loss"],A_rps_relative_pct=100*val["A_rps_gain"]/baseline_a["rps"],
                          B_ll_relative_pct=100*val["B_log_loss_gain"]/baseline_b["log_loss"],B_rps_relative_pct=100*val["B_rps_gain"]/baseline_b["rps"],**vals,
                          common_three_n=int(sub.common_three_n.min()),poisson_coverage_pct=sub.loc["poisson","coverage_pct"],
                          dc_coverage_pct=sub.loc["dixon_coles","coverage_pct"],weighted_coverage_pct=weighted.coverage_pct,
                          result_archive="Study 4 frozen Task 24"))
    women_models=pd.DataFrame(wrows)
    models=pd.concat([men_models,women_models],ignore_index=True)
    models.to_csv(OUT/"competition_model_comparison.csv",index=False)

    # Outcome-level paired losses, filtered to frozen selected weighted xi.
    pred=read("results/tables/womens_football_model_evaluation/test_predictions.csv")
    pred=pred[pred.period.eq("test")].copy()
    all_test_predictions=pred.copy()
    selected=read("results/tables/womens_football_model_evaluation/validation_selections.csv").set_index("league").selected_xi.to_dict()
    pred=pred[(pred.model.eq("poisson") & pred.configuration.eq("poisson")) | (pred.model.eq("dixon_coles") & pred.configuration.eq("dixon_coles")) | ((pred.model.eq("dixon_coles_weighted")) & pred.apply(lambda r: abs(float(r.decay_xi)-selected.get(r.league,999)) < 1e-10,axis=1))]
    pred=pred.drop_duplicates(["league","match_id","model"])
    wide=pred.pivot_table(index=["league","match_id","date","home_team","away_team","home_goals","away_goals"],columns="model",values="log_loss",aggfunc="first").reset_index()
    ds=[]
    for comp,g in wide.groupby("league"):
        for key,b,c in [("A","poisson","dixon_coles"),("B","dixon_coles","dixon_coles_weighted")]:
            x=g.dropna(subset=[b,c]).copy(); x["comparison"]=key; x["loss_gain"]=x[b]-x[c]; x["baseline_loss"]=x[b];x["candidate_loss"]=x[c];ds.append(x)
    diffs=pd.concat(ds,ignore_index=True)
    diffs.to_csv(OUT/"fixture_loss_differences.csv",index=False)
    dist=diffs.groupby(["league","comparison"]).loss_gain.agg(n="count",mean="mean",median="median",sd="std",min="min",p01=lambda s:s.quantile(.01),p05=lambda s:s.quantile(.05),p95=lambda s:s.quantile(.95),p99=lambda s:s.quantile(.99),max="max").reset_index()
    dist.to_csv(OUT/"fixture_loss_difference_distribution.csv",index=False)
    extreme=diffs.assign(abs_gain=diffs.loss_gain.abs()).sort_values("abs_gain",ascending=False).groupby("comparison").head(20)
    extreme.to_csv(OUT/"extreme_fixture_loss_differences.csv",index=False)

    # Contributions / leave-one-out for women's aggregate only, preserving pair denominators.
    contrib=[];loo=[]
    for comp,g in wp.groupby("league"):
        for _,r in g.iterrows():
            contrib.append(dict(league=comp,comparison=r.comparison,metric=r.metric,n=r.n,gain=r.gain,weighted_contribution=r.n*r.gain))
    contributions=pd.DataFrame(contrib)
    for (comparison,metric),g in contributions.groupby(["comparison","metric"]):
        total=g.weighted_contribution.sum()
        g=g.copy();g["share_of_net_contribution_pct"]=100*g.weighted_contribution/total if total else pd.NA
        contributions.loc[g.index,"share_of_net_contribution_pct"]=g.share_of_net_contribution_pct
        for _,r in g.iterrows():
            rem=g[g.league.ne(r.league)]
            loo.append(dict(comparison=comparison,metric=metric,omitted_competition=r.league,
                            match_weighted_gain=rem.weighted_contribution.sum()/rem.n.sum(),
                            equal_competition_gain=rem.gain.mean()))
    contributions.to_csv(OUT/"women_gain_contributions.csv",index=False)
    pd.DataFrame(loo).to_csv(OUT/"women_leave_one_competition_out.csv",index=False)

    cov=read("results/tables/womens_football_model_evaluation/prediction_coverage.csv")
    cov.to_csv(OUT/"women_prediction_coverage.csv",index=False)
    failures=read("results/tables/womens_football_model_evaluation/prediction_failures.csv")
    failures.to_csv(OUT/"women_prediction_failures.csv",index=False)
    invalid=failures[failures.status.eq("invalid_probabilities")]
    invalid.to_csv(OUT/"invalid_probability_cases.csv",index=False)
    test_failures=failures[failures.period.eq("test")]
    fail_summary=test_failures.groupby(["league","period","match_id","date","status"],dropna=False).agg(configuration_rows=("configuration","size"),configurations=("configuration",lambda s:"; ".join(sorted(set(map(str,s)))))).reset_index()
    fixture_meta=all_test_predictions.drop_duplicates(["league","match_id"])[["league","match_id","home_team","away_team","home_goals","away_goals","reported_status","competition_stage","cycle","source"]]
    fail_summary=fail_summary.merge(fixture_meta,on=["league","match_id"],how="left",validate="many_to_one")
    fail_summary.to_csv(OUT/"excluded_fixture_diagnostics.csv",index=False)
    decay=read("results/tables/womens_football_model_evaluation/validation_decay_results.csv")
    decay[decay.league.str.contains("Norway|Sweden",case=False)].to_csv(OUT/"norway_sweden_validation_decay.csv",index=False)

    # Matched feasibility records only; archive cannot satisfy the frozen matched design as-is.
    matches={"England — WSL":"E0","Germany — Frauen-Bundesliga":"D1","Spain — Liga F":"SP1","Italy — Serie A Femminile":"I1","France — Première Ligue":"F1","Norway — Toppserien":"N1","Sweden — Damallsvenskan":"SWE","USA — NWSL":"USA","Australia — A-League Women":"AUS","Brazil — Brasileirão Feminino A1":"BRA"}
    mf=[]
    for _,r in women_models.iterrows():
        code=matches.get(r.league)
        mf.append(dict(women_competition=r.league,possible_men_analogue=code or "none in archived 30",archive_has_competition=bool(code and code in set(men_models.league)),
                       same_calendar_window_verified=False,identical_protocol_and_validation_selection=False,matched_evaluation_executed=False,
                       decision="not feasible from existing archived predictions; no matched refit authorized"))
    matched=pd.DataFrame(mf);matched.to_csv(OUT/"matched_comparison_feasibility.csv",index=False)
    # Descriptive pooled summaries use archived paired gains, with distinct match-weighted
    # and equal-competition estimands; no uncertainty intervals or formal tests.
    pooled=[]
    for gender, frame in [("Women", wp)]:
        for (comparison,metric),g in frame.groupby(["comparison","metric"]):
            pooled.append(dict(gender=gender,comparison=comparison,metric=metric,n_competitions=g.league.nunique(),
                               paired_matches=int(g.n.sum()),match_weighted_gain=(g.n*g.gain).sum()/g.n.sum(),
                               equal_competition_gain=g.gain.mean()))
    for gender,g in models[models.gender.eq("Men")].groupby("gender"):
        for comparison in "AB":
            for metric in ("ll","rps"):
                col=f"{comparison}_{metric}_gain"; ncol=f"{comparison}_n"; x=g.dropna(subset=[col,ncol])
                pooled.append(dict(gender=gender,comparison=comparison,metric="log_loss" if metric=="ll" else "rps",
                                   n_competitions=x.league.nunique(),paired_matches=int(x[ncol].sum()),
                                   match_weighted_gain=(x[ncol]*x[col]).sum()/x[ncol].sum(),equal_competition_gain=x[col].mean()))
    pooled=pd.DataFrame(pooled); pooled.to_csv(OUT/"pooled_descriptive_summary.csv",index=False)
    figdir=ROOT/"results/figures/mens_womens_comparative_analysis"; figdir.mkdir(parents=True,exist_ok=True)
    try:
        import matplotlib
        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(8,4.6))
        q=pooled[(pooled.metric=="log_loss")]
        labels=[f"{r.gender} {r.comparison}" for r in q.itertuples()]
        ax.bar(labels,q.match_weighted_gain,color=["#276FBF" if x=="Men" else "#C44536" for x in q.gender])
        ax.axhline(0,color="black",linewidth=.7);ax.set_ylabel("Mean baseline loss − candidate loss")
        ax.set_title("Archived paired log-loss gains (descriptive)");fig.tight_layout();fig.savefig(figdir/"pooled_log_loss_gains.png",dpi=160);plt.close(fig)
        fig,ax=plt.subplots(figsize=(8,5))
        for comp,g in diffs[diffs.comparison.eq("B")].groupby("league"):
            ax.ecdf(g.loss_gain,label=comp)
        ax.axvline(0,color="black",linewidth=.7);ax.set_xlabel("Fixture log-loss gain, DC − weighted DC");ax.set_ylabel("Empirical cumulative share")
        ax.set_title("Women's B fixture loss differences");ax.legend(fontsize=7,loc="best");fig.tight_layout();fig.savefig(figdir/"women_B_fixture_gain_ecdf.png",dpi=160);plt.close(fig)
        fig,axes=plt.subplots(1,2,figsize=(10,4.5),sharey=True)
        for ax,league in zip(axes,["Norway — Toppserien","Sweden — Damallsvenskan"]):
            g=decay[(decay.league==league)&(decay.model.eq("dixon_coles_weighted"))].sort_values("decay_xi")
            ax.plot(g.decay_xi,g.log_loss,marker="o",label="Log loss");ax.set_title(league);ax.set_xlabel("Validation decay ξ");ax.grid(alpha=.25)
        axes[0].set_ylabel("Validation log loss");fig.suptitle("Frozen validation decay grid");fig.tight_layout();fig.savefig(figdir/"norway_sweden_validation_decay.png",dpi=160);plt.close(fig)
    except ImportError:
        pass
    return {"profiles":profiles,"models":models,"contributions":contributions,"loo":pd.DataFrame(loo),"dist":dist,"coverage":cov,"decay":decay,"matched":matched,"pooled":pooled,"common":common}


if __name__ == "__main__":
    res=build()
    print(json.dumps({k:len(v) for k,v in res.items()},indent=2))
