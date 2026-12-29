"""Study 5 Task 33: rolling reselection from stored predictions (no model fits)."""
from __future__ import annotations

import hashlib
import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "results/tables/study5_research_protocol/v1.0.0"
TASK31 = ROOT / "results/tables/study5_historical_window_evaluation/v1.0.0"
TASK32 = ROOT / "results/tables/study5_temporal_weighting_evaluation/v1.0.0"
OUT = ROOT / "results/tables/study5_cross_season_stability/v1.0.0"
FIG = ROOT / "results/figures/study5_cross_season_stability_v1.0.0"
NOTEBOOK = ROOT / "notebooks/26_study5_cross_season_stability.ipynb"
DOC = ROOT / "docs/study5_cross_season_stability_v1.0.0.md"
CONFIG = json.loads((ROOT / "config/study5_protocol_v1.0.0.json").read_text())
STRATEGIES = {
    "best_uniform_window": [f"uniform_{x}_months" for x in (3, 6, 12, 18, 24, 36)] + ["uniform_expanding"],
    "best_positive_exponential": [f"exponential_xi_{x:g}" for x in CONFIG["configurations"]["exponential_xi_per_day"]],
    "best_linear_horizon": [f"linear_T_{x}" for x in CONFIG["configurations"]["linear_T_days"]],
    "best_season_geometric": [f"season_gamma_{x:g}" for x in CONFIG["configurations"]["season_geometric_gamma"]],
    "best_overall_expanding_weight": ["uniform_expanding"] +
        [f"exponential_xi_{x:g}" for x in CONFIG["configurations"]["exponential_xi_per_day"]] +
        [f"linear_T_{x}" for x in CONFIG["configurations"]["linear_T_days"]] +
        [f"season_gamma_{x:g}" for x in CONFIG["configurations"]["season_geometric_gamma"]],
}
TIE_ORDERS = {
    "best_uniform_window": list(reversed(STRATEGIES["best_uniform_window"])),
    "best_positive_exponential": STRATEGIES["best_positive_exponential"],
    "best_linear_horizon": list(reversed(STRATEGIES["best_linear_horizon"])),
    "best_season_geometric": list(reversed(STRATEGIES["best_season_geometric"])),
    "best_overall_expanding_weight": STRATEGIES["best_overall_expanding_weight"],
}
TOL = float(CONFIG["selection"]["log_loss_tie_tolerance"])


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_manifest(path: Path) -> dict:
    m = json.loads(path.read_text())
    errors = []
    for row in m.get("artifacts", []):
        p = ROOT / row["path"]
        if not p.is_file():
            errors.append(f"missing: {row['path']}")
        elif sha(p) != row["sha256"]:
            errors.append(f"hash mismatch: {row['path']}")
    for row in m.get("source_manifests", []):
        p = ROOT / row["path"]
        if not p.is_file() or sha(p) != row["sha256"]:
            errors.append(f"source manifest mismatch: {row['path']}")
    if errors:
        raise RuntimeError("Manifest verification failed: " + "; ".join(errors[:12]))
    return {"path": str(path.relative_to(ROOT)), "sha256": sha(path),
            "artifact_count": len(m.get("artifacts", [])), "status": "PASS"}


def verify_frozen() -> dict:
    mpath = PROTOCOL / "reproducibility_manifest.json"
    m = json.loads(mpath.read_text())
    errors = []
    frozen_rows = m.get("frozen_v1_matrices", []) + m.get("source_code_and_configuration", [])
    frozen_rows += m.get("preserved_v02_matrices", [])
    amendment = json.loads((TASK31 / "artifact_integrity_manifest.json").read_text()).get("benchmark_script_amendment", {})
    amended_path = amendment.get("path")
    for row in frozen_rows:
        if row["path"] == amended_path:
            continue
        p = ROOT / row["path"]
        if not p.is_file() or sha(p) != row["sha256"]:
            errors.append(row["path"])
    if amended_path:
        p = ROOT / amended_path
        if not p.is_file() or sha(p) != amendment.get("sha256"):
            errors.append(amended_path)
    bench = m.get("runtime_benchmark_manifest")
    if isinstance(bench, dict) and bench.get("path"):
        p = ROOT / bench["path"]
        if not p.is_file() or sha(p) != bench.get("sha256"):
            errors.append(bench["path"])
    if errors:
        raise RuntimeError("Frozen scientific manifest mismatch: " + ", ".join(errors[:10]))
    return {"status": "PASS", "manifest_sha256": sha(mpath), "verified_entries": len(frozen_rows),
            "benchmark_script_amendment": {"path": amended_path, "sha256": amendment.get("sha256"), "status": "PASS"}}


def metrics(df: pd.DataFrame) -> pd.DataFrame:
    x = df[df.status.eq("ok")].copy()
    if x.empty:
        x["log_loss"] = pd.Series(dtype=float)
        x["rps"] = pd.Series(dtype=float)
        return x
    probs = x[["p_home", "p_draw", "p_away"]].to_numpy(dtype=float)
    labels = x.observed_outcome.map({"H": 0, "D": 1, "A": 2}).to_numpy(dtype=int)
    valid = np.isfinite(probs).all(axis=1) & (probs >= 0).all(axis=1) & (probs <= 1).all(axis=1)
    valid &= np.isclose(probs.sum(axis=1), 1, atol=1e-10, rtol=0)
    x = x.loc[valid].copy()
    probs = probs[valid]
    labels = labels[valid]
    x["log_loss"] = -np.log(probs[np.arange(len(probs)), labels])
    obs = np.eye(3)[labels]
    x["rps"] = np.sum((np.cumsum(probs, axis=1)[:, :2] - np.cumsum(obs, axis=1)[:, :2]) ** 2, axis=1) / 2
    return x


