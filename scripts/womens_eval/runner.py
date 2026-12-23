"""Resumable, protocol-pinned Study 4 chronological model execution."""
import hashlib
import json
import os
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from penaltyblog.models.football_probability_grid import create_dixon_coles_grid

from dixon_coles_modern.evaluation import PROBABILITY_COLUMNS, evaluation_summary, log_loss, ranked_probability_score, select_decay
from dixon_coles_modern.models import FIT_OPTIONS, MAX_GOALS, ModelSpec, fit_model
from scripts.validate_study4_protocol import ROOT, validate as validate_frozen

OUT = ROOT / "results/tables/womens_football_model_evaluation"
FIG = ROOT / "results/figures/womens_football_model_evaluation"
CACHE = ROOT / "data/processed/womens_model_evaluation_cache"
CONFIG = ROOT / "config/study4_protocol.json"
DATA = ROOT / "data/processed/womens_matches_candidates.csv"
GRID = (0.0, 0.0009, 0.0018, 0.0036, 0.005, 0.007)
MODELS = ("poisson", "dixon_coles", "dixon_coles_weighted")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def atomic(path, content):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(content)
    os.replace(stream.name, path)


def atomic_csv(frame, path):
    atomic(path, frame.to_csv(index=False, lineterminator="\n").encode())


def preflight():
    integrity = validate_frozen()
    lock = ROOT / "requirements.lock.txt"
    pins = dict(line.split("==", 1) for line in lock.read_text().splitlines() if "==" in line)
    versions = {name: version(name) for name in ("penaltyblog", "numpy", "scipy", "pandas")}
    if any(versions[name] != pins[name] for name in versions):
        raise RuntimeError(f"Recovered environment differs from lock: {versions}")
    return {"protocol": "1.0.0", "config_sha256": sha(CONFIG), "candidate_sha256": sha(DATA),
            "python_packages": versions, "integrity": integrity}


def load(allowed_periods):
    raw = pd.read_csv(DATA, keep_default_na=False, low_memory=False)
    raw = raw[raw.candidate_period.isin(allowed_periods)].copy()
    raw["date"] = pd.to_datetime(raw.date, errors="raise")
    raw["league"] = raw.candidate_competition
    raw["match_id"] = raw.match_key
    raw["season"] = raw.candidate_cycle
    raw["period"] = raw.candidate_period
    raw["home_source_name"] = raw.home_team
    raw["away_source_name"] = raw.away_team
    raw["home_team"] = raw.home_team_canonical_id
    raw["away_team"] = raw.away_team_canonical_id
    raw["full_time_home_goals"] = pd.to_numeric(raw.home_goals, errors="raise").astype(int)
    raw["full_time_away_goals"] = pd.to_numeric(raw.away_goals, errors="raise").astype(int)
    raw["observed_outcome"] = np.select(
        [raw.full_time_home_goals.gt(raw.full_time_away_goals), raw.full_time_home_goals.eq(raw.full_time_away_goals)],
        ["H", "D"], default="A")
    return raw.sort_values(["league", "date", "match_id"], kind="stable").reset_index(drop=True)


def model_specs(validation, xi=None):
    if validation:
        return (ModelSpec("poisson"), ModelSpec("dixon_coles"),
                *(ModelSpec("dixon_coles_weighted", x) for x in GRID))
    if xi is None:
        raise ValueError("test fit requires a frozen validation xi")
    return ModelSpec("poisson"), ModelSpec("dixon_coles"), ModelSpec("dixon_coles_weighted", float(xi))


def checkpoint_path(info):
    key = hashlib.sha256(encode(info)).hexdigest()
    return CACHE / info["competition_code"] / info["period"] / info["configuration"] / f"{info['date']}-{key[:16]}.json"


