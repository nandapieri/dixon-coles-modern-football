"""Frozen Study 4 inference and sensitivity analysis; consumes predictions only."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
import platform
from pathlib import Path
import sys
import warnings

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.validate_study4_protocol import validate as validate_study4  # noqa: E402
from scripts.global_inference.stats import Store  # noqa: E402
from dixon_coles_modern.european_resampling import (  # noqa: E402
    association_bootstrap, association_statistics, interval, permutation_test,
    pooled_draws, temporal_draws,
)
from dixon_coles_modern.inference import centered_p_value, holm_adjust  # noqa: E402

TABLES = ROOT / "results/tables/womens_football_statistical_inference"
FIGURES = ROOT / "results/figures/womens_football_statistical_inference"
CACHE = ROOT / "data/processed/study4_inference_v1.0.0_20261223f"
WOMEN = ROOT / "results/tables/womens_football_model_evaluation"
TASK25 = ROOT / "results/tables/mens_womens_comparative_analysis"
FROZEN_MANIFEST = ROOT / "results/tables/study4_protocol/frozen_data_manifest.csv"
CONFIG = ROOT / "config/study4_protocol.json"
SEED_FILE = TABLES / "seed_registry.csv"
METRICS = ("log_loss", "rps")
ANCHOR = pd.Timestamp("2024-08-26")
BOOTSTRAPS = 10_000
COMPETITIONS = [
    "Australia — A-League Women", "Brazil — Brasileirão Feminino A1",
    "England — WSL", "Germany — Frauen-Bundesliga", "Norway — Toppserien",
    "Spain — Liga F", "Sweden — Damallsvenskan", "USA — NWSL",
]
FOUR_CYCLE = ["USA — NWSL", "Brazil — Brasileirão Feminino A1", "Australia — A-League Women"]
POSTHOC_TRIPLE = ["Sweden — Damallsvenskan", "Norway — Toppserien", "Spain — Liga F"]
FEATURE_HYPOTHESES = {
    "H1": ("dc_low_score_pct", "A"), "H2": ("validation_dc_rho_median", "A"),
    "H3": ("validation_dc_rho_median_abs", "A"), "H4": ("validation_poisson_abs_contrast", "A"),
    "H5": ("avg_total_goals", "B"), "H6": ("dc_low_score_pct", "B"),
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path) -> pd.DataFrame:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="The 'float_precision' argument is deprecated.*")
        return pd.read_csv(path, float_precision="round_trip", low_memory=False)


def seed_registry() -> dict[str, int]:
    reg = read(SEED_FILE)
    assert reg.protocol_version.eq("1.0.0").all()
    assert reg.generator.eq("NumPy default_rng PCG64").all()
    assert set(reg.procedure) == {"weekly_block_bootstrap", "alternative_block_bootstrap", "competition_pair_bootstrap", "permutation"}
    seeds = dict(zip(reg.procedure, reg.seed.astype(int)))
    assert seeds["weekly_block_bootstrap"] == seeds["alternative_block_bootstrap"] == seeds["competition_pair_bootstrap"] == 20261222
    assert seeds["permutation"] == 20261223
    return seeds


def validate_inputs() -> dict:
    validation = validate_study4()
    assert validation["fixtures"] == 5893 and validation["test"] == 1148
    assert sha(CONFIG) == "3988fd8a802b2abdc4fc9e9656cdeb59c191a1111d7d472b43839142d1a49fce"
    em = read(WOMEN / "execution_manifest.csv")
    verified = []
    for row in em.itertuples(index=False):
        path = ROOT / row.file if str(row.file).startswith("results/") else WOMEN / row.file
        assert path.is_file() and path.stat().st_size == int(row.bytes) and sha(path) == row.sha256, f"Task24 manifest mismatch: {path}"
        verified.append(path)
    meta = json.loads((WOMEN / "execution_metadata.json").read_text())
    assert meta["protocol"] == "Study 4 v1.0.0" and meta["test_fixtures"] == 1148
    assert meta["candidate_sha256"] == validation["candidate_sha256"]
    assert meta["config_sha256"] == sha(CONFIG)
    assert len(verified) == 25
    return {"study4_validation": validation, "task24_verified_files": len(verified),
            "candidate_sha256": validation["candidate_sha256"], "config_sha256": sha(CONFIG),
            "seed_registry_sha256": sha(SEED_FILE)}


def make_panel() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    candidate = read(ROOT / "data/processed/womens_matches_candidates.csv")
    candidate = candidate[candidate.candidate_period.eq("test")].copy()
    assert len(candidate) == 1148 and candidate.match_key.is_unique
    pred = read(WOMEN / "test_predictions.csv")
    pred = pred[pred.period.eq("test")].copy()
    selections = read(WOMEN / "validation_selections.csv").set_index("league").selected_xi.to_dict()
    models = pred[(pred.model.eq("poisson") & pred.configuration.eq("poisson")) |
                  (pred.model.eq("dixon_coles") & pred.configuration.eq("dixon_coles")) |
                  (pred.model.eq("dixon_coles_weighted") & pred.apply(
                      lambda r: abs(float(r.decay_xi) - selections[r.league]) < 1e-12, axis=1))].copy()
    assert not models.duplicated(["league", "match_id", "model"]).any()
    assert set(models.league) == set(COMPETITIONS)
    assert models.training_last_date.lt(models.date).all()
    # Check every retained loss directly against the stored H/D/A forecast.
    ok = models.status.eq("ok")
    observed = np.where(models.home_goals > models.away_goals, "home",
                        np.where(models.home_goals == models.away_goals, "draw", "away"))
    p_obs = np.select([observed == "home", observed == "draw", observed == "away"],
                      [models.p_home, models.p_draw, models.p_away], default=np.nan)
    ll = -np.log(p_obs)
    home_y = (observed == "home").astype(float)
    home_draw_y = np.isin(observed, ["home", "draw"]).astype(float)
    rps = ((models.p_home - home_y) ** 2 + (models.p_home + models.p_draw - home_draw_y) ** 2) / 2
    assert np.allclose(ll[ok], models.loc[ok, "log_loss"], atol=1e-12, rtol=0)
    assert np.allclose(rps[ok], models.loc[ok, "rps"], atol=1e-12, rtol=0)
    idx = ["league", "match_id", "date", "home_team", "away_team", "home_goals", "away_goals",
           "home_source_name", "away_source_name", "home_team_canonical_id", "away_team_canonical_id"]
    wide = models.pivot(index=idx, columns="model", values=["log_loss", "rps", "status"]).reset_index()
    wide.columns = ["_".join(str(z) for z in col if str(z)) if isinstance(col, tuple) else col for col in wide.columns]
    for key, base, candidate_model in [("A", "poisson", "dixon_coles"), ("B", "dixon_coles", "dixon_coles_weighted")]:
        wide[f"pair_{key}"] = wide[f"status_{base}"].eq("ok") & wide[f"status_{candidate_model}"].eq("ok")
        for metric in METRICS:
            wide[f"{key}_{metric}_baseline"] = wide[f"{metric}_{base}"]
            wide[f"{key}_{metric}_candidate"] = wide[f"{metric}_{candidate_model}"]
            wide[f"{key}_{metric}_gain"] = wide[f"{metric}_{base}"] - wide[f"{metric}_{candidate_model}"]
    wide["common_three"] = wide.pair_A & wide.pair_B
    wide["date"] = pd.to_datetime(wide.date)
    # All pair counts, means, and losses must reproduce Task 24's archived table.
    archived = read(WOMEN / "paired_comparisons.csv").query("scope == 'pairwise'")
    for row in archived.itertuples(index=False):
        g = wide[(wide.league == row.league) & wide[f"pair_{row.comparison}"]]
        colbase = f"{row.comparison}_{row.metric}_baseline"
        colcand = f"{row.comparison}_{row.metric}_candidate"
        assert len(g) == int(row.n)
        assert abs(g[colbase].mean() - row.baseline) < 1e-12
        assert abs(g[colcand].mean() - row.candidate) < 1e-12
        assert abs(g[f"{row.comparison}_{row.metric}_gain"].mean() - row.gain) < 1e-12
    assert wide.pair_A.sum() == 988 and wide.pair_B.sum() == 974 and wide.common_three.sum() == 974
    return candidate, models, wide


def frame_for(wide: pd.DataFrame, comparison: str, sample: str = "pairwise", omitted=(), rosengard=False) -> pd.DataFrame:
    d = wide.copy()
    d = d[~d.league.isin(omitted)]
    d = d[d.common_three] if sample == "common_three" else d[d[f"pair_{comparison}"]]
    if rosengard:
        d = d[~((d.league.eq("Sweden — Damallsvenskan")) &
                (d.home_team_canonical_id.eq("SWE:provider:100011075") | d.away_team_canonical_id.eq("SWE:provider:100011075")))]
    d = d.copy()
    for metric in METRICS:
        d[f"{metric}_difference"] = pd.to_numeric(d[f"{comparison}_{metric}_gain"], errors="raise").astype(float)
        d[f"{metric}_baseline"] = pd.to_numeric(d[f"{comparison}_{metric}_baseline"], errors="raise").astype(float)
        d[f"{metric}_candidate"] = pd.to_numeric(d[f"{comparison}_{metric}_candidate"], errors="raise").astype(float)
    d["week_start"] = ANCHOR + pd.to_timedelta(((d.date - ANCHOR).dt.days // 7) * 7, unit="D")
    return d.sort_values(["league", "week_start", "date", "match_id"]).reset_index(drop=True)


def draw_frame(store: Store, label: str, pairs: pd.DataFrame, weeks: int, seeds: dict) -> dict:
    assert not pairs.empty and pairs[["log_loss_difference", "rps_difference"]].notna().all().all()
    key = f"{label}/blocks_{weeks}"
    def build():
        return temporal_draws(pairs, weeks=weeks, synchronized=False, replications=BOOTSTRAPS,
                              seed=seeds["alternative_block_bootstrap"] if weeks != 1 else seeds["weekly_block_bootstrap"])
    return store.get(key, build)


def summarize_draws(draws: dict, pairs: pd.DataFrame, metric: str, weighting: str, with_test=False) -> dict:
    mi = METRICS.index(metric)
    all_draws = pooled_draws(draws, weighting)[:, mi]
    point_by_comp = pairs.groupby("league", sort=True)[f"{metric}_difference"].mean()
    occupied = dict(zip(draws["leagues"], draws["occupied"]))
    if weighting == "match_weighted":
        point = float(pairs[f"{metric}_difference"].mean())
        baseline = float(pairs[f"{metric}_baseline"].mean())
        candidate = float(pairs[f"{metric}_candidate"].mean())
        n = len(pairs)
    else:
        comp_rows = pairs.groupby("league", sort=True)
        point = float(point_by_comp.mean())
        baseline = float(comp_rows[f"{metric}_baseline"].mean().mean())
        candidate = float(comp_rows[f"{metric}_candidate"].mean().mean())
        n = len(pairs)
    ci = interval(all_draws)
    p_value = centered_p_value(point, all_draws) if with_test else np.nan
    return dict(competitions=pairs.league.nunique(), paired_matches=n, baseline=baseline,
                candidate=candidate, gain=point, relative_pct=100 * point / baseline if baseline else np.nan,
                ci_lower=ci["ci_lower"], ci_upper=ci["ci_upper"], bootstrap_se=float(np.std(all_draws, ddof=1)),
                valid_replications=ci["valid_replications"], invalid_replications=ci["invalid_replications"],
                p_value=p_value, minimum_occupied_week_blocks=min(occupied.values()),
                sparse_competitions="; ".join(c for c, v in occupied.items() if v < 10))


def primary_inference(wide: pd.DataFrame, store: Store, seeds: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    pooled_rows, comp_rows, draws_by = [], [], {}
    for comparison in "AB":
        pairwise = frame_for(wide, comparison, sample="pairwise")
        common = frame_for(wide, comparison, sample="common_three")
        pair_draws = draw_frame(store, f"primary/{comparison}/pairwise", pairwise, 1, seeds)
        common_draws = draw_frame(store, f"primary/{comparison}/common_three", common, 1, seeds)
        draws_by[comparison] = {"pairwise": pair_draws, "common_three": common_draws}
        for metric in METRICS:
            pairs = pairwise if metric == "log_loss" else common
            draws = pair_draws if metric == "log_loss" else common_draws
            for weighting in ("match_weighted", "equal_competition"):
                result = summarize_draws(draws, pairs, metric, weighting, with_test=True)
                pooled_rows.append(dict(comparison=comparison, metric=metric, weighting=weighting,
                                        sample="pairwise" if metric=="log_loss" else "common_three", **result))
            for league, g in pairs.groupby("league", sort=True):
                single = g.copy()
                one_draw = temporal_draws(single, weeks=1, replications=BOOTSTRAPS,
                                          seed=seeds["weekly_block_bootstrap"])
                x = one_draw["sums"][:, 0, METRICS.index(metric)] / one_draw["counts"][:, 0]
                lower, upper = interval(x)["ci_lower"], interval(x)["ci_upper"]
                baseline = single[f"{metric}_baseline"].mean()
                candidate = single[f"{metric}_candidate"].mean()
                comp_rows.append(dict(league=league, comparison=comparison, metric=metric,
                    sample="pairwise" if metric=="log_loss" else "common_three",
                    eligible=int((wide.league == league).sum()), paired=len(single),
                    coverage_pct=100 * len(single) / int((wide.league == league).sum()),
                    baseline=baseline, candidate=candidate, gain=baseline-candidate,
                    relative_pct=100*(baseline-candidate)/baseline if baseline else np.nan,
                    improved=int((single[f"{metric}_difference"] > 0).sum()),
                    worsened=int((single[f"{metric}_difference"] < 0).sum()),
                    tied=int((single[f"{metric}_difference"] == 0).sum()),
                    occupied_week_blocks=int(one_draw["occupied"][0]), sparse=bool(one_draw["occupied"][0] < 10),
                    ci_lower=lower, ci_upper=upper, bootstrap_replications=BOOTSTRAPS))
    pooled = pd.DataFrame(pooled_rows)
    pooled["family"] = pooled.metric + "_" + pooled.weighting
    pooled["adjusted_p"] = np.nan
    pooled["family_size"] = 2
    pooled["multiplicity"] = "Holm within metric × weighting; A and B"
    for _, idx in pooled.groupby("family").groups.items():
        pooled.loc[idx, "adjusted_p"] = holm_adjust(pooled.loc[idx].p_value.to_numpy())
    return pooled, pd.DataFrame(comp_rows), draws_by


def sensitivities(wide: pd.DataFrame, candidate: pd.DataFrame, store: Store, seeds: dict, primary_draws: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows=[]
    specs=[("four_cycle_joint", FOUR_CYCLE, "A and B; omit NWSL, Brazil A1, A-League Women"),
           ("four_cycle_omit_NWSL", ["USA — NWSL"], "Omit NWSL"),
           ("four_cycle_omit_Brazil", ["Brazil — Brasileirão Feminino A1"], "Omit Brazil A1"),
           ("four_cycle_omit_Australia", ["Australia — A-League Women"], "Omit A-League Women"),
           ("A_League_excluded", ["Australia — A-League Women"], "Explicit small-sample exclusion"),
           ("posthoc_omit_Damallsvenskan_Toppserien_LigaF", POSTHOC_TRIPLE, "Post-hoc B cohort exclusion")]
    specs += [("leave_one_out", [c], f"Omit {c}") for c in COMPETITIONS]
    rosengard_all = candidate[candidate.candidate_period.eq("test") & candidate.competition_code.eq("SWE")]
    rosengard_all = rosengard_all[rosengard_all.home_team_canonical_id.eq("SWE:provider:100011075") |
                                  rosengard_all.away_team_canonical_id.eq("SWE:provider:100011075")]
    assert len(rosengard_all) == 26
    for variant, omitted, rationale in specs:
        comps=set(COMPETITIONS)-set(omitted)
        for comparison in ("B",) if variant=="posthoc_omit_Damallsvenskan_Toppserien_LigaF" else "AB":
            omit_key="_".join(c.split(" — ")[-1].replace(" ","_") for c in omitted) or "none"
            for metric in METRICS:
                sample="pairwise" if metric=="log_loss" else "common_three"
                pairs=frame_for(wide,comparison,sample=sample,omitted=omitted)
                draws=draw_frame(store,f"sensitivity/{variant}/{omit_key}/{comparison}/{sample}",pairs,1,seeds)
                for weighting in ("match_weighted","equal_competition"):
                    rows.append(dict(variant=variant,comparison=comparison,metric=metric,weighting=weighting,
                                     sample=sample,
                                     excluded_competitions="; ".join(omitted),rationale=rationale,
                                     confirmatory=False,post_hoc=variant.startswith("posthoc"),
                                     eligible_fixture_denominator=int(wide[wide.league.isin(comps)].shape[0]),
                                     coverage_pct=100*len(pairs)/int(wide[wide.league.isin(comps)].shape[0]),
                                     **summarize_draws(draws,pairs,metric,weighting,False)))
    # Pair-specific versus the all-three common sample, and alternative temporal block lengths.
    for comparison in "AB":
        for sample in ("pairwise","common_three"):
            pairs=frame_for(wide,comparison,sample=sample)
            draws=primary_draws[comparison][sample]
            for metric in METRICS:
                for weighting in ("match_weighted","equal_competition"):
                    rows.append(dict(variant="common_sample",comparison=comparison,metric=metric,weighting=weighting,
                                     sample=sample,
                                     excluded_competitions="",rationale="Frozen pairwise versus three-model intersection",
                                     confirmatory=False,post_hoc=False,eligible_fixture_denominator=len(wide),
                                     coverage_pct=100*len(pairs)/len(wide),
                                     **summarize_draws(draws,pairs,metric,weighting,False)))
        for weeks in (2,4):
            for metric in METRICS:
                sample="pairwise" if metric=="log_loss" else "common_three"
                pairs=frame_for(wide,comparison,sample=sample)
                draws=draw_frame(store,f"sensitivity/temporal_blocks/{comparison}/{sample}",pairs,weeks,seeds)
                for weighting in ("match_weighted","equal_competition"):
                    rows.append(dict(variant=f"{weeks}_week_blocks",comparison=comparison,metric=metric,weighting=weighting,
                                     sample=sample,weeks=weeks,excluded_competitions="",rationale="Frozen temporal-block sensitivity",
                                     confirmatory=False,post_hoc=False,eligible_fixture_denominator=len(wide),
                                     coverage_pct=100*len(pairs)/len(wide),
                                     **summarize_draws(draws,pairs,metric,weighting,False)))
    # Explicit post-hoc removal of Rosengård fixtures only from Swedish rows.
    for comparison in "AB":
        eligible_remaining=int(len(wide)-len(rosengard_all))
        for metric in METRICS:
            sample="pairwise" if metric=="log_loss" else "common_three"
            full_pairs=frame_for(wide,comparison,sample=sample)
            pairs=frame_for(wide,comparison,sample=sample,rosengard=True)
            paired_removed=int(len(full_pairs)-len(pairs))
            assert paired_removed == 22
            draws=draw_frame(store,f"posthoc/rosengard_removed/{comparison}/{sample}",pairs,1,seeds)
            for weighting in ("match_weighted","equal_competition"):
                rows.append(dict(variant="posthoc_rosengard_fixtures_removed",comparison=comparison,metric=metric,
                                 weighting=weighting,sample=sample,excluded_competitions="",
                                 rationale="Remove test fixtures involving canonical SWE:provider:100011075 from Sweden only",
                                 confirmatory=False,post_hoc=True,rosengard_eligible_fixtures_excluded=int(len(rosengard_all)),
                                 rosengard_paired_fixtures_excluded=paired_removed,
                                 eligible_fixture_denominator=eligible_remaining,
                                 coverage_pct=100*len(pairs)/eligible_remaining,
                                 **summarize_draws(draws,pairs,metric,weighting,False)))
    return pd.DataFrame(rows), pd.DataFrame()


def coverage_diagnostics(candidate: pd.DataFrame, models: pd.DataFrame, wide: pd.DataFrame) -> tuple[pd.DataFrame,pd.DataFrame,pd.DataFrame]:
    coverage=read(WOMEN/"prediction_coverage.csv").query("period == 'test'").copy()
    failures=read(WOMEN/"prediction_failures.csv").query("period == 'test'")
    fail_summary=failures.groupby(["league","status"]).match_id.nunique().unstack(fill_value=0).reset_index()
    selected=candidate[["candidate_competition","match_key","date","source","competition_stage","candidate_cycle","home_team_canonical_id","away_team_canonical_id","home_goals","away_goals","reported_status"]].copy()
    selected=selected.rename(columns={"candidate_competition":"league","match_key":"match_id","candidate_cycle":"cycle"})
    selected["goals_total"]=selected.home_goals+selected.away_goals
    selected["is_draw"]=(selected.home_goals==selected.away_goals).astype(int)
    observed=wide[["league","match_id","pair_A","pair_B","common_three"]]
    selected=selected.merge(observed,on=["league","match_id"],how="left",validate="one_to_one")
    selected[["pair_A","pair_B","common_three"]]=selected[["pair_A","pair_B","common_three"]].fillna(False)
    miss=[]
    for comp,g in selected.groupby("league",sort=True):
        for pair in ("A","B"):
            for avail,part in (("paired_available",g[g[f"pair_{pair}"]]),("pair_missing",g[~g[f"pair_{pair}"]])):
                miss.append(dict(league=comp,comparison=pair,availability=avail,n=len(part),
                    mean_total_goals=part.goals_total.mean(),draw_pct=100*part.is_draw.mean() if len(part) else np.nan,
                    source_counts="; ".join(f"{k}:{v}" for k,v in part.source.value_counts().sort_index().items()),
                    cycle_counts="; ".join(f"{k}:{v}" for k,v in part.cycle.value_counts().sort_index().items()),
                    stage_counts="; ".join(f"{k}:{v}" for k,v in part.competition_stage.value_counts().sort_index().items()),
                    status_unreported_n=int(part.reported_status.fillna("").eq("").sum())))
    # failure reasons remain rows at configuration level; this is only an aggregate of unique fixture IDs.
    return coverage, pd.DataFrame(miss), fail_summary


def exploratory_associations(wide: pd.DataFrame, features: pd.DataFrame, store: Store, seeds: dict,
                             primary_draws: dict) -> tuple[pd.DataFrame,pd.DataFrame]:
    feats=features.set_index("league").loc[COMPETITIONS].copy()
    # Competition-level pairwise estimates and conditional weekly bootstrap distributions.
    out=[]
    for metric in METRICS:
        for comparison in "AB":
            sample="pairwise" if metric=="log_loss" else "common_three"
            pairs=frame_for(wide,comparison,sample=sample)
            block=primary_draws[comparison][sample]
            cond=(block["sums"][:,:,METRICS.index(metric)]/block["counts"])
            y=pairs.groupby("league",sort=True)[f"{metric}_difference"].mean().reindex(COMPETITIONS).to_numpy()
            for hyp,(feature,comp) in FEATURE_HYPOTHESES.items():
                if comp!=comparison: continue
                x=feats[feature].to_numpy(dtype=float)
                point=association_statistics(x,y)
                pair_draws=association_bootstrap(x,y,replications=BOOTSTRAPS,seed=seeds["competition_pair_bootstrap"])
                conditional=association_statistics(np.broadcast_to(x,cond.shape),cond)
                permutation=permutation_test(x,y,draws=100_000,seed=seeds["permutation"])
                for statistic in ("pearson","spearman"):
                    pair_ci=interval(pair_draws[statistic]); cond_ci=interval(conditional[statistic])
                    slope_ci=interval(pair_draws["slope"]); cond_slope=interval(conditional["slope"])
                    out.append(dict(hypothesis=hyp,comparison=comparison,metric=metric,feature=feature,
                        statistic=statistic,n_competitions=len(x),estimate=float(point[statistic]),
                        descriptive_slope=float(point["slope"]),intercept=float(np.mean(y)-np.mean(x)*point["slope"]),
                        r_squared=float(point["pearson"]**2) if np.isfinite(point["pearson"]) else np.nan,
                        pairs_ci_lower=pair_ci["ci_lower"],pairs_ci_upper=pair_ci["ci_upper"],
                        pairs_valid=pair_ci["valid_replications"],pairs_invalid=pair_ci["invalid_replications"],
                        conditional_ci_lower=cond_ci["ci_lower"],conditional_ci_upper=cond_ci["ci_upper"],
                        conditional_valid=cond_ci["valid_replications"],conditional_invalid=cond_ci["invalid_replications"],
                        slope_pairs_ci_lower=slope_ci["ci_lower"],slope_pairs_ci_upper=slope_ci["ci_upper"],
                        slope_conditional_ci_lower=cond_slope["ci_lower"],slope_conditional_ci_upper=cond_slope["ci_upper"],
                        permutation_p=permutation[statistic],permutation_method=permutation["permutation_method"],
                        permutation_n=permutation["permutation_replications"],
                        p_adjusted=np.nan, multiplicity_family=""))
    table=pd.DataFrame(out)
    table["p_adjusted"]=np.nan
    table["multiplicity_family"]=""
    fam_specs=[("log_loss","pearson",["H1"]),("log_loss","pearson",["H2","H3","H4","H5","H6"]),
               ("log_loss","spearman",list(FEATURE_HYPOTHESES)),("rps","pearson",list(FEATURE_HYPOTHESES)),
               ("rps","spearman",list(FEATURE_HYPOTHESES))]
    for metric,stat,hypotheses in fam_specs:
        fam=f"{metric}_{stat}_"+"_".join(hypotheses)
        m=table.metric.eq(metric)&table.statistic.eq(stat)&table.hypothesis.isin(hypotheses)
        # Preserve a missing member as p=1 for its registered Holm slot.
        idx=table.index[m]
        if len(idx):
            table.loc[idx,"p_adjusted"]=holm_adjust(table.loc[idx,"permutation_p"].to_numpy())
            table.loc[idx,"multiplicity_family"]=fam
    return table, feats.reset_index()


def context_registry(candidate: pd.DataFrame) -> pd.DataFrame:
    specs=[
        ("team_count/format transitions","Spain, Sweden, NWSL; historical training schedule changes",False,"Would alter training sample or require a predeclared test exposure marker and possibly refit; frozen predictions only."),
        ("Brazil COVID interruption","2020 development cycle",False,"Excluding or reshaping this training cycle requires refitting and validation reselection; no such variant was predeclared before Task 25."),
        ("Norway post-regular split","2022 split phase",False,"The candidate cohort contains only 90 regular-season matches; split-stage fixtures and predictions are absent."),
        ("WSL awarded result","2020/21 administrative slot",False,"No played score is present in the frozen candidates and no forecast was generated for the excluded slot."),
    ]
    rows=[]
    for name,scope,feasible,reason in specs:
        rows.append(dict(context=name,flagged_scope=scope,existing_predictions_support_sensitivity=feasible,
                         status="infeasible without refitting or excluded fixture forecasts",reason=reason,
                         retained_candidate_rows=int(len(candidate))))
    return pd.DataFrame(rows)


def sensitivity_registry(sens: pd.DataFrame, contexts: pd.DataFrame) -> pd.DataFrame:
    rows=[dict(variant="primary",scope="Frozen primary eight-competition pairwise inference",status="completed",
               confirmatory=True,post_hoc=False,reason="Prespecified Study 4 v1.0.0 analysis.")]
    descriptions={
        "four_cycle_joint":"Jointly exclude NWSL, Brazil A1 and A-League Women.",
        "four_cycle_omit_NWSL":"Exclude NWSL.", "four_cycle_omit_Brazil":"Exclude Brazil A1.",
        "four_cycle_omit_Australia":"Exclude A-League Women.", "A_League_excluded":"Explicit A-League Women small-sample check.",
        "leave_one_out":"Omit each of eight competitions in turn.", "common_sample":"Pairwise versus three-model common sample.",
        "2_week_blocks":"Two-week independent within-competition blocks.", "4_week_blocks":"Four-week independent within-competition blocks.",
        "posthoc_omit_Damallsvenskan_Toppserien_LigaF":"Joint B exclusion; explicitly post-hoc and descriptive.",
        "posthoc_rosengard_fixtures_removed":"Remove Rosengård fixtures only from Swedish rows; post-hoc descriptive.",
    }
    for variant,desc in descriptions.items():
        present=variant in set(sens.variant)
        rows.append(dict(variant=variant,scope=desc,status="completed" if present else "not run",
                         confirmatory=False,post_hoc=variant.startswith("posthoc"),reason="Frozen predictions only; no refits."))
    for r in contexts.itertuples(index=False):
        rows.append(dict(variant="flagged_context:"+r.context,scope=r.flagged_scope,status="infeasible",
                         confirmatory=False,post_hoc=False,reason=r.reason))
    rows.append(dict(variant="coverage_and_missingness",scope="Model/pair coverage and available versus missing fixture characteristics",
                     status="completed",confirmatory=False,post_hoc=False,reason="Missing forecasts were not recovered."))
    return pd.DataFrame(rows)


def male_descriptive() -> pd.DataFrame:
    d=read(TASK25/"pooled_descriptive_summary.csv")
    return d[d.gender.eq("Men")].copy()


def outputs() -> dict[str,pd.DataFrame]:
    TABLES.mkdir(parents=True,exist_ok=True); FIGURES.mkdir(parents=True,exist_ok=True)
    validation=validate_inputs(); seeds=seed_registry()
    inputs=[CONFIG,FROZEN_MANIFEST,WOMEN/"execution_manifest.csv",WOMEN/"execution_metadata.json",
            WOMEN/"test_predictions.csv",WOMEN/"paired_comparisons.csv",WOMEN/"prediction_coverage.csv",
            WOMEN/"prediction_failures.csv",WOMEN/"validation_selections.csv",WOMEN/"pretest_explanatory_features.csv",
            ROOT/"data/processed/womens_matches_candidates.csv",TASK25/"pooled_descriptive_summary.csv",SEED_FILE,
            Path(__file__),ROOT/"scripts/global_inference/stats.py",
            ROOT/"src/dixon_coles_modern/european_resampling.py",ROOT/"src/dixon_coles_modern/inference.py"]
    fingerprint=hashlib.sha256("".join(sha(p) for p in inputs).encode()).hexdigest()
    store=Store(CACHE,dict(protocol="Study 4 v1.0.0",analysis="Task 26",input_fingerprint=fingerprint,
                           engine_sha256=sha(Path(__file__)),bootstrap_seed=seeds["weekly_block_bootstrap"],
                           permutation_seed=seeds["permutation"]))
    candidate,models,wide=make_panel()
    primary,competition,primary_draws=primary_inference(wide,store,seeds)
    sensitivity,_=sensitivities(wide,candidate,store,seeds,primary_draws)
    features=read(WOMEN/"pretest_explanatory_features.csv")
    associations,feature_table=exploratory_associations(wide,features,store,seeds,primary_draws)
    coverage,missing,failures=coverage_diagnostics(candidate,models,wide)
    context=context_registry(candidate)
    pooled_common=[]
    for comp in "AB":
        pairs=frame_for(wide,comp,sample="common_three")
        d=draw_frame(store,f"common_three/{comp}",pairs,1,seeds)
        for metric in METRICS:
            for weighting in ("match_weighted","equal_competition"):
                pooled_common.append(dict(comparison=comp,metric=metric,weighting=weighting,
                    sample="common_three",**summarize_draws(d,pairs,metric,weighting,False)))
    meta={"protocol_version":"1.0.0","input_fingerprint":fingerprint,"verified_frozen_files":validation["study4_validation"]["manifest_files_verified"],
          "verified_task24_manifest_files":validation["task24_verified_files"],"bootstrap_replications":BOOTSTRAPS,
          "bootstrap_seed":seeds["weekly_block_bootstrap"],"permutation_seed":seeds["permutation"],
          "generator":"NumPy default_rng PCG64","candidate_sha256":validation["candidate_sha256"],
          "primary_test_fixtures":1148,"paired_A":int(wide.pair_A.sum()),"paired_B":int(wide.pair_B.sum()),
          "common_three":int(wide.common_three.sum()),"checkpoint_hits":store.hits,"checkpoint_new":store.new,
          "python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,
          "run_completed_local":datetime.now().astimezone().isoformat()}
    registry=sensitivity_registry(sensitivity,context)
    return {"pooled_primary_inference":primary,"competition_level_inference":competition,
            "sensitivity_inference":sensitivity,"common_three_inference":pd.DataFrame(pooled_common),
            "exploratory_association_inference":associations,"harmonized_pretest_features":feature_table,
            "test_coverage":coverage,"available_missing_fixture_diagnostics":missing,
            "prediction_failure_reason_counts":failures,"flagged_context_feasibility":context,
            "sensitivity_completion_registry":registry,
            "mens_archived_descriptive_comparison":male_descriptive(),
            "execution_metadata":pd.DataFrame([meta])}


def main() -> dict[str,pd.DataFrame]:
    tables=outputs()
    for name,table in tables.items():
        if name!="execution_metadata":
            table.to_csv(TABLES/f"{name}.csv",index=False)
    tables["execution_metadata"].to_json(TABLES/"execution_metadata.json",orient="records",indent=2)
    # Include source and generated artifact checksums, leaving archived inputs untouched.
    files=[]
    for p in sorted(TABLES.iterdir()):
        if p.name!="execution_manifest.csv" and p.is_file():
            files.append(dict(kind="output",path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size))
    for p in [CONFIG,FROZEN_MANIFEST,WOMEN/"execution_manifest.csv",WOMEN/"test_predictions.csv",WOMEN/"paired_comparisons.csv",
              WOMEN/"prediction_coverage.csv",WOMEN/"prediction_failures.csv",WOMEN/"validation_selections.csv",
              WOMEN/"pretest_explanatory_features.csv",ROOT/"data/processed/womens_matches_candidates.csv",
              TASK25/"pooled_descriptive_summary.csv",SEED_FILE]:
        files.append(dict(kind="input",path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size))
    files.append(dict(kind="method",path=str(Path(__file__).relative_to(ROOT)),sha256=sha(Path(__file__)),bytes=Path(__file__).stat().st_size))
    for p in [ROOT/"scripts/global_inference/stats.py",ROOT/"src/dixon_coles_modern/european_resampling.py",
              ROOT/"src/dixon_coles_modern/inference.py"]:
        files.append(dict(kind="method",path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size))
    pd.DataFrame(files).to_csv(TABLES/"execution_manifest.csv",index=False)
    make_figures(tables)
    manifest=read(TABLES/"execution_manifest.csv")
    for p in sorted(FIGURES.glob("*.png")):
        manifest.loc[len(manifest)]=dict(kind="figure",path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size)
    for p in [ROOT/"docs/womens_football_statistical_inference.md",ROOT/"docs/study4_final_scientific_findings.md",
              ROOT/"docs/study4_publication_handover.md",ROOT/"notebooks/21_womens_football_statistical_inference.ipynb"]:
        manifest.loc[len(manifest)]=dict(kind="publication_output",path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size)
    manifest.to_csv(TABLES/"execution_manifest.csv",index=False)
    return tables


def make_figures(tables: dict[str,pd.DataFrame]) -> None:
    import matplotlib
    matplotlib.use("Agg",force=True)
    import matplotlib.pyplot as plt
    p=tables["pooled_primary_inference"]
    fig,ax=plt.subplots(figsize=(8,5))
    for i,comp in enumerate("AB"):
        q=p[(p.comparison==comp)&p.metric.eq("log_loss")&p.weighting.eq("match_weighted")].iloc[0]
        ax.errorbar(q.gain,i,xerr=[[q.gain-q.ci_lower],[q.ci_upper-q.gain]],fmt="o",capsize=4,label=comp)
    ax.axvline(0,color="black",linewidth=.8);ax.set_yticks([0,1],["A: Poisson − DC","B: DC − weighted DC"])
    ax.set_xlabel("Paired log-loss gain (positive favours candidate)");ax.set_title("Study 4 primary pooled gains; 95% weekly block intervals")
    fig.tight_layout();fig.savefig(FIGURES/"pooled_primary_log_loss.png",dpi=300);plt.close(fig)
    c=tables["competition_level_inference"].query("metric == 'log_loss'")
    fig,axes=plt.subplots(1,2,figsize=(11,6),sharey=True)
    for ax,comp in zip(axes,"AB"):
        q=c[c.comparison.eq(comp)].sort_values("gain")
        y=np.arange(len(q));ax.errorbar(q.gain,y,xerr=[q.gain-q.ci_lower,q.ci_upper-q.gain],fmt="o",capsize=3)
        ax.axvline(0,color="black",linewidth=.8);ax.set_title(f"Comparison {comp}");ax.set_xlabel("Log-loss gain")
        ax.set_yticks(y,q.league if comp=="A" else [])
    fig.suptitle("Competition-level gains and weekly block intervals");fig.tight_layout();fig.savefig(FIGURES/"competition_log_loss_forest.png",dpi=300);plt.close(fig)
    s=tables["sensitivity_inference"].query("metric == 'log_loss' and weighting == 'match_weighted'")
    q=s[s.comparison.eq("B") & s.variant.isin(["four_cycle_joint","A_League_excluded","posthoc_omit_Damallsvenskan_Toppserien_LigaF","posthoc_rosengard_fixtures_removed","2_week_blocks","4_week_blocks"])]
    fig,ax=plt.subplots(figsize=(9,5)); y=np.arange(len(q));ax.errorbar(q.gain,y,xerr=[q.gain-q.ci_lower,q.ci_upper-q.gain],fmt="o",capsize=3)
    ax.axvline(0,color="black",linewidth=.8);ax.set_yticks(y,q.variant);ax.set_xlabel("B log-loss gain");ax.set_title("Selected sensitivity estimates; not multiplicity adjusted")
    fig.tight_layout();fig.savefig(FIGURES/"sensitivity_B_log_loss.png",dpi=300);plt.close(fig)


if __name__=="__main__":
    print({k:len(v) for k,v in main().items()})