def select_cycle(frame: pd.DataFrame, code: str, strategy: str, threshold: int, candidate_fixture_n: int | None = None) -> dict:
    cand = STRATEGIES[strategy]
    v = frame[frame.competition_code.eq(code)]
    fixture_n = int(v.fixture_key.nunique()) if candidate_fixture_n is None else int(candidate_fixture_n)
    wide = v.pivot(index="fixture_key", columns="configuration_id", values="log_loss")
    common = wide.dropna(subset=cand) if all(c in wide.columns for c in cand) else wide.iloc[0:0]
    n = len(common)
    frac = n / fixture_n if fixture_n else 0.0
    eligible = n >= threshold and frac >= float(CONFIG["selection"]["minimum_successful_fraction_of_validation_cycle"])
    selected = ""
    best = np.nan
    tied = []
    mean_ess = np.nan
    if eligible:
        llmeans = common[cand].mean(axis=0).to_dict()
        best = min(float(llmeans[c]) for c in cand)
        tied = [c for c in cand if abs(float(llmeans[c]) - best) <= TOL]
        if strategy == "best_overall_expanding_weight" and len(tied) > 1:
            z = v[v.fixture_key.isin(common.index) & v.configuration_id.isin(tied)]
            ess = z.groupby("configuration_id").competition_weighted_ess.mean().to_dict()
            best_ess = max(float(ess.get(c, -math.inf)) for c in tied)
            tied = [c for c in tied if float(ess.get(c, -math.inf)) == best_ess]
            mean_ess = best_ess
        selected = next(c for c in TIE_ORDERS[strategy] if c in tied)
        if not np.isfinite(mean_ess):
            mean_ess = float(v[v.fixture_key.isin(common.index) & v.configuration_id.eq(selected)].competition_weighted_ess.mean())
    return {"candidate_validation_fixtures": fixture_n, "successful_common_fixtures": n,
            "successful_common_fraction": frac, "adequacy_fixtures_required": threshold,
            "adequacy_fraction_required": float(CONFIG["selection"]["minimum_successful_fraction_of_validation_cycle"]),
            "selection_status": "selected" if selected else f"unavailable_{threshold}_80",
            "selected_configuration": selected, "selected_validation_log_loss": best,
            "selected_mean_competition_ess": mean_ess, "tied_configurations": ";".join(tied)}


def config_parameter(config: str) -> tuple[str, float]:
    if not config:
        return "UNAVAILABLE", np.nan
    if config == "uniform_expanding":
        return "uniform", np.inf
    if config.startswith("uniform_"):
        return "uniform", float(config.removeprefix("uniform_").removesuffix("_months"))
    for prefix, family in (("exponential_xi_", "exponential"), ("linear_T_", "linear"), ("season_gamma_", "season_geometric")):
        if config.startswith(prefix):
            return family, float(config.removeprefix(prefix))
    return "unknown", np.nan


def cycle_order(pred: pd.DataFrame, code: str) -> list[str]:
    z = pred[pred.competition_code.eq(code)].groupby("cycle", as_index=False).prediction_date.min()
    z["date"] = pd.to_datetime(z.prediction_date)
    return z.sort_values(["date", "cycle"]).cycle.astype(str).tolist()