def fit_date(task):
    info, history, today = task
    path = checkpoint_path(info)
    if path.exists():
        saved = json.loads(path.read_text())
        if saved["info"] != info:
            raise RuntimeError(f"Incompatible checkpoint {path}")
        payload = saved["payload"]
        current_hash = hashlib.sha256(encode(payload)).hexdigest()
        if "sha256" in saved and current_hash != saved["sha256"]:
            raise RuntimeError(f"Corrupt checkpoint {path}")
        if "sha256" not in saved:  # Upgrade checkpoints from the first Task 24 runner pass.
            atomic(path, encode({"info":info,"payload":payload,"sha256":current_hash}))
        return payload
    model, fit_error = None, ""
    result = {"fit_status": "ok", "fit_error": "", "rho": None, "iterations": None, "termination": ""}
    try:
        model = fit_model(history, today.date.iloc[0], ModelSpec(info["model"], info["decay_xi"]))
    except Exception as error:
        fit_error = f"{type(error).__name__}: {error}"
        trace = error.__traceback__
        while trace:
            opt = getattr(trace.tb_frame.f_locals.get("self"), "_res", None)
            if opt is not None:
                result["iterations"] = int(opt.nit)
            trace = trace.tb_next
        result.update(fit_status="fit_failed", fit_error=fit_error, termination=fit_error)
    else:
        opt = model._res
        result.update(rho=float(model.get_params().get("rho", np.nan)) if "rho" in model.get_params() else None,
                      iterations=int(opt.nit), termination=str(opt.message))
    previous = Counter(history.home_team); previous.update(history.away_team)
    rows = []
    for match in today.itertuples():
        unknown = [team for team in (match.home_team, match.away_team) if not previous[team]]
        row = {"match_id": match.match_id, "home_prior": previous[match.home_team], "away_prior": previous[match.away_team],
               "status": result["fit_status"], "error": result["fit_error"], "raw_grid_mass": None,
               "p_home": None, "p_draw": None, "p_away": None, "p_0_0": None, "p_1_0": None, "p_0_1": None, "p_1_1": None}
        if unknown:
            row.update(status="unseen_team", error=" | ".join(unknown))
        elif result["fit_status"] == "ok":
            try:
                raw = model.predict(match.home_team, match.away_team, max_goals=MAX_GOALS, normalize=False)
                grid = np.asarray(raw.grid, dtype=float)
                mass = float(grid.sum())
                if not np.isfinite(grid).all() or (grid < 0).any() or mass <= 0 or mass > 1 + 1e-6:
                    raise ValueError("Invalid unnormalized score probability grid")
                normalized = model.predict(match.home_team, match.away_team, max_goals=MAX_GOALS, normalize=True)
                probs = np.asarray(normalized.home_draw_away, dtype=float)
                if probs.shape != (3,) or not np.isfinite(probs).all() or (probs < 0).any() or abs(probs.sum()-1) > 1e-10:
                    raise ValueError("Invalid normalized H/D/A probabilities")
                row.update(raw_grid_mass=mass, p_home=float(probs[0]), p_draw=float(probs[1]), p_away=float(probs[2]),
                           p_0_0=float(normalized.grid[0, 0]), p_1_0=float(normalized.grid[1, 0]),
                           p_0_1=float(normalized.grid[0, 1]), p_1_1=float(normalized.grid[1, 1]))
            except Exception as error:
                reason = "invalid_grid" if "grid" in str(error).lower() else "invalid_probabilities"
                row.update(status=reason, error=f"{type(error).__name__}: {error}")
        rows.append(row)
    payload = {"fit": result, "predictions": rows}
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic(path, encode({"info": info, "payload": payload, "sha256":hashlib.sha256(encode(payload)).hexdigest()}))
    return payload


def make_tasks(frame, period, selections=None):
    tasks = []
    for league, group in frame.groupby("league", sort=True):
        history = group[group.period.isin(["development", "validation"] if period == "test" else ["development"])].copy()
        # During validation, earlier validation results are added date-by-date below.
        all_dates = group[group.period.eq(period)].date.drop_duplicates().sort_values()
        specs = model_specs(period == "validation", None if selections is None else selections[league])
        earlier = history.copy()
        fingerprint_rows = list(zip(history.match_id, history.date.dt.strftime("%Y-%m-%d"), history.home_team, history.away_team,
                                    history.full_time_home_goals, history.full_time_away_goals))
        for day in all_dates:
            today = group[(group.period == period) & group.date.eq(day)]
            fit_history = earlier[earlier.date.lt(day)].copy()
            if fit_history.empty:
                raise RuntimeError(f"Empty history {league} {day}")
            for spec in specs:
                fingerprint = hashlib.sha256(encode(fingerprint_rows)).hexdigest()
                info = {"protocol": "1.0.0", "candidate_sha256": sha(DATA), "config_sha256": sha(CONFIG),
                        "competition": league, "league": league, "competition_code": today.competition_code.iloc[0], "period": period,
                        "date": str(day.date()), "model": spec.model, "configuration": spec.name,
                        "decay_xi": spec.decay_xi, "n_training": len(fit_history),
                        "training_last_date": str(fit_history.date.max().date()), "training_sha256": fingerprint,
                        "penaltyblog": version("penaltyblog")}
                tasks.append((info, fit_history, today))
            if period == "validation":
                earlier = pd.concat([earlier, today], ignore_index=True)
                fingerprint_rows.extend(zip(today.match_id, today.date.dt.strftime("%Y-%m-%d"), today.home_team, today.away_team,
                                             today.full_time_home_goals, today.full_time_away_goals))
            elif period == "test":
                earlier = pd.concat([earlier, today], ignore_index=True)
                fingerprint_rows.extend(zip(today.match_id, today.date.dt.strftime("%Y-%m-%d"), today.home_team, today.away_team,
                                             today.full_time_home_goals, today.full_time_away_goals))
    return tasks


