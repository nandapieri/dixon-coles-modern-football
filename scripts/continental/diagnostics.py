"""Availability and retrospective diagnostic contrasts on archived common IDs."""
import numpy as np
import pandas as pd
from .inputs import read, destination, require, T, V, SIGNED, ABS, CONTRAST, LOW, GOALS, MODELS
from .describe import relation, OUTCOMES, SDG, SDL


def composition(g):
    h,a = g.full_time_home_goals,g.full_time_away_goals
    cells = {f"pct_{i}{j}":100*((h==i)&(a==j)).mean() for i,j in [(0,0),(1,0),(0,1),(1,1)]}
    return dict(n=len(g),first=g.date.min(),last=g.date.max(),dates=g.date.nunique(),
                stages=g.competition_stage.nunique(),teams=len(set(g.home_team)|set(g.away_team)),
                prior_home=g.home_prior.mean(),prior_away=g.away_prior.mean(),
                prior_min=g[["home_prior","away_prior"]].min(axis=1).mean(),
                goals=(h+a).mean(),home_goals=h.mean(),away_goals=a.mean(),**cells,
                **{k+"_pct":100*g.observed_outcome.eq(k).mean() for k in "HDA"},low_pct=sum(cells.values()))


def availability(val,test):
    fixtures = val[val.model.eq("poisson")].copy()
    require(fixtures.match_id.is_unique,"Multiple validation observations")
    comparison,detail = [],[]
    for label,frame,field in [("validation",fixtures,"common_eight"),("test_A",test,"pair_A"),("test_B",test,"pair_B")]:
        for (c,included),g in frame.groupby(["league",field]):
            comparison.append(dict(league=c,scope=label,included=included,**composition(g)))
        frame = frame.rename(columns={field:"included"})
        teams = pd.concat([frame[["league","included",side]].rename(columns={side:"value"})
                           for side in ["home_team","away_team"]])
        for kind,b in [("team",teams),("date",frame.rename(columns={"date":"value"})),
                       ("stage",frame.rename(columns={"competition_stage":"value"}))]:
            counts = b.groupby(["league","value"]).included.agg(["size","sum"]).reset_index()
            counts.columns = ["league","unit","eligible","included"]
            counts["excluded"] = counts.eligible-counts.included
            counts["excluded_pct"] = 100*counts.excluded/counts.eligible
            detail.append(counts.assign(scope=label,dimension=kind))
    bad = val[~val.status.eq("ok")]
    reasons = bad.groupby(["league","configuration","status","error"],dropna=False).agg(
        n=("match_id","size"),dates=("date","nunique"),first=("date","min"),last=("date","max")).reset_index()
    return pd.DataFrame(comparison),pd.concat(detail),reasons


def redistribution(x,test):
    low = read(destination(False),"low_score_diagnostics",dtype={"cell":str})
    require(low.max_raw_mass_error.max()<=1e-12 and
            low.loc[low.cell.eq("combined"),"direct_change"].abs().max()<=1e-12,"Mass conservation")
    size = test[test.common_three].groupby("league").size()
    rows = []
    for (league,cell),g in low.groupby(["league","cell"]):
        g = g.set_index("configuration").loc[list(MODELS)]
        require(len(g)==3 and g.n.eq(size[league]).all() and g.observed.nunique()==1,"Unmatched diagnostics")
        p,d,w = [g.loc[m] for m in MODELS]
        row = dict(league=league,cell=cell,n=p.n,observed=p.observed,max_raw_mass_error=g.max_raw_mass_error.max())
        for label,r in zip(("P","DC","W"),(p,d,w)):
            for col in ("predicted","residual","fixed_rate_rho_off","direct_change"):
                row[label+"_"+col] = r[col]
        for k,r,s in [("A",p,d),("B",d,w)]:
            row[k+"_narrowing"] = abs(r.residual)-abs(s.residual)
            row[k+"_direct"] = s.direct_change-r.direct_change
            row[k+"_rates"] = s.fixed_rate_rho_off-r.fixed_rate_rho_off
            require(abs(row[k+"_rates"]+row[k+"_direct"]-(s.predicted-r.predicted))<1e-12,"Decomposition")
        rows.append(row)
    result = pd.DataFrame(rows)
    retrospective = read(destination(False),"rho_summary")
    retrospective = retrospective[retrospective.period.eq("test")].pivot(index="league",columns="configuration",values="rho_median")
    retrospective = retrospective.add_prefix("test_rho_")
    for model in ["P","DC","W"]:
        wide = result.pivot(index="league",columns="cell",values=model+"_residual")
        retrospective[model+"_mae"] = wide[["00","10","01","11"]].abs().mean(axis=1)
        retrospective[model+"_abs_contrast"] = ((wide["00"]+wide["11"]-wide["10"]-wide["01"])/4).abs()
    retrospective["A_mae_gain"] = retrospective.P_mae-retrospective.DC_mae
    joined = x.merge(retrospective,on="league",validate="one_to_one")
    relations = [relation(joined,a,b) for a in [CONTRAST,"validation_poisson_mae"]
                 for b in ["P_mae","P_abs_contrast","DC_mae","A_mae_gain"]]
    return result,retrospective.reset_index(),pd.DataFrame(relations).assign(scope="exploratory retrospective")


def cases(combined,arg):
    cols = ["sample","league","country","competition",GOALS,LOW,"draw_pct",SIGNED,ABS,
            "validation_poisson_contrast",CONTRAST,"selected_decay_xi","half_life_days","validation_n",
            "validation_common_n",V,"test_n","A_paired_matches","B_paired_matches",
            "A_pair_coverage_pct","B_pair_coverage_pct",*OUTCOMES,SDG,SDL]
    cases = combined[combined.league.isin("BRB MAR THA QAT BRA JPN J2 K1 K2 SP2 I2 D1".split())][cols]
    prior = read(T/"cross_league_analysis","argentina_case_study")
    prior = prior[prior.league.eq("ARG")].copy()
    prior["sample"] = "Argentina earlier"
    prior["validation_n"] = 564
    prior[V] = 100*prior.validation_common_n/564
    for k in "AB":
        prior[k+"_pair_coverage_pct"] = 100*prior[k+"_paired_matches"]/prior.test_n
    comparison = pd.concat([arg[cols],prior.reindex(columns=cols)],ignore_index=True)
    comparison["research_status"] = "previously_examined"
    comparison["test_scope"] = ["2026 two regular halves","2025 Clausura and 2026 Apertura"]
    return cases.assign(scope="exploratory post-result"),comparison