def main() -> None:
    t0 = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    pre = {"frozen_protocol": verify_frozen(),
           "task31": verify_manifest(TASK31 / "artifact_integrity_manifest.json"),
           "task32": verify_manifest(TASK32 / "artifact_integrity_manifest.json")}
    fixed_csv = TASK32 / "fixed_selection_manifest.csv"
    pre["task32_fixed_selection_sha256"] = sha(fixed_csv)
    validation = pd.read_parquet(TASK32 / "validation_predictions.parquet")
    oos = pd.read_parquet(TASK32 / "oos_predictions.parquet")
    # Task 31 and Task 32 used different stage labels for configuration batches.
    # They are distinct configurations and are combined after canonicalizing stage.
    validation["stage"] = "validation"
    oos["stage"] = "oos"
    allpred = pd.concat([validation, oos], ignore_index=True)
    key = ["gender", "competition_code", "cycle", "configuration_id", "fixture_key"]
    if allpred.duplicated(key).any():
        raise RuntimeError("Duplicate stored predictions at canonical fixture/configuration key")
    if allpred.cycle_status.ne("complete").any():
        raise RuntimeError("Found non-complete cycles in Task 31/32 candidate predictions")
    # Forecast chronology is also the selection ledger chronology; no same-day training rows.
    pred_date = pd.to_datetime(allpred.prediction_date, errors="raise")
    train_date = pd.to_datetime(allpred.training_last_date, errors="coerce")
    if (train_date.notna() & (train_date >= pred_date)).any():
        raise RuntimeError("Stored prediction violates match_date < prediction_date")
    scored = metrics(allpred)
    raw_cycle_map = {(str(code), str(cycle)): g for (code, cycle), g in allpred.groupby(["competition_code", "cycle"], sort=False)}
    scored_cycle_map = {(str(code), str(cycle)): g for (code, cycle), g in scored.groupby(["competition_code", "cycle"], sort=False)}
    fixed = pd.read_csv(fixed_csv, keep_default_na=False)
    fixed_map = {(r.gender, r.competition_code, r.selection_strategy): r for r in fixed.itertuples(index=False)}
    fixed_uniform = pd.read_csv(TASK31 / "fixed_uniform_window_selection_manifest.csv", keep_default_na=False)
    uniform_map = {(r.gender, r.competition_code): r for r in fixed_uniform.itertuples(index=False)}
    ledger = []
    previous_cycle_scores = {}
    comps = allpred[["gender", "competition_code", "competition"]].drop_duplicates().sort_values(["gender", "competition_code"])
    for comp in comps.itertuples(index=False):
        code = comp.competition_code
        cycles = cycle_order(allpred, code)
        if not cycles:
            continue
        val_cycles = allpred[(allpred.competition_code.eq(code)) & allpred.stage.eq("validation")].cycle.unique().tolist()
        if len(val_cycles) != 1 or cycles[0] != str(val_cycles[0]):
            raise RuntimeError(f"Initial validation cycle is not first for {code}: {val_cycles}, {cycles[:2]}")
        cycle_frame_map = {cy: scored_cycle_map.get((str(code), str(cy)), scored.iloc[0:0]) for cy in cycles}
        for idx, target_cycle in enumerate(cycles[1:], start=1):
            source_cycle = cycles[idx - 1]
            for strategy, candidates in STRATEGIES.items():
                fixedrow = fixed_map.get((comp.gender, code, strategy))
                uniformrow = uniform_map.get((comp.gender, code)) if strategy == "best_uniform_window" else None
                if fixedrow is None and uniformrow is None:
                    raise RuntimeError(f"Missing frozen initial selector {comp.gender}/{code}/{strategy}")
                for threshold in (40, 100):
                    if uniformrow is not None:
                        fixed_sel = (uniformrow.selected_configuration if threshold == 40 else uniformrow.selection_sensitivity_100_configuration)
                        raw_fixed_status = (uniformrow.selection_status if threshold == 40 else uniformrow.selection_sensitivity_100_status)
                    else:
                        fixed_sel = (fixedrow.selected_configuration if threshold == 40 else fixedrow.sensitivity_100_configuration)
                        raw_fixed_status = (fixedrow.selection_status if threshold == 40 else fixedrow.sensitivity_100_status)
                    fixed_status = "selected" if fixed_sel else raw_fixed_status
                    source_fixture_n = int(raw_cycle_map[(str(code), str(source_cycle))].fixture_key.nunique())
                    roll = select_cycle(cycle_frame_map[source_cycle], code, strategy, threshold, source_fixture_n)
                    roll_sel = roll["selected_configuration"]
                    previous_cycle_scores[(comp.gender, code, source_cycle, strategy, threshold)] = roll
                    ledger.append({"gender": comp.gender, "competition_code": code, "competition": comp.competition,
                        "strategy": strategy, "adequacy_threshold": threshold, "target_cycle": target_cycle,
                        "preceding_completed_cycle": source_cycle, "oos_fold_index": idx,
                        "fixed_initial_status": fixed_status, "fixed_configuration": fixed_sel,
                        "rolling_status": roll["selection_status"], "rolling_configuration": roll_sel,
                        "candidate_validation_fixtures": roll["candidate_validation_fixtures"],
                        "successful_common_fixtures": roll["successful_common_fixtures"],
                        "successful_common_fraction": roll["successful_common_fraction"],
                        "adequacy_fixtures_required": threshold,
                        "adequacy_fraction_required": roll["adequacy_fraction_required"],
                        "selected_validation_log_loss": roll["selected_validation_log_loss"],
                        "selected_mean_competition_ess": roll["selected_mean_competition_ess"],
                        "tied_configurations": roll["tied_configurations"],
                        "selection_changed": bool(fixed_sel and roll_sel and fixed_sel != roll_sel),
                        "selection_available": bool(roll_sel), "selection_origin": "preceding_completed_cycle_only"})
    ledger = pd.DataFrame(ledger)
    # Confirm the first rolling origin reproduces the stored fixed selector exactly.
    first = ledger[ledger.oos_fold_index.eq(1)]
    mismatches = first[(first.fixed_configuration.fillna("") != first.rolling_configuration.fillna(""))]
    if len(mismatches):
        raise RuntimeError("First-fold fixed/rolling selection mismatch: " + mismatches.head().to_json(orient="records"))
    date_bounds = allpred.groupby(["competition_code", "cycle"]).prediction_date.agg(first="min", last="max")
    chronology_errors = []
    for row in ledger.itertuples(index=False):
        src = date_bounds.loc[(row.competition_code, row.preceding_completed_cycle)]
        dst = date_bounds.loc[(row.competition_code, row.target_cycle)]
        if pd.Timestamp(src["last"]) >= pd.Timestamp(dst["first"]):
            chronology_errors.append((row.competition_code, row.preceding_completed_cycle, row.target_cycle))
    if chronology_errors:
        raise RuntimeError(f"Selection cycle chronology overlap/future leak: {chronology_errors[:8]}")
    ledger.to_csv(OUT / "chronological_selection_ledger.csv", index=False, lineterminator="\n")
    ledger[ledger.adequacy_threshold.eq(100)].to_csv(OUT / "chronological_selection_ledger_100_fixture_sensitivity.csv", index=False, lineterminator="\n")

    # Construct one full-denominator row per target fixture, strategy and selector.
    raw_oos = oos.copy()
    targets = raw_oos[["gender", "competition_code", "competition", "cycle", "fixture_key", "prediction_date", "home_team", "away_team", "home_goals", "away_goals", "observed_outcome"]].drop_duplicates(["competition_code", "cycle", "fixture_key"])
    target_map = {(str(code), str(cycle)): g for (code, cycle), g in targets.groupby(["competition_code", "cycle"], sort=False)}
    forecast_map = {(str(code), str(cycle), str(cid)): g.set_index("fixture_key") for (code, cycle, cid), g in raw_oos.groupby(["competition_code", "cycle", "configuration_id"], sort=False)}
    eval_rows = []
    for sel_mode, threshold in (("fixed", 40), ("rolling", 40), ("fixed", 100), ("rolling", 100)):
        led = ledger[ledger.adequacy_threshold.eq(threshold)]
        for lr in led.itertuples(index=False):
            t = target_map[(str(lr.competition_code), str(lr.target_cycle))]
            for strategy in [lr.strategy]:
                cid = lr.fixed_configuration if sel_mode == "fixed" else lr.rolling_configuration
                if cid:
                    forecasts = forecast_map.get((str(lr.competition_code), str(lr.target_cycle), str(cid)), pd.DataFrame())
                else:
                    forecasts = pd.DataFrame()
                for r in t.itertuples(index=False):
                    f = forecasts.loc[r.fixture_key] if not forecasts.empty and r.fixture_key in forecasts.index else None
                    if isinstance(f, pd.DataFrame):
                        raise RuntimeError("Nonunique forecast row for selected configuration")
                    status = "selection_unavailable" if not cid else (str(f.status) if f is not None else "missing_forecast")
                    item = {"gender": r.gender, "competition_code": r.competition_code, "competition": r.competition,
                        "cycle": r.cycle, "oos_fold_index": lr.oos_fold_index, "fixture_key": r.fixture_key,
                        "prediction_date": r.prediction_date, "strategy": strategy, "selector": sel_mode,
                        "adequacy_threshold": threshold, "configuration_id": cid, "status": status,
                        "observed_outcome": r.observed_outcome, "selection_changed": lr.selection_changed,
                        "selection_available": bool(cid)}
                    if f is not None:
                        for c in ("p_home", "p_draw", "p_away", "error", "training_matches", "home_training_observations", "away_training_observations", "home_team_ess", "away_team_ess", "competition_weighted_ess", "prediction_team_cold_starts", "realized_positive_history_span_days"):
                            item[c] = f[c]
                    else:
                        item.update({c: np.nan for c in ("p_home", "p_draw", "p_away", "training_matches", "home_training_observations", "away_training_observations", "home_team_ess", "away_team_ess", "competition_weighted_ess", "prediction_team_cold_starts", "realized_positive_history_span_days")})
                        item["error"] = "selection unavailable under frozen adequacy rule"
                    eval_rows.append(item)
    ev = pd.DataFrame(eval_rows)
    ev_scored = metrics(ev)
    ev_scored.to_parquet(OUT / "fixed_rolling_selected_forecasts.parquet", index=False, compression="zstd")

    # Paired fixed/rolling comparisons, at fixture, season and competition levels.
    pairs = []
    metric_cols = ["log_loss", "rps"]
    for (gender, strategy, threshold), g in ev_scored.groupby(["gender", "strategy", "adequacy_threshold"], sort=True):
        wide = g.pivot_table(index=["competition_code", "competition", "cycle", "oos_fold_index", "fixture_key"], columns="selector", values=["log_loss", "rps"], aggfunc="first")
        if not all((m, s) in wide.columns for m in metric_cols for s in ("fixed", "rolling")):
            continue
        j = wide.dropna(subset=[(m, s) for m in metric_cols for s in ("fixed", "rolling")]).copy()
        if j.empty:
            continue
        j.columns = [f"{metric}_{selector}" for metric, selector in j.columns]
        j["ll_fixed_minus_rolling"] = j["log_loss_fixed"] - j["log_loss_rolling"]
        j["rps_fixed_minus_rolling"] = j["rps_fixed"] - j["rps_rolling"]
        comp = j.groupby(level=["competition_code", "competition"]).agg(fixtures=("ll_fixed_minus_rolling", "size"),
            ll=("ll_fixed_minus_rolling", "mean"), rps=("rps_fixed_minus_rolling", "mean")).reset_index()
        pairs.append({"gender": gender, "strategy": strategy, "adequacy_threshold": threshold,
            "paired_fixtures": len(j), "eligible_competitions": len(comp),
            "log_loss_fixed_minus_rolling_equal_competition": comp.ll.mean(),
            "log_loss_fixed_minus_rolling_match_weighted": j.ll_fixed_minus_rolling.mean(),
            "rps_fixed_minus_rolling_equal_competition": comp.rps.mean(),
            "rps_fixed_minus_rolling_match_weighted": j.rps_fixed_minus_rolling.mean()})
        for cr in comp.itertuples(index=False):
            pairs.append({"gender": gender, "strategy": strategy, "adequacy_threshold": threshold,
                "record_type": "competition", "competition_code": cr.competition_code, "competition": cr.competition,
                "paired_fixtures": int(cr.fixtures), "log_loss_fixed_minus_rolling_match_weighted": cr.ll,
                "rps_fixed_minus_rolling_match_weighted": cr.rps})
        byseason = j.groupby(level=["competition_code", "competition", "cycle", "oos_fold_index"]).agg(
            paired_fixtures=("ll_fixed_minus_rolling", "size"), log_loss_fixed_minus_rolling=("ll_fixed_minus_rolling", "mean"),
            rps_fixed_minus_rolling=("rps_fixed_minus_rolling", "mean")).reset_index()
        byseason["gender"] = gender; byseason["strategy"] = strategy; byseason["adequacy_threshold"] = threshold
        byseason.to_csv(OUT / f"_tmp_season_{gender}_{strategy}_{threshold}.csv", index=False)
    pd.DataFrame(pairs).to_csv(OUT / "fixed_vs_rolling_performance.csv", index=False, lineterminator="\n")
    season_files = list(OUT.glob("_tmp_season_*.csv"))
    season = pd.concat([pd.read_csv(p) for p in season_files], ignore_index=True) if season_files else pd.DataFrame()
    for p in season_files: p.unlink()
    season.to_csv(OUT / "fixed_vs_rolling_season_level.csv", index=False, lineterminator="\n")

    # Full-denominator availability / prediction coverage retains unavailable selections.
    cov = ev.groupby(["gender", "strategy", "selector", "adequacy_threshold"], as_index=False).agg(
        candidate_fixtures=("fixture_key", "size"), selection_available_fixtures=("selection_available", "sum"),
        successful_predictions=("status", lambda s: int(s.eq("ok").sum())),
        unavailable_selection_rows=("status", lambda s: int(s.eq("selection_unavailable").sum())),
        fit_failures=("status", lambda s: int(s.eq("fit_failed").sum())),
        empty_positive_support=("status", lambda s: int(s.eq("empty_positive_support").sum())),
        prediction_failures=("status", lambda s: int(s.eq("prediction_failed").sum())),
        missing_forecasts=("status", lambda s: int(s.eq("missing_forecast").sum())))
    cov["prediction_coverage_full_denominator"] = cov.successful_predictions / cov.candidate_fixtures
    cov["selection_availability_full_denominator"] = cov.selection_available_fixtures / cov.candidate_fixtures
    cov.to_csv(OUT / "strategy_availability_and_coverage.csv", index=False, lineterminator="\n")
    ev.groupby(["gender", "strategy", "selector", "adequacy_threshold", "competition_code", "competition", "cycle", "oos_fold_index"], as_index=False).agg(
        candidate_fixtures=("fixture_key", "size"), selected_configuration=("configuration_id", "first"),
        selection_available=("selection_available", "first"), successful_predictions=("status", lambda s: int(s.eq("ok").sum())),
        failures=("status", lambda s: int((~s.eq("ok")).sum()))).to_csv(OUT / "strategy_coverage_by_competition_season.csv", index=False, lineterminator="\n")

    # Eligibility/change summaries and parameter/family transition matrices.
    transitions = ledger[ledger.adequacy_threshold.eq(40)].copy()
    transitions["status_transition"] = transitions.fixed_initial_status.astype(str) + " -> " + transitions.rolling_status.astype(str)
    transitions["configuration_transition"] = transitions.fixed_configuration.astype(str).replace("", "UNAVAILABLE") + " -> " + transitions.rolling_configuration.astype(str).replace("", "UNAVAILABLE")
    transitions.groupby(["gender", "strategy", "status_transition"], as_index=False).size().to_csv(OUT / "selection_eligibility_transitions.csv", index=False, lineterminator="\n")
    config_counts = transitions.groupby(["gender", "strategy", "fixed_configuration", "rolling_configuration"], as_index=False).size()
    config_counts.to_csv(OUT / "configuration_transition_counts.csv", index=False, lineterminator="\n")
    for (gender, strategy), g in config_counts.groupby(["gender", "strategy"], sort=True):
        g.pivot_table(index="fixed_configuration", columns="rolling_configuration", values="size", aggfunc="sum", fill_value=0).to_csv(
            OUT / f"configuration_transition_matrix_{gender}_{strategy}.csv", lineterminator="\n")
    family = transitions.copy()
    family["fixed_family"] = family.fixed_configuration.map(lambda x: x.split("_")[0] if x else "UNAVAILABLE")
    family["rolling_family"] = family.rolling_configuration.map(lambda x: x.split("_")[0] if x else "UNAVAILABLE")
    family_counts = family.groupby(["gender", "strategy", "fixed_family", "rolling_family"], as_index=False).size()
    family_counts.to_csv(OUT / "weighting_family_transition_counts.csv", index=False, lineterminator="\n")
    for (gender, strategy), g in family_counts.groupby(["gender", "strategy"], sort=True):
        g.pivot_table(index="fixed_family", columns="rolling_family", values="size", aggfunc="sum", fill_value=0).to_csv(
            OUT / f"weighting_family_transition_matrix_{gender}_{strategy}.csv", lineterminator="\n")
    transitions["fixed_family"] = transitions.fixed_configuration.map(lambda x: config_parameter(x)[0])
    transitions["rolling_family"] = transitions.rolling_configuration.map(lambda x: config_parameter(x)[0])
    transitions["fixed_parameter"] = transitions.fixed_configuration.map(lambda x: config_parameter(x)[1])
    transitions["rolling_parameter"] = transitions.rolling_configuration.map(lambda x: config_parameter(x)[1])
    both_available = transitions.fixed_configuration.ne("") & transitions.rolling_configuration.ne("")
    transitions["both_available_flag"] = both_available
    transitions["same_weighting_family"] = both_available & transitions.fixed_family.eq(transitions.rolling_family)
    transitions["absolute_within_family_parameter_change"] = np.where(
        transitions.same_weighting_family & np.isfinite(transitions.fixed_parameter) & np.isfinite(transitions.rolling_parameter),
        abs(transitions.fixed_parameter - transitions.rolling_parameter), np.nan)
    transitions["relative_within_family_parameter_change"] = np.where(
        transitions.same_weighting_family & np.isfinite(transitions.fixed_parameter) & (transitions.fixed_parameter != 0),
        transitions.absolute_within_family_parameter_change / abs(transitions.fixed_parameter), np.nan)
    transitions[["gender", "competition_code", "strategy", "target_cycle", "preceding_completed_cycle", "oos_fold_index",
        "fixed_configuration", "rolling_configuration", "fixed_family", "rolling_family", "fixed_parameter", "rolling_parameter",
        "selection_changed", "same_weighting_family", "absolute_within_family_parameter_change",
        "relative_within_family_parameter_change"]].to_csv(OUT / "parameter_change_detail.csv", index=False, lineterminator="\n")
    transitions.groupby(["gender", "strategy"], as_index=False).agg(
        both_available=("both_available_flag", "sum"),
        same_family_available=("same_weighting_family", "sum"),
        weighting_family_changes=("both_available_flag", lambda s: int((s & ~transitions.loc[s.index, "same_weighting_family"]).sum())),
        mean_absolute_within_family_parameter_change=("absolute_within_family_parameter_change", "mean"),
        median_absolute_within_family_parameter_change=("absolute_within_family_parameter_change", "median"),
        mean_relative_within_family_parameter_change=("relative_within_family_parameter_change", "mean")).to_csv(
            OUT / "parameter_change_magnitude_summary.csv", index=False, lineterminator="\n")
    # Eligibility transitions compare consecutive selector cycles, beginning with the initial validation cycle.
    transitions = transitions.sort_values(["gender", "competition_code", "strategy", "adequacy_threshold", "oos_fold_index"])
    transitions["previous_cycle_selection_status"] = transitions.groupby(
        ["gender", "competition_code", "strategy", "adequacy_threshold"]).rolling_status.shift(1)
    transitions.loc[transitions.oos_fold_index.eq(1), "previous_cycle_selection_status"] = transitions.loc[
        transitions.oos_fold_index.eq(1), "fixed_initial_status"]
    transitions["selection_cycle_status_transition"] = transitions.previous_cycle_selection_status.fillna("UNAVAILABLE") + " -> " + transitions.rolling_status
    transitions.groupby(["gender", "strategy", "adequacy_threshold", "selection_cycle_status_transition"], as_index=False).size().to_csv(
        OUT / "selection_eligibility_transitions.csv", index=False, lineterminator="\n")
    stability = transitions[transitions.adequacy_threshold.eq(40)].groupby(["gender", "strategy"], as_index=False).agg(
        competition_cycles=("competition_code", "size"), fixed_available=("fixed_configuration", lambda s: int(s.ne("").sum())),
        rolling_available=("rolling_configuration", lambda s: int(s.ne("").sum())),
        configuration_changes=("selection_changed", "sum"),
        both_available=("both_available_flag", "sum"),
        unchanged_selected=("selection_changed", lambda s: int(((~s) & transitions.loc[s.index, "both_available_flag"]).sum())))
    stability["change_frequency_among_both_available"] = stability.configuration_changes / stability.both_available.replace(0, np.nan)
    stability.to_csv(OUT / "parameter_persistence_summary.csv", index=False, lineterminator="\n")
    transitions["elapsed_oos_cycles_since_initial"] = transitions.oos_fold_index - 1
    transitions.groupby(["gender", "strategy", "oos_fold_index", "elapsed_oos_cycles_since_initial"], as_index=False).agg(
        origins=("competition_code", "size"), fixed_available=("fixed_configuration", lambda s: int(s.ne("").sum())),
        rolling_available=("rolling_configuration", lambda s: int(s.ne("").sum())),
        changed=("selection_changed", "sum")).to_csv(OUT / "selection_stability_by_fold.csv", index=False, lineterminator="\n")

    # Describe outcomes when selected configuration changes/remains the same.
    change_rows = []
    for (gender, strategy), g in ev_scored[ev_scored.adequacy_threshold.eq(40)].groupby(["gender", "strategy"], sort=True):
        w = g.pivot_table(index=["competition_code", "competition", "cycle", "oos_fold_index", "fixture_key"], columns="selector", values=["log_loss", "rps"], aggfunc="first").dropna()
        if w.empty: continue
        ch = ledger[(ledger.gender.eq(gender)) & ledger.strategy.eq(strategy) & ledger.adequacy_threshold.eq(40)].set_index(["competition_code", "target_cycle"]).selection_changed
        for ix, row in w.iterrows():
            flag = bool(ch.get((ix[0], ix[2]), False))
            change_rows.append({"gender": gender, "strategy": strategy, "selection_changed": flag,
                "log_loss_fixed_minus_rolling": float(row[("log_loss", "fixed")] - row[("log_loss", "rolling")]),
                "rps_fixed_minus_rolling": float(row[("rps", "fixed")] - row[("rps", "rolling")])})
    change_df = pd.DataFrame(change_rows)
    if not change_df.empty:
        change_df.groupby(["gender", "strategy", "selection_changed"], as_index=False).agg(
            paired_fixtures=("log_loss_fixed_minus_rolling", "size"),
            log_loss_fixed_minus_rolling=("log_loss_fixed_minus_rolling", "mean"),
            rps_fixed_minus_rolling=("rps_fixed_minus_rolling", "mean")).to_csv(OUT / "descriptive_performance_when_selection_changes.csv", index=False, lineterminator="\n")

    # All-five-strategy common fixture intersections, separately for fixed and rolling.
    common_rows = []
    for gender in sorted(ev_scored.gender.unique()):
        for selector in ("fixed", "rolling"):
            z = ev_scored[(ev_scored.gender.eq(gender)) & ev_scored.selector.eq(selector) & ev_scored.adequacy_threshold.eq(40)]
            wide = z.pivot_table(index=["competition_code", "competition", "cycle", "fixture_key"], columns="strategy", values=["log_loss", "rps"], aggfunc="first")
            needed = [(metric, strat) for metric in ("log_loss", "rps") for strat in STRATEGIES]
            if not all(c in wide for c in needed):
                continue
            common = wide.dropna(subset=needed)
            common_rows.append({"gender": gender, "selector": selector, "intersection": "all_five_strategies",
                "common_fixtures": len(common), "eligible_competition_seasons": common.index.droplevel("fixture_key").nunique(),
                "eligible_competitions": common.index.get_level_values("competition_code").nunique()})
            if len(common):
                for strat in STRATEGIES:
                    comp_means = common[("log_loss", strat)].groupby(level=["competition_code", "competition"]).mean()
                    common_rows[-1][f"{strat}_log_loss_equal_competition"] = float(comp_means.mean())
                    common_rows[-1][f"{strat}_log_loss_match_weighted"] = float(common[("log_loss", strat)].mean())
                    common_rows[-1][f"{strat}_rps_equal_competition"] = float(common[("rps", strat)].groupby(level=["competition_code", "competition"]).mean().mean())
                    common_rows[-1][f"{strat}_rps_match_weighted"] = float(common[("rps", strat)].mean())
    pd.DataFrame(common_rows).to_csv(OUT / "five_strategy_common_intersection_summary.csv", index=False, lineterminator="\n")
    pairwise_common = []
    from itertools import combinations
    for gender in sorted(ev_scored.gender.unique()):
        for selector in ("fixed", "rolling"):
            z = ev_scored[(ev_scored.gender.eq(gender)) & ev_scored.selector.eq(selector) & ev_scored.adequacy_threshold.eq(40)]
            wide = z.pivot_table(index=["competition_code", "competition", "cycle", "fixture_key"], columns="strategy", values=["log_loss", "rps"], aggfunc="first")
            for left, right in combinations(STRATEGIES, 2):
                required = [(metric, side) for metric in ("log_loss", "rps") for side in (left, right)]
                if not all(c in wide for c in required):
                    n = comps_n = seasons_n = 0
                    ll_l = ll_r = rps_l = rps_r = np.nan
                else:
                    common = wide.dropna(subset=required)
                    n = len(common); comps_n = common.index.get_level_values("competition_code").nunique()
                    seasons_n = common.index.droplevel("fixture_key").nunique()
                    if n:
                        ll_l = float(common[("log_loss", left)].mean()); ll_r = float(common[("log_loss", right)].mean())
                        rps_l = float(common[("rps", left)].mean()); rps_r = float(common[("rps", right)].mean())
                    else:
                        ll_l = ll_r = rps_l = rps_r = np.nan
                pairwise_common.append({"gender": gender, "selector": selector, "left_strategy": left,
                    "right_strategy": right, "common_fixtures": n, "eligible_competitions": comps_n,
                    "eligible_competition_seasons": seasons_n, "left_log_loss": ll_l, "right_log_loss": ll_r,
                    "left_rps": rps_l, "right_rps": rps_r})
    pd.DataFrame(pairwise_common).to_csv(OUT / "pairwise_strategy_common_intersections.csv", index=False, lineterminator="\n")

    fold_rows = []
    for (gender, strategy, fold), g in ev_scored[ev_scored.adequacy_threshold.eq(40)].groupby(
        ["gender", "strategy", "oos_fold_index"], sort=True):
        wide = g.pivot_table(index=["competition_code", "competition", "cycle", "fixture_key"], columns="selector",
            values=["log_loss", "rps"], aggfunc="first")
        required = [(metric, selector) for metric in ("log_loss", "rps") for selector in ("fixed", "rolling")]
        if not all(c in wide for c in required):
            continue
        common = wide.dropna(subset=required)
        if common.empty:
            fold_rows.append({"gender": gender, "strategy": strategy, "oos_fold_index": fold,
                "paired_fixtures": 0, "eligible_competitions": 0})
            continue
        ll_diff = common[("log_loss", "fixed")] - common[("log_loss", "rolling")]
        rps_diff = common[("rps", "fixed")] - common[("rps", "rolling")]
        comp_ll = ll_diff.groupby(level=["competition_code", "competition"]).mean()
        comp_rps = rps_diff.groupby(level=["competition_code", "competition"]).mean()
        fold_rows.append({"gender": gender, "strategy": strategy, "oos_fold_index": fold,
            "elapsed_oos_cycles_since_initial": fold - 1, "paired_fixtures": len(common),
            "eligible_competitions": len(comp_ll), "log_loss_fixed_minus_rolling_equal_competition": float(comp_ll.mean()),
            "log_loss_fixed_minus_rolling_match_weighted": float(ll_diff.mean()),
            "rps_fixed_minus_rolling_equal_competition": float(comp_rps.mean()),
            "rps_fixed_minus_rolling_match_weighted": float(rps_diff.mean())})
    pd.DataFrame(fold_rows).to_csv(OUT / "performance_by_oos_fold.csv", index=False, lineterminator="\n")

    # Post-initial-fold comparison is a re-aggregation on fold index >= 2.
    post_rows = []
    for (gender, strategy), g in ev_scored[(ev_scored.adequacy_threshold.eq(40)) & ev_scored.oos_fold_index.ge(2)].groupby(["gender", "strategy"], sort=True):
        w = g.pivot_table(index=["competition_code", "competition", "cycle", "oos_fold_index", "fixture_key"], columns="selector", values=["log_loss", "rps"], aggfunc="first").dropna()
        if w.empty: continue
        comp = (w[("log_loss", "fixed")] - w[("log_loss", "rolling")]).groupby(level=["competition_code", "competition"]).mean()
        rcomp = (w[("rps", "fixed")] - w[("rps", "rolling")]).groupby(level=["competition_code", "competition"]).mean()
        post_rows.append({"gender": gender, "strategy": strategy, "post_initial_paired_fixtures": len(w),
            "eligible_competitions": len(comp), "log_loss_fixed_minus_rolling_equal_competition": comp.mean(),
            "log_loss_fixed_minus_rolling_match_weighted": (w[("log_loss", "fixed")] - w[("log_loss", "rolling")]).mean(),
            "rps_fixed_minus_rolling_equal_competition": rcomp.mean(),
            "rps_fixed_minus_rolling_match_weighted": (w[("rps", "fixed")] - w[("rps", "rolling")]).mean()})
    pd.DataFrame(post_rows).to_csv(OUT / "post_initial_fold_performance.csv", index=False, lineterminator="\n")

    # Descriptive figures only; no inferential procedures are run.
    pf = pd.DataFrame(pairs)
    main_rows = pf[pf.get("record_type", pd.Series(index=pf.index, dtype=object)).isna() & pf.adequacy_threshold.eq(40)] if len(pf) else pf
    if len(main_rows):
        for gender in ("men", "women"):
            z = main_rows[main_rows.gender.eq(gender)]
            fig, ax = plt.subplots(figsize=(10, 4.8))
            ax.axhline(0, color="#555", lw=1)
            x = np.arange(len(z))
            ax.bar(x - .18, z.log_loss_fixed_minus_rolling_equal_competition, width=.36, label="Log Loss")
            ax.bar(x + .18, z.rps_fixed_minus_rolling_equal_competition, width=.36, label="RPS")
            ax.set_xticks(x, z.strategy, rotation=25, ha="right"); ax.set_ylabel("Fixed loss − rolling loss")
            ax.set_title(f"{gender.title()}: fixed versus rolling reselection (positive favors rolling)")
            ax.legend(); fig.tight_layout(); fig.savefig(FIG / f"fixed_vs_rolling_{gender}.svg"); plt.close(fig)
    if len(stability):
        fig, ax = plt.subplots(figsize=(10, 4.8))
        for gender, marker in (("men", "o"), ("women", "s")):
            z = pd.read_csv(OUT / "selection_stability_by_fold.csv")
            z = z[z.gender.eq(gender)].groupby("oos_fold_index", as_index=False).agg(origins=("origins", "sum"), changed=("changed", "sum"))
            if len(z): ax.plot(z.oos_fold_index, z.changed / z.origins, marker=marker, label=gender)
        ax.set(xlabel="OOS fold index", ylabel="Fraction of competition-strategy origins changed", ylim=(0, 1))
        ax.legend(); ax.set_title("Rolling selection changes by fold (descriptive)"); fig.tight_layout()
        fig.savefig(FIG / "selection_change_frequency_by_fold.svg"); plt.close(fig)

    pre["input_hashes"] = {"task31_manifest": sha(TASK31 / "artifact_integrity_manifest.json"),
        "task32_manifest": sha(TASK32 / "artifact_integrity_manifest.json"),
        "validation_predictions": sha(TASK32 / "validation_predictions.parquet"),
        "oos_predictions": sha(TASK32 / "oos_predictions.parquet"),
        "fixed_selection_manifest": sha(fixed_csv)}
    pre["rows"] = {"validation_predictions": len(validation), "oos_predictions": len(oos),
        "selection_ledger_rows": len(ledger), "selected_forecast_denominator_rows": len(ev),
        "fixed_rolling_scored_rows": len(ev_scored), "first_fold_mismatches": len(mismatches)}
    pre["model_refits"] = 0
    pre["formal_inference"] = False
    pre["task34_explanatory_analysis"] = False
    pre["chronological_leakage_checks"] = {"status": "PASS", "rolling_origin_rule": "preceding completed cycle only",
        "target_cycle_after_selection_cycle": True, "same_day_training_excluded": True,
        "first_oos_fold_fixed_equals_rolling_when_available": True, "first_fold_mismatches": len(mismatches)}
    pre["wall_seconds_analysis_only"] = round(time.perf_counter() - t0, 6)
    pre["generated_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    (OUT / "execution_preflight_and_report.json").write_text(json.dumps(pre, indent=2, sort_keys=True) + "\n")
    write_doc(pre, ledger, ev, ev_scored, pd.DataFrame(pairs), cov, stability, season, post_rows, common_rows)
    write_notebook()
    manifest_paths = [p for p in [DOC, NOTEBOOK, *sorted(OUT.glob("*")), *sorted(FIG.glob("*"))] if p.is_file() and p.name != "artifact_integrity_manifest.json"]
    artifact_manifest = {"protocol_version": "1.0.0", "task": "Task 33 cross-season stability",
        "generated_utc": pre["generated_utc"], "model_refits": 0, "verified_inputs": pre["input_hashes"],
        "source_code": {"path": str(Path(__file__).relative_to(ROOT)), "sha256": sha(Path(__file__))},
        "artifact_count": len(manifest_paths), "artifacts": [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha(p)} for p in manifest_paths]}
    (OUT / "artifact_integrity_manifest.json").write_text(json.dumps(artifact_manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": "complete", "rows": pre["rows"], "outputs": [str(OUT), str(FIG), str(DOC), str(NOTEBOOK)]}, indent=2))


def fmt(x, digits=4):
    try:
        return "—" if pd.isna(x) else f"{float(x):.{digits}f}"
    except Exception:
        return str(x)


def write_doc(pre, ledger, ev, scored, pairs, cov, stability, season, post, common):
    main = pairs[(pairs.get("record_type", pd.Series(index=pairs.index, dtype=object)).isna()) & pairs.adequacy_threshold.eq(40)] if len(pairs) else pd.DataFrame()
    lines = ["# Study 5 — Cross-Season Stability and Rolling Reselection (Task 33)", "",
        "## Integrity and scope", "",
        f"Frozen protocol verification: **{pre['frozen_protocol']['status']}** ({pre['frozen_protocol']['verified_entries']} registered entries); Task 31: **{pre['task31']['status']}** ({pre['task31']['artifact_count']} artifacts); Task 32: **{pre['task32']['status']}** ({pre['task32']['artifact_count']} artifacts). Stored forecasts were reused; **zero model refits** were run.", "",
        f"The analysis processed {pre['rows']['validation_predictions']:,} validation prediction rows and {pre['rows']['oos_predictions']:,} OOS prediction rows. It created {pre['rows']['selection_ledger_rows']:,} chronological strategy-origin ledger rows across both the 40-fixture primary rule and 100-fixture sensitivity. Fixed and rolling selectors agreed on the first OOS fold in all available cases; mismatches: {pre['rows']['first_fold_mismatches']}.", "",
        "The OOS artifact labels the two configuration batches `oos` and `out_of_sample`; these were canonicalized and combined by fixture/configuration key. All candidate cycles are marked complete. Each rolling selection used the immediately preceding completed cycle’s stored candidate predictions, with no future-cycle rows.", "",
        "## Fixed versus rolling paired performance", "",
        "Differences below are **fixed loss − rolling loss**, so positive values favor rolling reselection. Each estimate uses identical successful fixtures for that strategy pair. Equal-competition aggregation is primary; match-weighted is complementary. These are descriptive estimates; no formal inference was run.", "",
        "| Gender | Strategy | Paired fixtures | Competitions | Log Loss equal-comp | Log Loss match-weighted | RPS equal-comp | RPS match-weighted |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in main.itertuples(index=False):
        lines.append(f"| {r.gender} | {r.strategy} | {int(r.paired_fixtures)} | {int(r.eligible_competitions)} | {fmt(r.log_loss_fixed_minus_rolling_equal_competition)} | {fmt(r.log_loss_fixed_minus_rolling_match_weighted)} | {fmt(r.rps_fixed_minus_rolling_equal_competition)} | {fmt(r.rps_fixed_minus_rolling_match_weighted)} |")
    primary_cov = cov[cov.adequacy_threshold.eq(40)]
    lines += ["", "### Full-denominator availability and coverage", "",
        "| Gender | Strategy | Fixed selection availability | Rolling selection availability | Fixed prediction coverage | Rolling prediction coverage |", "|---|---|---:|---:|---:|---:|"]
    for gender in ("men", "women"):
        for strategy in STRATEGIES:
            a = primary_cov[(primary_cov.gender.eq(gender)) & primary_cov.strategy.eq(strategy)]
            if a.empty: continue
            f = a[a.selector.eq("fixed")].iloc[0]; r = a[a.selector.eq("rolling")].iloc[0]
            lines.append(f"| {gender} | {strategy} | {f.selection_availability_full_denominator:.1%} | {r.selection_availability_full_denominator:.1%} | {f.prediction_coverage_full_denominator:.1%} | {r.prediction_coverage_full_denominator:.1%} |")
    lines += ["", "The denominator includes every OOS candidate fixture. `strategy_availability_and_coverage.csv` separates unavailable selections, fit failures, empty positive-weight support, prediction failures and successful predictions; the 100-fixture sensitivity is included.", ""]
    lines += ["", "Per-competition paired comparisons are in `fixed_vs_rolling_performance.csv`; per-competition-season-fold comparisons are in `fixed_vs_rolling_season_level.csv`. Coverage is reported separately over every candidate fixture, including unavailable selectors, fit failures and prediction failures.", "",
        "## Selection stability", "", "Selection ledgers retain preceding cycle, target cycle, candidate intersection, adequacy, chosen configuration and explicit unavailable states. The 100-fixture sensitivity is stored separately and does not replace the primary 40/80 rule. Configuration and weighting-family transition matrices, eligibility transitions across selector cycles, within-family parameter change magnitudes, persistence, changes by fold and performance by OOS fold and on post-initial folds are provided as tables.", "",
        "Selection-change versus unchanged performance is descriptive and is not interpreted causally. `descriptive_performance_when_selection_changes.csv` compares the fixed and rolling chosen forecast losses within those subsets. Common-sample summaries across all five strategies are in `five_strategy_common_intersection_summary.csv` when an intersection exists.", "",
        "`performance_by_oos_fold.csv` reports fold and elapsed-cycle paired differences. `post_initial_fold_performance.csv` excludes the first OOS fold as a complementary summary. `pairwise_strategy_common_intersections.csv` and `five_strategy_common_intersection_summary.csv` report pairwise and all-five successful fixture intersections separately for fixed and rolling strategies. Season-level fixed-versus-rolling results remain available in `fixed_vs_rolling_season_level.csv`.", "",
        "## Coverage and limitations", "", "Prediction coverage uses the full target fixture denominator. Selection-unavailable rows remain in the denominator and are not given a fallback configuration. OOS winners are retrospective descriptions and are not treated as deployable strategies. No formal bootstrap inference, additional model fitting or Task 34 explanatory analysis was performed.", "",
        "This task compares selectors using the same archived configurations and predictions. It does not update the frozen protocol or resolve any competition based on OOS performance.", "",
        "## Reproducibility", "", "Run from the repository root with `.venv/bin/python scripts/study5_cross_season_stability_v1_0_0.py`. Input and output SHA-256 hashes are recorded in `artifact_integrity_manifest.json`; execution and preflight checks are in `execution_preflight_and_report.json`.", ""]
    DOC.write_text("\n".join(lines))


def write_notebook():
    import nbformat as nbf
    nb = nbf.v4.new_notebook()
    nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}
    nb.cells = [nbf.v4.new_markdown_cell("# Study 5 — Cross-Season Stability and Rolling Reselection\n\nTask 33 descriptive analysis under frozen protocol v1.0.0. No models are fit in this notebook."),
        nbf.v4.new_code_cell("from pathlib import Path\nimport pandas as pd\nROOT=Path.cwd()\nOUT=ROOT/'results/tables/study5_cross_season_stability/v1.0.0'\nledger=pd.read_csv(OUT/'chronological_selection_ledger.csv')\npaired=pd.read_csv(OUT/'fixed_vs_rolling_performance.csv')\ncoverage=pd.read_csv(OUT/'strategy_availability_and_coverage.csv')\nledger.head(), paired.head(), coverage.head()"),
        nbf.v4.new_markdown_cell("The ledgers identify each target cycle and its immediately preceding completed selection cycle. The paired table uses identical successful fixtures; positive fixed-minus-rolling loss differences favor rolling. Coverage retains unavailable selections in full denominators."),
        nbf.v4.new_code_cell("display(ledger.groupby(['gender','strategy','adequacy_threshold','rolling_status']).size().rename('origins').reset_index())\ndisplay(paired)\ndisplay(coverage)"),
        nbf.v4.new_code_cell("from IPython.display import display, Image\nfor path in sorted((ROOT/'results/figures/study5_cross_season_stability_v1.0.0').glob('*.svg')):\n    print(path)")]
    NOTEBOOK.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(nb, NOTEBOOK)


if __name__ == "__main__":
    main()