def run_tasks(tasks, workers=4):
    results = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fit_date, task): task[0] for task in tasks}
        for i, future in enumerate(as_completed(futures), 1):
            info = futures[future]
            result = future.result()
            results.append((info, result))
            if i % 100 == 0 or i == len(futures):
                print(f"{info['period']}: {i}/{len(futures)} fit dates complete", flush=True)
    return results


def flatten(results, frame):
    fits, preds = [], []
    key = ["league", "date", "configuration"]
    for info, payload in results:
        fit_id = hashlib.sha256(encode(info)).hexdigest()
        fits.append(info | payload["fit"] | {"fit_id": fit_id})
        for row in payload["predictions"]:
            preds.append(info | row | {"fit_id": fit_id})
    p = pd.DataFrame(preds).merge(frame.drop(columns=[c for c in frame.columns if c in {"period", "league"}]),
                                  on="match_id", validate="many_to_one", suffixes=("", "_source"))
    return p, pd.DataFrame(fits)


def add_scores(p):
    p = p.copy()
    p["log_loss"] = np.nan; p["rps"] = np.nan
    good = p.status.eq("ok")
    p.loc[good, "log_loss"] = [log_loss([o], [[h,d,a]]) for o,h,d,a in zip(p.loc[good,"observed_outcome"],p.loc[good,"p_home"],p.loc[good,"p_draw"],p.loc[good,"p_away"])]
    p.loc[good, "rps"] = [ranked_probability_score([o], [[h,d,a]]) for o,h,d,a in zip(p.loc[good,"observed_outcome"],p.loc[good,"p_home"],p.loc[good,"p_draw"],p.loc[good,"p_away"])]
    return p


def pretest_features(frame, validation_predictions, validation_fits):
    pre = frame[frame.period.isin(["development", "validation"])].copy()
    rows = []
    for league, g in pre.groupby("league", sort=True):
        rho = validation_fits[(validation_fits.league == league) & (validation_fits.model == "dixon_coles") & (validation_fits.fit_status == "ok")].rho.dropna()
        val = validation_predictions[(validation_predictions.league == league) & (validation_predictions.model == "dixon_coles") & (validation_predictions.status == "ok")]
        total = g.full_time_home_goals + g.full_time_away_goals
        low = g.full_time_home_goals.le(1) & g.full_time_away_goals.le(1)
        candidate = validation_predictions[validation_predictions.league.eq(league)]
        common_sets = [set(x.loc[x.status.eq("ok"), "match_id"]) for _,x in candidate.groupby("configuration")]
        common = set.intersection(*common_sets)
        poisson = validation_predictions[(validation_predictions.league == league) & validation_predictions.configuration.eq("poisson") & validation_predictions.match_id.isin(common) & validation_predictions.status.eq("ok")]
        residuals = []
        for h,a,cell in ((0,0,"0_0"),(1,0,"1_0"),(0,1,"0_1"),(1,1,"1_1")):
            observed = float((poisson.full_time_home_goals.eq(h) & poisson.full_time_away_goals.eq(a)).mean())
            residuals.append(observed - float(poisson[f"p_{cell}"].mean()))
        contrast = float(np.asarray(residuals) @ np.asarray([1,-1,-1,1]) / 4)
        rows.append({"league": league, "n_matches": len(g), "development_validation_first_date": str(g.date.min().date()),
                     "development_validation_last_date": str(g.date.max().date()), "avg_total_goals": float(total.mean()),
                     "avg_home_goals": float(g.full_time_home_goals.mean()), "avg_away_goals": float(g.full_time_away_goals.mean()),
                     "draw_pct": float(g.observed_outcome.eq("D").mean()*100), "dc_low_score_pct": float(low.mean()*100),
                     "score_0_0_pct": float((g.full_time_home_goals.eq(0)&g.full_time_away_goals.eq(0)).mean()*100),
                     "score_1_0_pct": float((g.full_time_home_goals.eq(1)&g.full_time_away_goals.eq(0)).mean()*100),
                     "score_0_1_pct": float((g.full_time_home_goals.eq(0)&g.full_time_away_goals.eq(1)).mean()*100),
                     "score_1_1_pct": float((g.full_time_home_goals.eq(1)&g.full_time_away_goals.eq(1)).mean()*100),
                     "validation_common_n": len(poisson), "validation_poisson_r00":residuals[0],
                     "validation_poisson_r10":residuals[1], "validation_poisson_r01":residuals[2],
                     "validation_poisson_r11":residuals[3], "validation_poisson_mae":float(np.abs(residuals).mean()),
                     "validation_poisson_rmse":float(np.sqrt(np.square(residuals).mean())),
                     "validation_poisson_combined":float(np.sum(residuals)),
                     "validation_poisson_contrast":contrast, "validation_poisson_abs_contrast":abs(contrast),
                     "validation_dc_rho_median": float(rho.median()), "validation_dc_rho_median_abs": float(rho.abs().median()),
                     "validation_dc_rho_fit_n": len(rho), "validation_dc_successful_dates": val.date.nunique(),
                     "feature_periods": "development + validation only"})
    return pd.DataFrame(rows)


def validation(workers=4):
    meta = preflight(); frame = load(["development", "validation"])
    tasks = make_tasks(frame, "validation")
    results = run_tasks(tasks, workers)
    p, fits = flatten(results, frame); p = add_scores(p)
    selections, common_ids, validation_baselines = [], [], {}
    for league, g in p.groupby("league", sort=True):
        metrics, ids = evaluation_summary(g)
        base_metric=metrics[metrics.model.eq("dixon_coles")].iloc[0]
        validation_baselines[league]={"log_loss":float(base_metric.log_loss),"rps":float(base_metric.rps)}
        dc = g[g.model.eq("dixon_coles")].set_index("match_id").sort_index()
        zero = g[g.configuration.eq("dixon_coles_weighted_xi_0")].set_index("match_id").sort_index()
        if not dc.index.equals(zero.index) or not dc.status.equals(zero.status):
            raise RuntimeError(f"Zero-decay validation status mismatch: {league}")
        ok = dc.status.eq("ok")
        zero_error = float((dc.loc[ok,list(PROBABILITY_COLUMNS)]-zero.loc[ok,list(PROBABILITY_COLUMNS)]).abs().to_numpy().max())
        if zero_error > 1e-8:
            raise RuntimeError(f"Zero-decay validation probabilities disagree: {league} {zero_error}")
        metrics["zero_decay_max_abs_error"] = zero_error
        xi, candidates = select_decay(metrics)
        candidates["league"] = league; candidates["selected_xi"] = xi
        selections.append(candidates); common_ids.extend({"league":league,"match_id":m} for m in ids)
    selection = pd.concat(selections, ignore_index=True)
    selection["half_life_days"] = np.where(selection.decay_xi.eq(0), np.inf, np.log(2)/selection.decay_xi)
    chosen = selection[selection.selected][["league", "decay_xi", "half_life_days", "log_loss", "rps", "n_scored", "n_expected", "n_predicted"]].rename(columns={"decay_xi":"selected_xi"})
    features = pretest_features(frame, p, fits).merge(chosen[["league","selected_xi","half_life_days"]], on="league", validate="one_to_one")
    feature_rows=[]; low_rows=[]
    for league,g in p.groupby("league"):
        ids=set(pd.DataFrame(common_ids).loc[lambda x:x.league.eq(league),"match_id"])
        common=g[g.match_id.isin(ids)]
        for configuration,b in common.groupby("configuration"):
            for h,a,cell in ((0,0,"00"),(1,0,"10"),(0,1,"01"),(1,1,"11")):
                low_rows.append({"league":league,"configuration":configuration,"cell":cell,"n":len(b),
                                 "observed":float((b.full_time_home_goals.eq(h)&b.full_time_away_goals.eq(a)).mean()),
                                 "predicted":float(b[f"p_{h}_{a}"].mean())})
        metrics_for_league=selection[selection.league.eq(league)]
        selected_metric=metrics_for_league[metrics_for_league.selected].iloc[0]
        feature_rows.append({"league":league,
                             "validation_weighting_log_loss_gain":validation_baselines[league]["log_loss"]-selected_metric.log_loss,
                             "validation_weighting_rps_gain":validation_baselines[league]["rps"]-selected_metric.rps,
                             "validation_common_eight_n":int(selected_metric.n_scored)})
    features=features.merge(pd.DataFrame(feature_rows),on="league",validate="one_to_one")
    OUT.mkdir(parents=True, exist_ok=True)
    atomic_csv(p, OUT/"validation_predictions.csv"); atomic_csv(fits, OUT/"validation_fits.csv")
    atomic_csv(selection, OUT/"validation_decay_results.csv"); atomic_csv(chosen, OUT/"validation_selections.csv")
    atomic_csv(pd.DataFrame(common_ids), OUT/"validation_common_sample.csv")
    atomic_csv(pd.DataFrame(low_rows), OUT/"validation_low_score_diagnostics.csv")
    atomic_csv(features, OUT/"pretest_explanatory_features.csv")
    lock = {"protocol":"1.0.0", "candidate_sha256":meta["candidate_sha256"], "config_sha256":meta["config_sha256"],
            "validation_predictions_sha256":sha(OUT/"validation_predictions.csv"),
            "validation_fits_sha256":sha(OUT/"validation_fits.csv"), "selections_sha256":sha(OUT/"validation_selections.csv"),
            "features_sha256":sha(OUT/"pretest_explanatory_features.csv"),
            "validation_low_scores_sha256":sha(OUT/"validation_low_score_diagnostics.csv"),
            "status":"validation selection sealed before test evaluation"}
    atomic(OUT/"validation_lock.json", encode(lock))
    print("Validation selection and pretest features sealed", flush=True)


def test_period(workers=4):
    meta = preflight(); lock = json.loads((OUT/"validation_lock.json").read_text())
    if lock["candidate_sha256"] != meta["candidate_sha256"] or lock["config_sha256"] != meta["config_sha256"]:
        raise RuntimeError("Validation lock inputs differ from frozen protocol")
    for key, file in [("validation_predictions_sha256","validation_predictions.csv"),("validation_fits_sha256","validation_fits.csv"),
                      ("selections_sha256","validation_selections.csv"),("features_sha256","pretest_explanatory_features.csv"),
                      ("validation_low_scores_sha256","validation_low_score_diagnostics.csv")]:
        if lock[key] != sha(OUT/file): raise RuntimeError(f"Validation lock mismatch: {file}")
    selected = pd.read_csv(OUT/"validation_selections.csv").set_index("league").selected_xi.to_dict()
    if len(selected) != 8: raise RuntimeError("Expected eight frozen validation selections")
    frame = load(["development", "validation", "test"])
    tasks = make_tasks(frame, "test", selected)
    results = run_tasks(tasks, workers)
    p, fits = flatten(results, frame); p = add_scores(p)
    atomic_csv(p, OUT/"test_predictions.csv"); atomic_csv(fits, OUT/"test_fits.csv")
    report(p, fits, selected, meta)


def report(p, fits, selected, meta):
    rows, perf, low_rows, = [], [], []
    for league, g in p.groupby("league", sort=True):
        sample_ids = {m: set(g.loc[(g.model == m)&g.status.eq("ok"), "match_id"]) for m in MODELS}
        common = set.intersection(*(sample_ids[m] for m in MODELS))
        for model in MODELS:
            good = g[(g.model == model)&g.status.eq("ok")]
            common_g = good[good.match_id.isin(common)]
            perf.append({"league":league,"model":model,"selected_xi":selected[league] if model==MODELS[2] else np.nan,
                         "eligible":g.match_id.nunique(),"available":len(good),"coverage_pct":100*len(good)/g.match_id.nunique(),
                         "common_three_n":len(common),"common_three_log_loss":common_g.log_loss.mean(),"common_three_rps":common_g.rps.mean()})
        for letter, left, right in (("A","poisson","dixon_coles"),("B","dixon_coles","dixon_coles_weighted")):
            pair = sample_ids[left] & sample_ids[right]
            for metric in ("log_loss","rps"):
                for scope, ids in (("pairwise",pair),("common_three",common)):
                    a = g[(g.model==left)&g.match_id.isin(ids)].set_index("match_id")[metric]
                    b = g[(g.model==right)&g.match_id.isin(ids)].set_index("match_id")[metric]
                    gain = a-b
                    rows.append({"league":league,"comparison":letter,"metric":metric,"scope":scope,"n":len(ids),
                                 "eligible":g.match_id.nunique(),"coverage_pct":100*len(ids)/g.match_id.nunique(),
                                 "baseline":a.mean(),"candidate":b.mean(),"gain":gain.mean(),
                                 "improved":int(gain.gt(0).sum()),"worsened":int(gain.lt(0).sum()),"tied":int(gain.eq(0).sum())})
    pairs = pd.DataFrame(rows); performance = pd.DataFrame(perf)
    zero_audit=[]
    for league,xi in selected.items():
        if xi != 0: continue
        g=p[p.league.eq(league)]
        a=g[g.model.eq("dixon_coles")].set_index("match_id").sort_index()
        b=g[g.model.eq("dixon_coles_weighted")].set_index("match_id").sort_index()
        if not a.index.equals(b.index) or not a.status.equals(b.status):
            raise RuntimeError(f"Zero-decay test status mismatch: {league}")
        ok=a.status.eq("ok")
        error=float((a.loc[ok,list(PROBABILITY_COLUMNS)]-b.loc[ok,list(PROBABILITY_COLUMNS)]).abs().to_numpy().max())
        if error>1e-8: raise RuntimeError(f"Zero-decay test probabilities disagree: {league} {error}")
        zero_audit.append({"league":league,"zero_decay_max_abs_error":error,"status_differences":0,"common_n":int(ok.sum())})
    pooled=[]
    for (comparison,metric,scope),g in pairs.groupby(["comparison","metric","scope"]):
        for weighting,weights in (("match_weighted",g.n),("equal_competition",None)):
            pooled.append({"comparison":comparison,"metric":metric,"scope":scope,"weighting":weighting,
                           "n_pairs":int(g.n.sum()),"competitions":g.league.nunique(),
                           "gain":np.average(g.gain,weights=weights),"baseline":np.average(g.baseline,weights=weights),
                           "candidate":np.average(g.candidate,weights=weights)})
    validation_p = pd.read_csv(OUT/"validation_predictions.csv", low_memory=False)
    all_p = pd.concat([validation_p, p], ignore_index=True, sort=False)
    validation_fits = pd.read_csv(OUT/"validation_fits.csv", low_memory=False)
    all_fits = pd.concat([validation_fits, fits], ignore_index=True, sort=False)
    coverage = all_p.groupby(["league","period","configuration","model","decay_xi"],as_index=False).agg(
        eligible=("match_id","size"),available=("status",lambda x:int(x.eq("ok").sum())),failed=("status",lambda x:int(x.ne("ok").sum())))
    coverage["coverage_pct"] = 100*coverage.available/coverage.eligible
    rho_frame = all_fits[all_fits.rho.notna()].copy()
    fit_diagnostics = all_fits
    all_failures = all_p[all_p.status.ne("ok")][["league","period","date","configuration","match_id","status","error","fit_id"]]
    all_unseen = all_p[all_p.status.eq("unseen_team")][["league","period","date","configuration","match_id","home_source_name","away_source_name","home_prior","away_prior","error"]]
    low_rows=[]
    for league, league_rows in p.groupby("league"):
        model_ids = {m:set(league_rows.loc[(league_rows.model==m)&league_rows.status.eq("ok"),"match_id"]) for m in MODELS}
        league_common = set.intersection(*(model_ids[m] for m in MODELS))
        for model,g in league_rows[league_rows.status.eq("ok") & league_rows.match_id.isin(league_common)].groupby("model"):
            for cell,(h,a) in zip(("00","10","01","11"),((0,0),(1,0),(0,1),(1,1))):
                low_rows.append({"league":league,"model":model,"cell":cell,"n":len(g),
                                 "observed":float((g.full_time_home_goals.eq(h)&g.full_time_away_goals.eq(a)).mean()),
                                 "predicted":float(g[f"p_{cell[0]}_{cell[1]}"] .mean())})
    FIG.mkdir(parents=True,exist_ok=True)
    outputs={"per_competition_performance.csv":performance,"paired_comparisons.csv":pairs,
             "pooled_descriptive_performance.csv":pd.DataFrame(pooled),"prediction_coverage.csv":coverage,
             "optimization_diagnostics.csv":fit_diagnostics,"prediction_failures.csv":all_failures,
             "unseen_team_diagnostics.csv":all_unseen,"rho_fit_history.csv":rho_frame,
             "zero_decay_equivalence.csv":pd.DataFrame(zero_audit),
             "low_score_diagnostics.csv":pd.DataFrame(low_rows)}
    for name,table in outputs.items(): atomic_csv(table,OUT/name)
    execution_meta={"protocol":"Study 4 v1.0.0","run_completed_local":datetime.now().astimezone().isoformat(),
                    "candidate_sha256":meta["candidate_sha256"],"config_sha256":meta["config_sha256"],
                    "packages":meta["python_packages"],"selected_xi":{k:float(v) for k,v in selected.items()},
                    "decay_grid":list(GRID),"max_goals":MAX_GOALS,"fit_options":FIT_OPTIONS,
                    "test_fixtures":int(p.match_id.nunique()),"validation_lock_sha256":sha(OUT/"validation_lock.json"),
                    "checkpoint_policy":"per competition, period, configuration and date; payload SHA-256 verified"}
    atomic(OUT/"execution_metadata.json",json.dumps(execution_meta,indent=2,sort_keys=True,allow_nan=False).encode())
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for metric,title,filename in (("log_loss","Test log loss","01_test_log_loss.png"),("rps","Test RPS","02_test_rps.png")):
        fig,ax=plt.subplots(figsize=(11,6))
        table=performance.pivot(index="league",columns="model",values=f"common_three_{metric}")
        table.plot(kind="bar",ax=ax); ax.set_title(title); ax.set_ylabel(metric.replace("_"," ")); ax.tick_params(axis="x",rotation=35); fig.tight_layout(); fig.savefig(FIG/filename,dpi=180); plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(13,9))
    for row,(comparison,title) in enumerate((("A","Poisson → Dixon–Coles"),("B","Dixon–Coles → Weighted Dixon–Coles"))):
        for col,metric in enumerate(("log_loss","rps")):
            data=pairs[(pairs.comparison==comparison)&(pairs.metric==metric)&(pairs.scope=="pairwise")].set_index("league")
            data.gain.sort_values().plot.barh(ax=axes[row,col],color="#1b9e77" if comparison=="B" else "#7570b3")
            axes[row,col].axvline(0,color="black",linewidth=.8); axes[row,col].set_title(f"{title}: {metric}"); axes[row,col].set_xlabel("Baseline minus candidate")
    fig.tight_layout(); fig.savefig(FIG/"03_paired_gains.png",dpi=180); plt.close(fig)
    test_coverage=coverage[coverage.period.eq("test")].copy()
    cov=test_coverage.pivot(index="league",columns="model",values="coverage_pct")
    fig,ax=plt.subplots(figsize=(11,6)); cov.plot(kind="bar",ax=ax); ax.set_ylim(0,105); ax.set_ylabel("Successful forecasts (%)"); ax.set_title("Test prediction coverage"); ax.tick_params(axis="x",rotation=35); fig.tight_layout(); fig.savefig(FIG/"04_prediction_coverage.png",dpi=180); plt.close(fig)
    manifest=[]
    for path in sorted(OUT.iterdir()):
        if path.is_file() and path.name not in {"execution_manifest.csv"}:
            manifest.append({"file":path.name,"sha256":sha(path),"bytes":path.stat().st_size})
    for path in sorted(FIG.glob("*.png")): manifest.append({"file":str(path.relative_to(ROOT)),"sha256":sha(path),"bytes":path.stat().st_size})
    atomic_csv(pd.DataFrame(manifest),OUT/"execution_manifest.csv")


def run(step, workers=4):
    print(json.dumps(preflight(),indent=2),flush=True)
    if step=="validation": validation(workers)
    elif step=="test": test_period(workers)
    else: raise ValueError(step)
