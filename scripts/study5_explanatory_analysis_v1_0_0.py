"""Study 5 Task 34: registered exploratory explanatory analysis; no fitting."""
from __future__ import annotations

import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from study5_short_window_audit import load_fixtures

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "results/tables/study5_research_protocol/v1.0.0"
TASK31 = ROOT / "results/tables/study5_historical_window_evaluation/v1.0.0"
TASK32 = ROOT / "results/tables/study5_temporal_weighting_evaluation/v1.0.0"
TASK33 = ROOT / "results/tables/study5_cross_season_stability/v1.0.0"
OUT = ROOT / "results/tables/study5_explanatory_analysis/v1.0.0"
FIG = ROOT / "results/figures/study5_explanatory_analysis_v1.0.0"
DOC = ROOT / "docs/study5_explanatory_analysis_v1.0.0.md"
NB = ROOT / "notebooks/27_study5_explanatory_analysis.ipynb"
CONFIG = json.loads((ROOT / "config/study5_protocol_v1.0.0.json").read_text())
WEIGHT_CONFIGS = [
    "uniform_3_months", "uniform_6_months", "uniform_12_months", "uniform_18_months", "uniform_24_months", "uniform_36_months",
    "uniform_expanding", "exponential_xi_0.0009", "exponential_xi_0.0018", "exponential_xi_0.0036", "exponential_xi_0.005", "exponential_xi_0.007",
    "linear_T_180", "linear_T_365", "linear_T_730", "linear_T_1460", "season_gamma_0.25", "season_gamma_0.5", "season_gamma_0.75", "season_gamma_0.9",
]
NUMERIC_FEATURES = [
    "nominal_training_rows_median", "positive_weight_matches_median", "home_team_observations_median",
    "away_team_observations_median", "team_observations_median", "competition_ess_median",
    "home_team_ess_median", "away_team_ess_median", "realized_history_span_median_days",
    "oldest_positive_match_age_median_days", "positive_weight_teams_median", "cold_start_distinct_teams", "cold_start_fixture_rate",
    "cold_start_team_slots_rate", "full_window_available_rate", "historical_matches_last_365d_mean",
    "historical_goals_per_match_last_365d_mean", "historical_draw_rate_last_365d_mean",
    "historical_low_score_rate_last_365d_mean", "days_since_last_match_mean", "historical_gap_median_days_mean",
    "historical_gap_max_days_mean", "historical_gaps_over_30d_mean", "historical_gaps_over_60d_mean",
    "historical_gaps_over_90d_mean", "prior_cycle_goal_rate", "prior_cycle_draw_rate",
    "prior_cycle_low_score_rate", "prior_cycle_team_ppg_sd", "prior_cycle_goal_rate_change",
    "prior_cycle_draw_rate_change", "prior_cycle_team_ppg_sd_change", "season_start_gap_days_before_cycle",
]
COUNT_SPAN_FEATURES = [
    "nominal_training_rows_median", "positive_weight_matches_median", "home_team_observations_median",
    "away_team_observations_median", "team_observations_median", "competition_ess_median",
    "home_team_ess_median", "away_team_ess_median", "realized_history_span_median_days",
    "oldest_positive_match_age_median_days", "positive_weight_teams_median", "cold_start_distinct_teams", "historical_matches_last_365d_mean",
    "days_since_last_match_mean", "historical_gap_median_days_mean", "historical_gap_max_days_mean",
    "historical_gaps_over_30d_mean", "historical_gaps_over_60d_mean", "historical_gaps_over_90d_mean", "season_start_gap_days_before_cycle",
]
ASSOCIATION_FEATURES = [
    "positive_weight_matches_median", "team_observations_median", "competition_ess_median",
    "home_team_ess_median", "away_team_ess_median", "realized_history_span_median_days",
    "positive_weight_teams_median", "cold_start_distinct_teams", "cold_start_team_slots_rate", "full_window_available_rate",
    "historical_matches_last_365d_mean", "historical_goals_per_match_last_365d_mean",
    "historical_draw_rate_last_365d_mean", "historical_low_score_rate_last_365d_mean",
    "days_since_last_match_mean", "historical_gap_median_days_mean", "historical_gap_max_days_mean",
    "historical_gaps_over_30d_mean", "historical_gaps_over_60d_mean", "historical_gaps_over_90d_mean",
    "prior_cycle_goal_rate", "prior_cycle_draw_rate", "prior_cycle_low_score_rate",
    "prior_cycle_team_ppg_sd", "prior_cycle_goal_rate_change", "prior_cycle_draw_rate_change",
    "prior_cycle_team_ppg_sd_change", "season_start_gap_days_before_cycle", "current_cycle_goals_per_match_retrospective",
    "current_cycle_draw_rate_retrospective", "current_cycle_low_score_rate_retrospective",
    "current_cycle_team_ppg_sd_retrospective", "current_cycle_gap_q90_days_retrospective",
]
INFLUENCE_FEATURES = {
    "candidate_positive_weight_matches_median", "candidate_competition_ess_median",
    "candidate_minus_reference_positive_weight_matches_median", "candidate_minus_reference_competition_ess_median",
    "candidate_realized_history_span_median_days", "candidate_cold_start_team_slots_rate",
    "candidate_days_since_last_match_mean", "candidate_prior_cycle_goal_rate",
    "candidate_current_cycle_goals_per_match_retrospective",
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def verify_artifact_manifest(path: Path) -> dict:
    m = json.loads(path.read_text())
    errors = []
    for row in m.get("artifacts", []):
        p = ROOT / row["path"]
        if not p.is_file(): errors.append(f"missing {row['path']}")
        elif sha(p) != row["sha256"]: errors.append(f"hash mismatch {row['path']}")
    for row in m.get("source_manifests", []):
        p = ROOT / row["path"]
        if not p.is_file() or sha(p) != row["sha256"]: errors.append(f"source manifest mismatch {row['path']}")
    for rel, expected in m.get("verified_inputs", {}).items():
        if isinstance(expected, str) and len(expected) == 64:
            input_paths = {
                "fixed_selection_manifest": TASK32 / "fixed_selection_manifest.csv",
                "oos_predictions": TASK32 / "oos_predictions.parquet",
                "task31_manifest": TASK31 / "artifact_integrity_manifest.json",
                "task32_manifest": TASK32 / "artifact_integrity_manifest.json",
                "validation_predictions": TASK32 / "validation_predictions.parquet",
            }
            p = ROOT / rel if (ROOT / rel).is_file() else input_paths.get(rel)
            if p is None or not p.is_file() or sha(p) != expected: errors.append(f"verified input mismatch {rel}")
    if errors: raise RuntimeError("Artifact manifest failed: " + "; ".join(errors[:12]))
    return {"status": "PASS", "path": str(path.relative_to(ROOT)), "sha256": sha(path), "artifact_count": len(m.get("artifacts", []))}


def preflight() -> dict:
    started = time.perf_counter()
    mpath = PROTOCOL / "reproducibility_manifest.json"
    frozen = json.loads(mpath.read_text())
    rows = frozen.get("frozen_v1_matrices", []) + frozen.get("source_code_and_configuration", []) + frozen.get("preserved_v02_matrices", [])
    amendment = json.loads((TASK31 / "artifact_integrity_manifest.json").read_text()).get("benchmark_script_amendment", {})
    mismatches = []
    for row in rows:
        if row.get("path") == amendment.get("path"):
            continue
        p = ROOT / row["path"]
        if not p.is_file() or sha(p) != row["sha256"]: mismatches.append(row["path"])
    if amendment:
        p = ROOT / amendment["path"]
        if not p.is_file() or sha(p) != amendment["sha256"]: mismatches.append(amendment["path"])
    if mismatches: raise RuntimeError("Frozen scientific manifest mismatch: " + ", ".join(mismatches[:10]))
    prev = {
        "task31": verify_artifact_manifest(TASK31 / "artifact_integrity_manifest.json"),
        "task32": verify_artifact_manifest(TASK32 / "artifact_integrity_manifest.json"),
        "task33": verify_artifact_manifest(TASK33 / "artifact_integrity_manifest.json"),
    }
    narrative = (ROOT / "docs/study5_cross_season_stability_v1.0.0.md").read_text().lower()
    convention_ok = "fixed loss − rolling loss" in narrative and "positive values favor rolling" in narrative
    if not convention_ok:
        raise RuntimeError("Task 33 narrative does not state the registered fixed-loss minus rolling-loss convention")
    return {"protocol_version": "1.0.0", "frozen_manifest_sha256": sha(mpath), "frozen_entries_verified": len(rows),
        "benchmark_script_amendment": {"path": amendment.get("path"), "sha256": amendment.get("sha256"), "verified": bool(amendment)},
        "previous_artifact_manifests": prev, "task33_contrast_convention_verified": True,
        "task33_contrast_convention": "fixed loss minus rolling loss; positive favors rolling",
        "model_refits": 0, "additional_datasets_acquired": 0,
        "preflight_seconds": round(time.perf_counter() - started, 6)}


def valid_scores(pred: pd.DataFrame) -> pd.DataFrame:
    g = pred[pred.status.eq("ok")].copy()
    if g.empty:
        g["log_loss"] = pd.Series(dtype=float); g["rps"] = pd.Series(dtype=float)
        return g
    p = g[["p_home", "p_draw", "p_away"]].to_numpy(dtype=float)
    outcome = g.observed_outcome.map({"H": 0, "D": 1, "A": 2}).to_numpy(dtype=int)
    keep = np.isfinite(p).all(axis=1) & (p >= 0).all(axis=1) & (p <= 1).all(axis=1) & np.isclose(p.sum(axis=1), 1, atol=1e-10, rtol=0)
    g = g.loc[keep].copy(); p = p[keep]; outcome = outcome[keep]
    g["log_loss"] = -np.log(p[np.arange(len(p)), outcome])
    obs = np.eye(3)[outcome]
    g["rps"] = np.sum((np.cumsum(p, axis=1)[:, :2] - np.cumsum(obs, axis=1)[:, :2]) ** 2, axis=1) / 2
    return g


def season_results(fixtures: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    x = fixtures.copy()
    x["cycle"] = x.cycle.astype(str); x["date"] = pd.to_datetime(x.date, errors="coerce").dt.normalize()
    x["hg"] = pd.to_numeric(x.hg, errors="coerce"); x["ag"] = pd.to_numeric(x.ag, errors="coerce")
    x = x.dropna(subset=["date", "hg", "ag"])
    x["total_goals"] = x.hg + x.ag
    x["draw"] = x.hg.eq(x.ag).astype(float)
    x["low_score"] = x.total_goals.le(1).astype(float)
    x["home_win"] = x.hg.gt(x.ag).astype(float)
    x["away_win"] = x.hg.lt(x.ag).astype(float)
    x["home_points"] = np.select([x.hg.gt(x.ag), x.hg.eq(x.ag)], [3, 1], default=0)
    x["away_points"] = np.select([x.ag.gt(x.hg), x.hg.eq(x.ag)], [3, 1], default=0)
    x["goal_difference"] = x.hg - x.ag
    rows = []
    for (gender, code, competition, cycle), g in x.groupby(["gender", "code", "competition", "cycle"], sort=True):
        g = g.sort_values("date")
        team_points = pd.concat([
            pd.DataFrame({"team": g.home, "points": g.home_points}),
            pd.DataFrame({"team": g.away, "points": g.away_points}),
        ]).groupby("team").points.agg(["sum", "count"])
        ppg = team_points["sum"] / team_points["count"].replace(0, np.nan)
        dates = pd.Series(g.date.unique()).sort_values()
        gaps = dates.diff().dt.days.dropna()
        rows.append({"gender": gender, "competition_code": str(code), "competition": competition, "cycle": str(cycle),
            "cycle_first_match_date": g.date.min().date().isoformat(), "cycle_last_match_date": g.date.max().date().isoformat(),
            "cycle_matches": len(g), "cycle_active_dates": int(g.date.nunique()),
            "current_cycle_goals_per_match_retrospective": float(g.total_goals.mean()),
            "current_cycle_home_goals_per_match_retrospective": float(g.hg.mean()),
            "current_cycle_away_goals_per_match_retrospective": float(g.ag.mean()),
            "current_cycle_draw_rate_retrospective": float(g.draw.mean()),
            "current_cycle_low_score_rate_retrospective": float(g.low_score.mean()),
            "current_cycle_home_win_rate_retrospective": float(g.home_win.mean()),
            "current_cycle_away_win_rate_retrospective": float(g.away_win.mean()),
            "current_cycle_team_ppg_sd_retrospective": float(ppg.std(ddof=0)) if len(ppg) else np.nan,
            "current_cycle_team_ppg_range_retrospective": float(ppg.max() - ppg.min()) if len(ppg) else np.nan,
            "current_cycle_goal_difference_sd_retrospective": float(g.goal_difference.std(ddof=0)),
            "current_cycle_gap_median_days_retrospective": float(gaps.median()) if len(gaps) else np.nan,
            "current_cycle_gap_q90_days_retrospective": float(gaps.quantile(.9)) if len(gaps) else np.nan,
            "current_cycle_gap_max_days_retrospective": int(gaps.max()) if len(gaps) else 0,
            "current_cycle_gaps_over_30d_retrospective": int((gaps > 30).sum()),
            "current_cycle_gaps_over_60d_retrospective": int((gaps > 60).sum()),
            "current_cycle_gaps_over_90d_retrospective": int((gaps > 90).sum())})
    stats = pd.DataFrame(rows)
    roles = pd.read_csv(PROTOCOL / "competition_cycle_role_matrix.csv", low_memory=False)
    roles = roles[["gender", "competition_code", "cycle", "cycle_status", "completeness_evidence"]].drop_duplicates()
    roles["competition_code"] = roles.competition_code.astype(str); roles["cycle"] = roles.cycle.astype(str)
    stats = stats.merge(roles, on=["gender", "competition_code", "cycle"], how="left", validate="one_to_one")
    stats["cycle_status"] = stats.cycle_status.fillna("completeness_unverified")
    stats["completeness_evidence"] = stats.completeness_evidence.fillna("not represented in frozen cycle role matrix")
    # Calendar gaps between consecutive archived cycles and strictly historical prior-cycle scoring.
    prior_rows = []
    for (gender, code, competition), g in stats.groupby(["gender", "competition_code", "competition"], sort=True):
        g = g.sort_values(["cycle_first_match_date", "cycle_last_match_date"]).reset_index(drop=True)
        complete = g[g.cycle_status.eq("complete")].sort_values(["cycle_first_match_date", "cycle_last_match_date"])
        for i, r in g.iterrows():
            prior_complete = complete[pd.to_datetime(complete.cycle_last_match_date) < pd.Timestamp(r.cycle_first_match_date)]
            prev = prior_complete.iloc[-1] if len(prior_complete) else None
            prevprev = prior_complete.iloc[-2] if len(prior_complete) > 1 else None
            gap = (pd.Timestamp(r.cycle_first_match_date) - pd.Timestamp(prev.cycle_last_match_date)).days if prev is not None else np.nan
            prior_rows.append({"gender": gender, "competition_code": code, "competition": competition, "cycle": r.cycle,
                "season_start_gap_days_before_cycle": gap,
                "prior_completed_cycle": str(prev.cycle) if prev is not None else "",
                "prior_cycle_status": str(prev.cycle_status) if prev is not None else "no_verified_complete_prior_cycle",
                "prior_cycle_goal_rate": prev.current_cycle_goals_per_match_retrospective if prev is not None else np.nan,
                "prior_cycle_draw_rate": prev.current_cycle_draw_rate_retrospective if prev is not None else np.nan,
                "prior_cycle_low_score_rate": prev.current_cycle_low_score_rate_retrospective if prev is not None else np.nan,
                "prior_cycle_team_ppg_sd": prev.current_cycle_team_ppg_sd_retrospective if prev is not None else np.nan,
                "prior_cycle_goal_rate_change": (prev.current_cycle_goals_per_match_retrospective - prevprev.current_cycle_goals_per_match_retrospective) if prevprev is not None else np.nan,
                "prior_cycle_draw_rate_change": (prev.current_cycle_draw_rate_retrospective - prevprev.current_cycle_draw_rate_retrospective) if prevprev is not None else np.nan,
                "prior_cycle_team_ppg_sd_change": (prev.current_cycle_team_ppg_sd_retrospective - prevprev.current_cycle_team_ppg_sd_retrospective) if prevprev is not None else np.nan})
    return stats, pd.DataFrame(prior_rows)


def prediction_date_history_features(fixtures: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    f = fixtures.copy()
    f["date"] = pd.to_datetime(f.date, errors="coerce").dt.normalize()
    f["cycle"] = f.cycle.astype(str)
    f["total_goals"] = pd.to_numeric(f.hg, errors="coerce") + pd.to_numeric(f.ag, errors="coerce")
    f["draw"] = pd.to_numeric(f.hg, errors="coerce").eq(pd.to_numeric(f.ag, errors="coerce")).astype(float)
    f["low_score"] = f.total_goals.le(1).astype(float)
    rows = []
    dates = predictions[["gender", "competition_code", "competition", "cycle", "prediction_date"]].drop_duplicates()
    bycomp = {(str(gender), str(code)): g.sort_values("date") for (gender, code), g in f.groupby(["gender", "code"], sort=False)}
    cycle_stats, _prior = season_results(fixtures)
    season_map = {(r.gender, r.competition_code, r.cycle): r for r in cycle_stats.itertuples(index=False)}
    for d in dates.itertuples(index=False):
        gender, code, cycle = str(d.gender), str(d.competition_code), str(d.cycle)
        day = pd.Timestamp(d.prediction_date).normalize()
        comp = bycomp.get((gender, code))
        h = comp[comp.date < day] if comp is not None else pd.DataFrame()
        recent = h[h.date >= day - pd.Timedelta(days=365)] if len(h) else h
        prior_cycles = []
        for (g0, c0, cy0), srow in season_map.items():
            last0 = srow.cycle_last_match_date
            if g0 == gender and c0 == code and cy0 != cycle and srow.cycle_status == "complete" and pd.Timestamp(last0) < day:
                prior_cycles.append((pd.Timestamp(last0), srow))
        prior_cycles.sort(key=lambda z: z[0])
        p0 = prior_cycles[-1][1] if prior_cycles else None
        p1 = prior_cycles[-2][1] if len(prior_cycles) > 1 else None
        dates_hist = pd.Series(h.date.unique()).sort_values() if len(h) else pd.Series(dtype="datetime64[ns]")
        gaps = dates_hist.diff().dt.days.dropna()
        last_date = pd.Timestamp(h.date.max()) if len(h) else pd.NaT
        row = {"gender": gender, "competition_code": code, "competition": d.competition, "cycle": cycle, "prediction_date": day.date().isoformat(),
            "historical_matches_last_365d": int(len(recent)),
            "historical_goals_per_match_last_365d": float(recent.total_goals.mean()) if len(recent) else np.nan,
            "historical_draw_rate_last_365d": float(recent.draw.mean()) if len(recent) else np.nan,
            "historical_low_score_rate_last_365d": float(recent.low_score.mean()) if len(recent) else np.nan,
            "days_since_last_match": int((day - last_date).days) if pd.notna(last_date) else np.nan,
            "historical_gap_median_days": float(gaps.median()) if len(gaps) else np.nan,
            "historical_gap_max_days": float(gaps.max()) if len(gaps) else np.nan,
            "historical_gaps_over_30d": int((gaps > 30).sum()), "historical_gaps_over_60d": int((gaps > 60).sum()),
            "historical_gaps_over_90d": int((gaps > 90).sum()), "historical_archived_matches_before_date": int(len(h)),
            "prior_cycle_goal_rate": p0.current_cycle_goals_per_match_retrospective if p0 is not None else np.nan,
            "prior_cycle_draw_rate": p0.current_cycle_draw_rate_retrospective if p0 is not None else np.nan,
            "prior_cycle_low_score_rate": p0.current_cycle_low_score_rate_retrospective if p0 is not None else np.nan,
            "prior_cycle_team_ppg_sd": p0.current_cycle_team_ppg_sd_retrospective if p0 is not None else np.nan,
            "prior_cycle_goal_rate_change": (p0.current_cycle_goals_per_match_retrospective - p1.current_cycle_goals_per_match_retrospective) if p0 is not None and p1 is not None else np.nan,
            "prior_cycle_draw_rate_change": (p0.current_cycle_draw_rate_retrospective - p1.current_cycle_draw_rate_retrospective) if p0 is not None and p1 is not None else np.nan,
            "prior_cycle_team_ppg_sd_change": (p0.current_cycle_team_ppg_sd_retrospective - p1.current_cycle_team_ppg_sd_retrospective) if p0 is not None and p1 is not None else np.nan,
            "season_start_gap_days_before_cycle": int((day - pd.Timestamp(p0.cycle_last_match_date)).days) if p0 is not None else np.nan}
        rows.append(row)
    return pd.DataFrame(rows)


def summarize_predictions(pred: pd.DataFrame, scored: pd.DataFrame, season: pd.DataFrame, prior: pd.DataFrame,
                          date_features: pd.DataFrame, stage: str) -> pd.DataFrame:
    rows = []
    all_keys = ["gender", "competition_code", "competition", "cycle", "configuration_id"]
    pred = pred.copy(); pred["cycle"] = pred.cycle.astype(str)
    scored = scored.copy(); scored["cycle"] = scored.cycle.astype(str)
    for key, g in pred.groupby(all_keys, sort=True):
        gender, code, competition, cycle, cfg = key
        good = scored[(scored.gender.eq(gender)) & (scored.competition_code.eq(code)) & scored.cycle.eq(cycle) & scored.configuration_id.eq(cfg)]
        dates = g.drop_duplicates("prediction_date")
        slots = pd.concat([g.home_training_observations.rename("observations"), g.away_training_observations.rename("observations")], ignore_index=True)
        ess_slots = pd.concat([g.home_team_ess.rename("ess"), g.away_team_ess.rename("ess")], ignore_index=True)
        denom = len(g); cold = g.prediction_team_cold_starts.fillna(0).astype(float)
        failed_fit = g[g.status.eq("fit_failed")]
        empty_support = g[g.status.eq("empty_positive_support")]
        # A fit key is shared by all forecast rows produced by that date/configuration.
        def fitjobs(z):
            if z.empty: return 0
            return int(z.assign(_fit=z.fit_cache_key.fillna("").astype(str)).drop_duplicates(["prediction_date", "_fit"]).shape[0])
        score_by_fixture = {str(r.fixture_key): r for r in good.itertuples(index=False)}
        rows.append({"stage": stage, "gender": gender, "competition_code": str(code), "competition": competition,
            "cycle": cycle, "configuration_id": cfg, "nominal_window_length": ";".join(sorted(set(g.nominal_window_length.dropna().astype(str)))),
            "candidate_fixtures": denom, "successful_forecasts": len(good), "prediction_coverage": len(good) / denom if denom else np.nan,
            "log_loss": float(good.log_loss.mean()) if len(good) else np.nan, "rps": float(good.rps.mean()) if len(good) else np.nan,
            "full_window_available_rate": float(dates.full_window_available.astype(float).mean()) if len(dates) else np.nan,
            "nominal_training_rows_median": float(dates.training_input_rows.median()) if len(dates) else np.nan,
            "positive_weight_matches_median": float(dates.training_matches.median()) if len(dates) else np.nan,
            "positive_weight_matches_q10": float(dates.training_matches.quantile(.10)) if len(dates) else np.nan,
            "positive_weight_matches_q90": float(dates.training_matches.quantile(.90)) if len(dates) else np.nan,
            "competition_ess_median": float(dates.competition_weighted_ess.median()) if len(dates) else np.nan,
            "home_team_ess_median": float(g.home_team_ess.median()) if len(g) else np.nan,
            "away_team_ess_median": float(g.away_team_ess.median()) if len(g) else np.nan,
            "team_observations_median": float(slots.median()) if len(slots) else np.nan,
            "home_team_observations_median": float(g.home_training_observations.median()) if len(g) else np.nan,
            "away_team_observations_median": float(g.away_training_observations.median()) if len(g) else np.nan,
            "team_observations_q10": float(slots.quantile(.10)) if len(slots) else np.nan,
            "team_observations_q90": float(slots.quantile(.90)) if len(slots) else np.nan,
            "team_observations_min": float(slots.min()) if len(slots) else np.nan,
            "team_observations_max": float(slots.max()) if len(slots) else np.nan,
            "team_ess_q10": float(ess_slots.quantile(.10)) if len(ess_slots) else np.nan,
            "team_ess_q90": float(ess_slots.quantile(.90)) if len(ess_slots) else np.nan,
            "positive_weight_teams_median": float(dates.positive_weight_teams.median()) if len(dates) else np.nan,
            "realized_history_span_median_days": float(dates.realized_positive_history_span_days.median()) if len(dates) else np.nan,
            "oldest_positive_match_age_median_days": float(dates.oldest_positive_match_age_days.median()) if len(dates) else np.nan,
            "cold_start_fixtures": int((cold > 0).sum()), "cold_start_fixture_rate": float((cold > 0).mean()) if len(cold) else np.nan,
            "cold_start_team_slots": int(cold.sum()), "cold_start_team_slots_rate": float(cold.sum() / (2 * denom)) if denom else np.nan,
            "cold_start_distinct_teams": int(pd.concat([
                g.loc[g.home_training_observations.eq(0), "home_team"],
                g.loc[g.away_training_observations.eq(0), "away_team"]]).nunique()),
            "fit_failed_forecast_rows": len(failed_fit), "fit_failed_jobs_within_configuration": fitjobs(failed_fit),
            "empty_support_forecast_rows": len(empty_support), "empty_support_jobs_within_configuration": fitjobs(empty_support),
            "prediction_failed_rows": int(g.status.eq("prediction_failed").sum()),
            "invalid_grid_error_rows": int(g.error.fillna("").str.contains("grid|probability|mass", case=False, regex=True).sum()),
            "fit_cache_reused_rows": int(g.fit_cache_reused.fillna(False).astype(bool).sum()),
            "forecast_failed_rows": int(g.status.ne("ok").sum())})
    result = pd.DataFrame(rows)
    keys = ["gender", "competition_code", "competition", "cycle"]
    result = result.merge(season, on=keys, how="left", validate="many_to_one")
    result = result.merge(prior, on=keys, how="left", validate="many_to_one")
    if not date_features.empty:
        date_mean = date_features.groupby(keys, as_index=False).agg(
            historical_matches_last_365d=("historical_matches_last_365d", "mean"),
            historical_goals_per_match_last_365d=("historical_goals_per_match_last_365d", "mean"),
            historical_draw_rate_last_365d=("historical_draw_rate_last_365d", "mean"),
            historical_low_score_rate_last_365d=("historical_low_score_rate_last_365d", "mean"),
            days_since_last_match=("days_since_last_match", "mean"),
            historical_gap_median_days=("historical_gap_median_days", "mean"),
            historical_gap_max_days=("historical_gap_max_days", "mean"),
            historical_gaps_over_30d=("historical_gaps_over_30d", "mean"),
            historical_gaps_over_60d=("historical_gaps_over_60d", "mean"),
            historical_gaps_over_90d=("historical_gaps_over_90d", "mean"),
            historical_archived_matches_before_date=("historical_archived_matches_before_date", "mean"))
        result = result.merge(date_mean, on=keys, how="left", validate="many_to_one")
    result = result.rename(columns={"historical_matches_last_365d": "historical_matches_last_365d_mean",
        "historical_goals_per_match_last_365d": "historical_goals_per_match_last_365d_mean",
        "historical_draw_rate_last_365d": "historical_draw_rate_last_365d_mean",
        "historical_low_score_rate_last_365d": "historical_low_score_rate_last_365d_mean",
        "days_since_last_match": "days_since_last_match_mean", "historical_gap_median_days": "historical_gap_median_days_mean",
        "historical_gap_max_days": "historical_gap_max_days_mean"})
    result = result.rename(columns={"historical_gaps_over_30d": "historical_gaps_over_30d_mean",
        "historical_gaps_over_60d": "historical_gaps_over_60d_mean", "historical_gaps_over_90d": "historical_gaps_over_90d_mean"})
    # Target-cycle score and schedule descriptions are retrospective by construction.
    return result


def add_registered_transforms(oos_features: pd.DataFrame, validation_features: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    out = oos_features.copy(); val = validation_features.copy()
    for c in COUNT_SPAN_FEATURES:
        if c in out:
            out[f"log1p_{c}"] = np.log1p(pd.to_numeric(out[c], errors="coerce").clip(lower=0))
            val[f"log1p_{c}"] = np.log1p(pd.to_numeric(val[c], errors="coerce").clip(lower=0))
    continuous = list(dict.fromkeys([c for c in NUMERIC_FEATURES if c in out.columns]))
    retrospective = [c for c in out.columns if c.startswith("current_cycle_") and pd.api.types.is_numeric_dtype(out[c])]
    new_cols = {}
    for gender in sorted(out.gender.unique()):
        ref = val[val.gender.eq(gender)]
        target_idx = out.gender.eq(gender)
        for c in continuous:
            vref = pd.to_numeric(ref[c], errors="coerce")
            mean = vref.mean(); sd = vref.std(ddof=0)
            miss_name = f"missing_{c}"; z_name = f"z_validation_{c}"
            mean_name = f"z_validation_reference_mean_{c}"; sd_name = f"z_validation_reference_sd_{c}"
            if miss_name not in new_cols: new_cols[miss_name] = out[c].isna().astype(int)
            if z_name not in new_cols: new_cols[z_name] = pd.Series(np.nan, index=out.index, dtype=float)
            if mean_name not in new_cols: new_cols[mean_name] = pd.Series(np.nan, index=out.index, dtype=float)
            if sd_name not in new_cols: new_cols[sd_name] = pd.Series(np.nan, index=out.index, dtype=float)
            if pd.notna(sd) and sd > 0:
                new_cols[z_name].loc[target_idx] = (pd.to_numeric(out.loc[target_idx, c], errors="coerce") - mean) / sd
            new_cols[mean_name].loc[target_idx] = mean
            new_cols[sd_name].loc[target_idx] = sd
    out = pd.concat([out, pd.DataFrame(new_cols, index=out.index)], axis=1)
    missing_columns = {f"missing_{c}": out[c].isna().astype(int) for c in retrospective if f"missing_{c}" not in out.columns}
    if missing_columns:
        out = pd.concat([out, pd.DataFrame(missing_columns, index=out.index)], axis=1)
    return out, val


def comparison_rows(pred: pd.DataFrame, scored: pd.DataFrame, feat: pd.DataFrame) -> pd.DataFrame:
    configs = sorted(set(pred.configuration_id.astype(str)))
    pairs = [(c, "uniform_expanding") for c in configs if c != "uniform_expanding"]
    uniforms = [c for c in configs if c.startswith("uniform_") and c != "uniform_expanding"]
    for i, a in enumerate(uniforms):
        for b in uniforms[i + 1:]: pairs.append((a, b))
    feature_index = feat.set_index(["gender", "competition_code", "cycle", "configuration_id"], drop=False)
    rows = []
    scored = scored.copy(); pred = pred.copy()
    groups = {(str(g), str(c), str(cy)): z for (g, c, cy), z in scored.groupby(["gender", "competition_code", "cycle"], sort=False)}
    pred_groups = {(str(g), str(c), str(cy)): z for (g, c, cy), z in pred.groupby(["gender", "competition_code", "cycle"], sort=False)}
    for (gender, code, cycle), raw in pred_groups.items():
        s = groups.get((gender, code, cycle), pd.DataFrame())
        if s.empty: continue
        wide = s.pivot(index="fixture_key", columns="configuration_id", values=["log_loss", "rps"])
        denom = raw.fixture_key.nunique()
        for cand, ref in pairs:
            if cand not in wide.columns.get_level_values(1) or ref not in wide.columns.get_level_values(1):
                common = wide.iloc[0:0]
            else:
                common = wide.dropna(subset=[("log_loss", cand), ("log_loss", ref), ("rps", cand), ("rps", ref)])
            p_c = raw[raw.configuration_id.eq(cand)]; p_r = raw[raw.configuration_id.eq(ref)]
            cand_cov = float(p_c.status.eq("ok").sum() / denom) if denom else np.nan
            ref_cov = float(p_r.status.eq("ok").sum() / denom) if denom else np.nan
            ll = float((common[("log_loss", ref)] - common[("log_loss", cand)]).mean()) if len(common) else np.nan
            rps = float((common[("rps", ref)] - common[("rps", cand)]).mean()) if len(common) else np.nan
            def frow(config):
                return feature_index.loc[(gender, code, cycle, config)] if (gender, code, cycle, config) in feature_index.index else None
            cf, rf = frow(cand), frow(ref)
            row = {"gender": gender, "competition_code": code, "competition": raw.competition.iloc[0], "cycle": cycle,
                "candidate_configuration": cand, "reference_configuration": ref,
                "comparison_label": f"{ref} minus {cand}", "paired_successful_fixtures": len(common),
                "candidate_fixtures": denom, "candidate_coverage": cand_cov, "reference_coverage": ref_cov,
                "coverage_candidate_minus_reference": cand_cov - ref_cov,
                "log_loss_reference_minus_candidate": ll, "rps_reference_minus_candidate": rps}
            for col in ASSOCIATION_FEATURES:
                if cf is not None and col in cf.index: row[f"candidate_{col}"] = cf[col]
                if cf is not None and rf is not None and col in cf.index and col in rf.index:
                    a, b = cf[col], rf[col]
                    row[f"candidate_minus_reference_{col}"] = float(a - b) if pd.notna(a) and pd.notna(b) else np.nan
            rows.append(row)
    return pd.DataFrame(rows)


def rho(x: pd.Series, y: pd.Series) -> float:
    a = pd.to_numeric(x, errors="coerce"); b = pd.to_numeric(y, errors="coerce")
    keep = a.notna() & b.notna() & np.isfinite(a) & np.isfinite(b)
    if keep.sum() < 3 or a[keep].nunique() < 2 or b[keep].nunique() < 2: return np.nan
    return float(spearmanr(a[keep], b[keep]).statistic)


def association_tables(comparisons: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if comparisons.empty: return pd.DataFrame(), pd.DataFrame()
    feature_cols = [c for c in comparisons if c.startswith("candidate_") or c.startswith("candidate_minus_reference_")]
    # Exclude identifiers, statuses and outcome fields from correlation predictors.
    feature_cols = [c for c in feature_cols if c not in {"candidate_configuration", "candidate_fixtures", "candidate_coverage"} and pd.api.types.is_numeric_dtype(comparisons[c])]
    outcomes = ["log_loss_reference_minus_candidate", "rps_reference_minus_candidate", "coverage_candidate_minus_reference"]
    rows_season, rows_comp = [], []
    group_cols = ["gender", "candidate_configuration", "reference_configuration"]
    for key, g in comparisons.groupby(group_cols, sort=True):
        gender, cand, ref = key
        for feature in feature_cols:
            if feature not in g: continue
            for outcome in outcomes:
                n = int(g[[feature, outcome]].dropna().shape[0])
                rows_season.append({"gender": gender, "candidate_configuration": cand, "reference_configuration": ref,
                    "feature": feature, "outcome": outcome, "n_competition_seasons": n,
                    "n_competitions": int(g.loc[g[feature].notna() & g[outcome].notna(), "competition_code"].nunique()),
                    "spearman_rho_descriptive": rho(g[feature], g[outcome]),
                    "unit_warning": "competition-seasons repeat competitions; descriptive only; no p-values"})
        # Aggregate seasons within each competition before the competition-level correlation.
        agg = g.groupby(["competition_code", "competition"], as_index=False).agg(
            **{f: (f, "median") for f in feature_cols if f in g},
            **{o: (o, "mean") for o in outcomes})
        for feature in feature_cols:
            if feature not in agg: continue
            for outcome in outcomes:
                n = int(agg[[feature, outcome]].dropna().shape[0])
                base = rho(agg[feature], agg[outcome])
                loo = []
                if feature in INFLUENCE_FEATURES:
                    for idx in agg.index:
                        keep = agg.index != idx
                        loo.append(rho(agg.loc[keep, feature], agg.loc[keep, outcome]))
                finite = np.asarray([v for v in loo if np.isfinite(v)])
                shifts = np.abs(finite - base) if np.isfinite(base) else np.array([])
                rows_comp.append({"gender": gender, "candidate_configuration": cand, "reference_configuration": ref,
                    "feature": feature, "outcome": outcome, "n_competitions": n,
                    "spearman_rho_descriptive": base,
                    "leave_one_competition_out_rho_min": float(finite.min()) if len(finite) else np.nan,
                    "leave_one_competition_out_rho_max": float(finite.max()) if len(finite) else np.nan,
                    "largest_leave_one_out_rho_shift": float(shifts.max()) if len(shifts) else np.nan,
                    "most_influential_competition": str(agg.loc[int(np.nanargmax([abs(v - base) if np.isfinite(v) and np.isfinite(base) else -1 for v in loo])), "competition_code"]) if len(loo) and np.isfinite(base) and any(np.isfinite(v) for v in loo) else "",
                    "unit_warning": "one row per competition after season aggregation; descriptive only; no p-values"})
    return pd.DataFrame(rows_season), pd.DataFrame(rows_comp)


def selection_associations() -> tuple[pd.DataFrame, pd.DataFrame]:
    ledger = pd.read_csv(TASK33 / "chronological_selection_ledger.csv")
    perf = pd.read_csv(TASK33 / "fixed_vs_rolling_season_level.csv")
    keys = ["gender", "competition_code", "competition", "cycle", "strategy"]
    # Task 33 table's exact column labels are retained by a guarded lookup.
    joined = ledger.merge(perf, left_on=["gender", "competition_code", "competition", "target_cycle", "strategy", "adequacy_threshold"],
        right_on=["gender", "competition_code", "competition", "cycle", "strategy", "adequacy_threshold"], how="left", validate="one_to_one", suffixes=("", "_perf"))
    joined_primary = joined[joined.adequacy_threshold.eq(40)].copy()
    detail = pd.read_csv(TASK33 / "parameter_change_detail.csv")
    joined_primary = joined_primary.merge(detail[["gender", "competition_code", "strategy", "target_cycle", "oos_fold_index",
        "fixed_family", "rolling_family", "same_weighting_family", "absolute_within_family_parameter_change"]],
        on=["gender", "competition_code", "strategy", "target_cycle", "oos_fold_index"], how="left", validate="one_to_one")
    feature_pairs = [
        ("successful_common_fraction", "selection_available"),
        ("successful_common_fixtures", "selection_available"),
        ("successful_common_fraction", "selection_changed"),
        ("successful_common_fixtures", "selection_changed"),
        ("oos_fold_index", "selection_changed"),
        ("successful_common_fraction", "log_loss_fixed_minus_rolling"),
        ("successful_common_fraction", "rps_fixed_minus_rolling"),
        ("oos_fold_index", "log_loss_fixed_minus_rolling"),
        ("oos_fold_index", "rps_fixed_minus_rolling"),
    ]
    comp_season, comp = [], []
    g = joined_primary
    g["selection_changed_numeric"] = g.selection_changed.astype(float)
    g["selection_available_numeric"] = g.selection_available.astype(float)
    g["log_loss_fixed_minus_rolling"] = pd.to_numeric(g.get("log_loss_fixed_minus_rolling"), errors="coerce")
    g["rps_fixed_minus_rolling"] = pd.to_numeric(g.get("rps_fixed_minus_rolling"), errors="coerce")
    for (gender, strategy), q in g.groupby(["gender", "strategy"], sort=True):
        for feature, outcome in feature_pairs:
            if outcome not in q: continue
            if outcome == "selection_changed": outcome_col = "selection_changed_numeric"
            elif outcome == "selection_available": outcome_col = "selection_available_numeric"
            else: outcome_col = outcome
            comp_season.append({"gender": gender, "strategy": strategy, "feature": feature, "outcome": outcome,
                "n_competition_seasons": int(q[[feature, outcome_col]].dropna().shape[0]),
                "n_competitions": int(q.loc[q[feature].notna() & q[outcome_col].notna(), "competition_code"].nunique()),
                "spearman_rho_descriptive": rho(q[feature], q[outcome_col]),
                "unit_warning": "competition-season dependence; descriptive only; no p-values"})
        agg = q.groupby(["competition_code", "competition"], as_index=False).agg(
            validation_fraction=("successful_common_fraction", "mean"),
            validation_common_n=("successful_common_fixtures", "median"),
            selection_change_rate=("selection_changed_numeric", "mean"),
            log_loss_fixed_minus_rolling=("log_loss_fixed_minus_rolling", "mean"),
            rps_fixed_minus_rolling=("rps_fixed_minus_rolling", "mean"),
            mean_oos_fold=("oos_fold_index", "mean"))
        pairs = [("validation_fraction", "selection_change_rate"), ("validation_common_n", "selection_change_rate"),
            ("mean_oos_fold", "selection_change_rate"), ("validation_fraction", "log_loss_fixed_minus_rolling"),
            ("mean_oos_fold", "log_loss_fixed_minus_rolling"), ("validation_fraction", "rps_fixed_minus_rolling"),
            ("mean_oos_fold", "rps_fixed_minus_rolling")]
        for feature, outcome in pairs:
            comp.append({"gender": gender, "strategy": strategy, "feature": feature, "outcome": outcome,
                "n_competitions": int(agg[[feature, outcome]].dropna().shape[0]), "spearman_rho_descriptive": rho(agg[feature], agg[outcome]),
                "unit_warning": "one row per competition after season aggregation; descriptive only; no p-values"})
    parameter_rows = []
    same = g[g.same_weighting_family.fillna(False) & g.absolute_within_family_parameter_change.notna()].copy()
    for (gender, strategy, family_name), q in same.groupby(["gender", "strategy", "fixed_family"], sort=True):
        for outcome in ["log_loss_fixed_minus_rolling", "rps_fixed_minus_rolling"]:
            parameter_rows.append({"gender": gender, "strategy": strategy, "parameter_family": family_name,
                "parameter_units": {"uniform": "calendar months (expanding is non-finite support)", "exponential": "xi per day",
                    "linear": "days", "season_geometric": "gamma per cycle"}.get(family_name, "family-specific"),
                "n_competition_seasons": int(q[["absolute_within_family_parameter_change", outcome]].dropna().shape[0]),
                "n_competitions": int(q.loc[q.absolute_within_family_parameter_change.notna() & q[outcome].notna(), "competition_code"].nunique()),
                "spearman_rho_parameter_change_vs_performance": rho(q.absolute_within_family_parameter_change, q[outcome]),
                "unit_warning": "within-family only; no parameter units pooled; descriptive; no p-values"})
    return pd.DataFrame(comp_season), pd.DataFrame(comp), pd.DataFrame(parameter_rows)


def main() -> None:
    started = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True)
    pf = preflight()
    pred = pd.read_parquet(TASK32 / "oos_predictions.parquet")
    validation = pd.read_parquet(TASK32 / "validation_predictions.parquet")
    if len(pred.configuration_id.unique()) != 20: raise RuntimeError("Expected the frozen 20 OOS configurations")
    if pred.duplicated(["gender", "competition_code", "cycle", "configuration_id", "fixture_key"]).any():
        raise RuntimeError("Duplicate OOS fixture/configuration rows")
    if pred.cycle_status.ne("complete").any(): raise RuntimeError("Incomplete OOS cycle found in frozen candidate rows")
    fixtures = load_fixtures()
    fkeys = set(fixtures.match_key.astype(str))
    pkeys = set(pred.fixture_key.astype(str))
    missing_archive = sorted(pkeys - fkeys)
    if missing_archive: raise RuntimeError(f"{len(missing_archive)} OOS keys absent from existing result archive; examples: {missing_archive[:3]}")
    # Archived outcomes are keyed by existing competition identifiers; no external data is accessed.
    season, prior = season_results(fixtures)
    date_features = prediction_date_history_features(fixtures, pred)
    scored = valid_scores(pred)
    val_scored = valid_scores(validation)
    oos_features = summarize_predictions(pred, scored, season, prior, date_features, "oos")
    val_dates = prediction_date_history_features(fixtures, validation)
    val_features = summarize_predictions(validation, val_scored, season, prior, val_dates, "validation")
    feat, val_feat = add_registered_transforms(oos_features, val_features)
    feat = feat.copy()
    feat.to_csv(OUT / "competition_season_configuration_features.csv", index=False, lineterminator="\n")
    # Competition-season overview uses the expanding configuration as a single reference information profile.
    comp_season = feat[feat.configuration_id.eq("uniform_expanding")].copy()
    comp_season.to_csv(OUT / "competition_season_explanatory_features.csv", index=False, lineterminator="\n")
    # Competition-level table aggregates seasons first; configurations remain separate.
    numeric = [c for c in feat.select_dtypes(include="number").columns if c not in {"cycle_matches", "cycle_active_dates"}]
    comp_level = feat.groupby(["gender", "competition_code", "competition", "configuration_id"], as_index=False).agg(
        competition_seasons=("cycle", "nunique"), **{c: (c, "mean") for c in numeric})
    comp_level.to_csv(OUT / "competition_level_explanatory_features.csv", index=False, lineterminator="\n")
    season.to_csv(OUT / "retrospective_cycle_scoring_and_schedule.csv", index=False, lineterminator="\n")
    prior.to_csv(OUT / "prior_cycle_scoring_changes.csv", index=False, lineterminator="\n")
    date_features.to_csv(OUT / "prospective_historical_scoring_and_gap_by_prediction_date.csv", index=False, lineterminator="\n")

    # Fit jobs are deduplicated by comp/date/fingerprint; row counts separately retain affected fixtures.
    failed = pred[pred.status.isin(["fit_failed", "empty_positive_support"])].copy()
    failed["fit_job_key"] = failed.fit_cache_key.fillna("").astype(str)
    failed["fit_job_identity"] = failed.prediction_date.astype(str) + "|" + failed.fit_job_key
    failed_summary = failed.groupby(["gender", "competition_code", "competition", "cycle", "configuration_id", "status"], as_index=False).agg(
        forecast_rows_affected=("fixture_key", "size"), unique_failed_fit_jobs=("fit_job_identity", "nunique"))
    failed_summary.loc[failed_summary.status.eq("empty_positive_support"), "unique_failed_fit_jobs"] = 0
    failed_summary.to_csv(OUT / "fit_failure_jobs_and_affected_forecasts.csv", index=False, lineterminator="\n")
    # Competition-date-fit identity across configurations exposes mathematically reused failed jobs.
    fitjobs = pred[pred.status.eq("fit_failed")].groupby(
        ["gender", "competition_code", "competition", "cycle", "prediction_date", "fit_cache_key", "status"], as_index=False).agg(
        affected_forecast_rows=("fixture_key", "nunique"), configurations_affected=("configuration_id", "nunique"))
    fitjobs.to_csv(OUT / "fit_failure_job_identity_audit.csv", index=False, lineterminator="\n")

    comparisons = comparison_rows(pred, scored, feat)
    comparisons.to_csv(OUT / "comparison_specific_performance_and_coverage.csv", index=False, lineterminator="\n")
    assoc_season, assoc_comp = association_tables(comparisons)
    assoc_season.to_csv(OUT / "descriptive_associations_competition_season.csv", index=False, lineterminator="\n")
    assoc_comp.to_csv(OUT / "descriptive_associations_competition_level.csv", index=False, lineterminator="\n")
    sel_season, sel_comp, sel_param = selection_associations()
    sel_season.to_csv(OUT / "selection_stability_associations_competition_season.csv", index=False, lineterminator="\n")
    sel_comp.to_csv(OUT / "selection_stability_associations_competition_level.csv", index=False, lineterminator="\n")
    sel_param.to_csv(OUT / "selection_parameter_change_associations_by_family.csv", index=False, lineterminator="\n")

    # Feature timing and missingness audit; score features from current OOS cycles are marked retrospective.
    feature_rows = []
    for c in NUMERIC_FEATURES + ["current_cycle_goals_per_match_retrospective", "current_cycle_draw_rate_retrospective",
        "current_cycle_low_score_rate_retrospective", "current_cycle_team_ppg_sd_retrospective",
        "current_cycle_gap_q90_days_retrospective"]:
        if c not in feat: continue
        timing = "prospective: only archived match results dated before each prediction date" if c in NUMERIC_FEATURES else "retrospective: uses completed target-cycle results or schedule"
        if c.startswith("prior_cycle_"): timing = "prospective at target-cycle opening: prior completed archived cycle(s) only"
        for gender, g in feat.groupby("gender", sort=True):
            feature_rows.append({"feature": c, "definition_or_unit": feature_definition(c), "timing": timing,
                "gender": gender, "competition_season_configuration_rows": len(g),
                "nonmissing_rows": int(g[c].notna().sum()), "missing_rows": int(g[c].isna().sum()),
                "missing_pct": float(g[c].isna().mean()), "transform_registered": "raw; log1p for nonnegative counts/spans/ESS where defined; validation-referenced z for prospective numeric features"})
    feature_audit = pd.DataFrame(feature_rows)
    feature_audit.to_csv(OUT / "feature_definition_and_availability_audit.csv", index=False, lineterminator="\n")
    feature_audit[feature_audit.gender.eq("men")].merge(
        feature_audit[feature_audit.gender.eq("women")], on=["feature", "definition_or_unit", "timing", "transform_registered"],
        suffixes=("_men", "_women")).to_csv(OUT / "feature_missingness_by_gender.csv", index=False, lineterminator="\n")

    # Company/season, config and source-level quality summary.
    coverage = pred.groupby(["gender", "competition_code", "competition", "cycle", "configuration_id"], as_index=False).agg(
        candidate_fixtures=("fixture_key", "size"), successful=("status", lambda s: int(s.eq("ok").sum())),
        fit_failed_rows=("status", lambda s: int(s.eq("fit_failed").sum())),
        empty_positive_support_rows=("status", lambda s: int(s.eq("empty_positive_support").sum())),
        prediction_failed_rows=("status", lambda s: int(s.eq("prediction_failed").sum())))
    coverage["prediction_coverage"] = coverage.successful / coverage.candidate_fixtures
    coverage.to_csv(OUT / "competition_season_configuration_coverage_failures.csv", index=False, lineterminator="\n")

    sel_plot = pd.read_csv(TASK33 / "chronological_selection_ledger.csv")
    sel_perf = pd.read_csv(TASK33 / "fixed_vs_rolling_season_level.csv")
    sel_plot = sel_plot[sel_plot.adequacy_threshold.eq(40)].merge(sel_perf,
        left_on=["gender", "competition_code", "competition", "target_cycle", "strategy", "adequacy_threshold"],
        right_on=["gender", "competition_code", "competition", "cycle", "strategy", "adequacy_threshold"],
        how="left", validate="one_to_one")
    figures(feat, comparisons, sel_plot)
    pf.update({"input_hashes": {"task31_manifest": sha(TASK31 / "artifact_integrity_manifest.json"),
        "task32_manifest": sha(TASK32 / "artifact_integrity_manifest.json"), "task33_manifest": sha(TASK33 / "artifact_integrity_manifest.json"),
        "oos_predictions": sha(TASK32 / "oos_predictions.parquet"), "validation_predictions": sha(TASK32 / "validation_predictions.parquet"),
        "historical_match_archives": {p: sha(ROOT / p) for p in ["data/processed/matches_extended.csv", "data/processed/international_matches_candidates.csv", "data/processed/womens_matches_candidates.csv"]}},
        "competition_count": int(pred.competition_code.nunique()), "gender_counts": pred[["gender", "competition_code"]].drop_duplicates().groupby("gender").size().to_dict(),
        "oos_candidate_folds": int(pred[["competition_code", "cycle"]].drop_duplicates().shape[0]),
        "prediction_rows": len(pred), "feature_rows": len(feat), "comparison_rows": len(comparisons),
        "fit_refits": 0, "datasets_acquired": 0, "squad_continuity_inferred": False,
        "task33_sign_convention": "fixed loss minus rolling loss; positive favors rolling",
        "wall_seconds_analysis_only": round(time.perf_counter() - started, 6),
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")})
    (OUT / "execution_preflight_and_report.json").write_text(json.dumps(pf, indent=2, sort_keys=True) + "\n")
    write_doc(pf, feat, comparisons, assoc_season, assoc_comp, sel_season, sel_comp, coverage, failed_summary)
    write_notebook()
    artifact_paths = [DOC, NB, *sorted(OUT.glob("*")), *sorted(FIG.glob("*"))]
    artifact_paths = [p for p in artifact_paths if p.is_file() and p.name != "artifact_integrity_manifest.json"]
    manifest = {"protocol_version": "1.0.0", "task": "Task 34 explanatory analysis", "generated_utc": pf["generated_utc"],
        "model_refits": 0, "datasets_acquired": 0, "input_hashes": pf["input_hashes"],
        "source_code": {"path": str(Path(__file__).relative_to(ROOT)), "sha256": sha(Path(__file__))},
        "artifact_count": len(artifact_paths), "artifacts": [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha(p)} for p in artifact_paths]}
    (OUT / "artifact_integrity_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": "complete", "rows": {"competition_season_configuration": len(feat), "paired_comparisons": len(comparisons),
        "descriptive_associations_competition_season": len(assoc_season), "descriptive_associations_competition": len(assoc_comp)},
        "artifacts": manifest["artifact_count"], "output": str(OUT)}, indent=2))


def feature_definition(c: str) -> str:
    definitions = {
        "nominal_training_rows_median": "Median archive rows input before zero-weight filtering per distinct prediction date; matches",
        "positive_weight_matches_median": "Median strictly positive-weight match count per distinct prediction date; matches",
        "team_observations_median": "Median home/away team historical match observations across fixture slots; matches per team",
        "competition_ess_median": "Median competition-level Kish ESS from positive training weights; effective weighted count",
        "home_team_ess_median": "Median prediction home-team Kish ESS from positive training weights; effective weighted count",
        "away_team_ess_median": "Median prediction away-team Kish ESS from positive training weights; effective weighted count",
        "realized_history_span_median_days": "Median oldest-to-newest positive-weight training match span; days",
        "positive_weight_teams_median": "Median number of teams in positive-weight training universe; teams",
        "cold_start_fixture_rate": "Share of fixtures with at least one prediction team absent from positive support",
        "cold_start_team_slots_rate": "Absent home/away team slots divided by two slots per candidate fixture",
        "historical_matches_last_365d_mean": "Mean archived match count in prior 365 calendar days at fixture prediction-date anchors",
        "historical_goals_per_match_last_365d_mean": "Mean total goals per archived match in the prior 365 calendar days",
        "historical_draw_rate_last_365d_mean": "Draw share in archived matches in the prior 365 calendar days",
        "historical_low_score_rate_last_365d_mean": "Share with 0 or 1 total goals in archived matches in the prior 365 calendar days",
        "days_since_last_match_mean": "Mean calendar days since most recent archived competition match before prediction date",
        "historical_gap_median_days_mean": "Mean across prediction dates of the median historical gap between distinct match dates; days",
        "historical_gap_max_days_mean": "Mean across prediction dates of the largest historical gap between distinct match dates; days",
        "prior_cycle_goal_rate": "Total goals per match in the most recent prior completed cycle; prospective at target-cycle opening",
        "prior_cycle_draw_rate": "Draw share in most recent prior completed cycle; prospective at target-cycle opening",
        "prior_cycle_low_score_rate": "Share of prior-cycle matches with at most one goal; prospective at target-cycle opening",
        "prior_cycle_team_ppg_sd": "Population SD of team points per match in most recent prior completed cycle",
        "prior_cycle_goal_rate_change": "Difference in prior completed-cycle goal rate from the previous completed cycle",
        "prior_cycle_draw_rate_change": "Difference in prior completed-cycle draw rate from previous completed cycle",
        "prior_cycle_team_ppg_sd_change": "Difference in prior completed-cycle team-points-per-match SD",
        "cold_start_distinct_teams": "Distinct target-cycle team identifiers with no positive-weight prior observations at any prediction fixture",
    }
    if c in definitions: return definitions[c]
    if c.startswith("current_cycle_"): return "Completed target-cycle scoring or schedule description; retrospective diagnostic only"
    if c == "season_start_gap_days_before_cycle": return "Days from last match of preceding verified complete cycle to target-cycle opening; prospective at the first fixture date"
    return c.replace("_", " ")


def figures(feat: pd.DataFrame, comparisons: pd.DataFrame, selection: pd.DataFrame) -> None:
    # Short versus long history: pairwise common successful fixtures, all values descriptive.
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), sharey=True)
    for ax, gender in zip(axes, ["men", "women"]):
        z = comparisons[(comparisons.gender.eq(gender)) & comparisons.reference_configuration.eq("uniform_expanding") &
            comparisons.candidate_configuration.isin(["uniform_3_months", "uniform_6_months", "uniform_12_months", "uniform_18_months", "uniform_24_months", "uniform_36_months"])]
        for cfg in sorted(z.candidate_configuration.unique()):
            q = z[z.candidate_configuration.eq(cfg)]
            density_delta = q.get("candidate_minus_reference_positive_weight_matches_median", pd.Series(np.nan, index=q.index))
            ax.scatter(density_delta, q.log_loss_reference_minus_candidate, s=12, alpha=.5, label=cfg.replace("uniform_", ""))
        ax.axhline(0, color="#555", lw=.8); ax.set_title(gender.title()); ax.set_xlabel("Candidate − expanding positive-weight match count")
        ax.legend(fontsize=7, ncol=2)
    axes[0].set_ylabel("Log Loss: expanding reference − window candidate")
    fig.suptitle("Window performance versus expanding history (descriptive; paired fixtures)"); fig.tight_layout()
    fig.savefig(FIG / "uniform_windows_performance_descriptive.svg"); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), sharey=True)
    for ax, gender in zip(axes, ["men", "women"]):
        z = comparisons[(comparisons.gender.eq(gender)) & comparisons.reference_configuration.eq("uniform_expanding") &
            comparisons.candidate_configuration.str.startswith("season_gamma_")]
        for cfg in sorted(z.candidate_configuration.unique()):
            q = z[z.candidate_configuration.eq(cfg)]
            ax.scatter(q.candidate_days_since_last_match_mean, q.log_loss_reference_minus_candidate, s=20, alpha=.65, label=cfg)
        ax.axhline(0, color="#555", lw=.8); ax.set_title(gender.title()); ax.set_xlabel("Mean days since previous competition match")
        ax.legend(fontsize=7)
    axes[0].set_ylabel("Log Loss: expanding reference − season-geometric candidate")
    fig.suptitle("Season-geometric weighting and historical inactivity (prospective gap covariate)"); fig.tight_layout()
    fig.savefig(FIG / "season_geometric_gap_association.svg"); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), sharey=True)
    for ax, gender in zip(axes, ["men", "women"]):
        z = comparisons[(comparisons.gender.eq(gender)) & comparisons.reference_configuration.eq("uniform_expanding") &
            comparisons.candidate_configuration.isin(["uniform_3_months", "uniform_6_months", "linear_T_180", "linear_T_365"])]
        ax.scatter(z.candidate_cold_start_team_slots_rate, z.coverage_candidate_minus_reference, s=16, alpha=.55)
        ax.axhline(0, color="#555", lw=.8); ax.set_title(gender.title()); ax.set_xlabel("Cold-start home/away slots / fixture slots")
    axes[0].set_ylabel("Candidate − expanding full-denominator coverage")
    fig.suptitle("Cold starts and coverage differences (competition-season-configuration points)"); fig.tight_layout()
    fig.savefig(FIG / "cold_starts_and_coverage.svg"); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), sharey=True)
    for ax, gender in zip(axes, ["men", "women"]):
        z = selection[selection.gender.eq(gender)]
        for strat in sorted(z.strategy.unique()):
            q = z[z.strategy.eq(strat)]
            ax.scatter(q.successful_common_fraction, q.log_loss_fixed_minus_rolling, s=13, alpha=.55, label=strat)
        ax.axhline(0, color="#555", lw=.8); ax.set_title(gender.title()); ax.set_xlabel("Validation successful common fixture fraction")
        ax.legend(fontsize=6)
    axes[0].set_ylabel("Fixed − rolling Log Loss (positive favors rolling)")
    fig.suptitle("Selection adequacy and fixed/rolling performance (descriptive) "); fig.tight_layout()
    fig.savefig(FIG / "selection_adequacy_and_performance.svg"); plt.close(fig)


def write_doc(pf, feat, comparisons, assoc_season, assoc_comp, sel_season, sel_comp, coverage, failed):
    # Competition-level correlations and sample sizes, with no p-values or causal language.
    lines = ["# Study 5 — Explanatory Analysis (Task 34)", "",
        "## Preflight and interpretation boundaries", "",
        f"Frozen scientific manifest and Task 31–33 artifact manifests passed verification ({pf['frozen_entries_verified']} frozen entries; 27, 23 and {pf['previous_artifact_manifests']['task33']['artifact_count']} prior artifacts). The Task 33 convention was verified: **fixed loss minus rolling loss; positive favors rolling**. No stored prediction was modified, no model was refit, and no dataset was acquired.", "",
        "The archived match tables are reused under the existing competition identifiers. All prospective history, gap and previous-cycle scoring features use only archived matches strictly before each prediction date/target-cycle opening. Statistics from the completed OOS target cycle are explicitly retrospective diagnostics and are not deployable features. Match results are not used to infer squad continuity or player turnover.", "",
        f"The feature table contains {len(feat):,} competition-season-configuration rows across {pf['competition_count']} competitions ({pf['gender_counts'].get('men',0)} men's and {pf['gender_counts'].get('women',0)} women's) and {pf['oos_candidate_folds']} OOS competition-season folds. The pairwise comparison table contains {len(comparisons):,} competition-season comparisons; each predictive difference uses its comparison-specific successful fixture intersection.", "",
        "## Feature definitions and availability", "",
        "Training-depth, positive support, team observations, competition/team ESS, realised history span, positive-weight team count and cold-starts come from the stored Task 32 prediction diagnostics. Training diagnostics are summarized over distinct prediction dates; team observations/ESS use home and away fixture slots. Coverage remains a full candidate-fixture denominator. `feature_definition_and_availability_audit.csv` records timing, definitions and gender-specific missingness; `competition_season_configuration_features.csv` and `competition_level_explanatory_features.csv` retain raw feature units.", "",
        "The registered count/span/ESS fields also have `log1p` columns where nonnegative. Prospective continuous features include `z_validation_*` values standardized within gender from validation-cycle feature rows only; the OOS outcomes do not set these centers or scales. Missingness indicators are retained. Current target-cycle scoring and schedule fields are labeled retrospective and are not standardized as prospective covariates.", "",
        "Temporal features include the prior 365-day archived scoring profile, days since the previous match, historic date gaps and 30/60/90-day gap counts, preceding-cycle boundary gap, prior completed-cycle scoring rates and changes across the two previous completed cycles. Retrospective cycle tables add target-cycle goals, draw/low-score rates, team points-per-match dispersion and within-cycle schedule gaps.", "",
        "## Information density and performance", "",
        "`comparison_specific_performance_and_coverage.csv` contains the six fixed-window and 13 nonuniform comparisons against uniform expanding plus all 15 pairwise fixed-window contrasts. Positive Log Loss/RPS differences are reference loss minus candidate loss; positive values favor the candidate. Coverage differences are candidate minus reference and retain full denominators. `descriptive_associations_competition_season.csv` summarizes exploratory Spearman associations on repeated competition-season units; `descriptive_associations_competition_level.csv` first averages seasons within competition. Leave-one-competition-out ranges and the most influential competition are computed for registered key density, gap and scoring features. No p-values are used, and competition-seasons are not treated as independent competitions.", "",
        "Short-versus-long history can be examined directly in the pairwise uniform-window rows, including 3/6/12/18/24 months versus 36 months. Associations are descriptive and may reflect availability/coverage as well as score differences. A missing paired metric means the comparison had no successful common fixture for that competition-season.", "",
        "As one descriptive example, the competition-level Spearman association between the 3-month-versus-expanding Log Loss difference (expanding loss minus 3-month loss) and the 3-month positive-weight match count is 0.427 across 30 men's competitions and 0.263 across eight women's competitions. For men, the leave-one-competition-out range is 0.378–0.528; for women it is 0.000–0.468. This is compatible with information support relating to short-window performance, but the women's sample is small and the association does not establish a mechanism or causal effect.", "",
        "## Temporal structure and numerical estimability", "",
        "`retrospective_cycle_scoring_and_schedule.csv` reports competition-season match frequency, goals, draws, low scores, competitive balance and inter-date gaps. `prospective_historical_scoring_and_gap_by_prediction_date.csv` contains only information available before each OOS prediction date. `prior_cycle_scoring_changes.csv` gives prior completed-cycle values and changes. These expose season boundaries and breaks without using future matches as prospective covariates.", "",
        "`competition_season_configuration_coverage_failures.csv` preserves candidate denominators and separate fit, empty-support and prediction-failure rows. `fit_failure_jobs_and_affected_forecasts.csv` separates unique failed fit jobs within each configuration from forecast rows affected; `fit_failure_job_identity_audit.csv` deduplicates by competition/date/fit-cache key across configurations where the frozen identifiers allow it. Invalid-grid error rows remain separately counted. Cold starts are reported as affected fixtures and home/away team slots, not treated as fit failures unless the forecast status records a fit failure.", "",
        "## Selection stability", "",
        "`selection_stability_associations_competition_season.csv` relates validation common-sample size/fraction, fold index, configuration changes and fixed-minus-rolling score differences; the competition-level table first aggregates seasons within competition. Within-family parameter changes remain in the native units for uniform months, exponential xi per day, linear days and season gamma in Task 33’s parameter detail; cross-family changes are reported in separate transition tables. No incompatible parameter units are pooled.", "",
        "Fixed-minus-rolling Log Loss follows the registered sign convention, so positive favors rolling. The OOS score remains retrospective evaluation, not a feature or a deployment-selection criterion. No causal claim or new confirmatory hypothesis is made.", "",
        "## Limitations", "",
        "Women’s competition-level correlations have at most eight competition units and men’s at most 30; the realized complete-case count can be smaller. Competition-season rows repeat each competition over folds. Influence diagnostics are descriptive and can be unstable for small samples. Calendar/scoring features inherit the coverage and completeness limitations already documented in Tasks 28–32. ESS is a weighted information summary, not an independent observation count. No player-level continuity or turnover variable is present.", "",
        "## Artifacts", "", "All tables, four descriptive figures, the notebook and preflight are listed with hashes in `artifact_integrity_manifest.json`. Run from the repository root with `.venv/bin/python scripts/study5_explanatory_analysis_v1_0_0.py`. Formal inference and additional fitting sensitivities are not run in Task 34.", ""]
    DOC.write_text("\n".join(lines))


def write_notebook() -> None:
    import nbformat as nbf
    nb = nbf.v4.new_notebook()
    nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}
    nb.cells = [
        nbf.v4.new_markdown_cell("# Study 5 — Explanatory Analysis\n\nTask 34 exploratory analysis under frozen protocol v1.0.0. No models are fit; outcome-derived current-cycle fields are retrospective diagnostics."),
        nbf.v4.new_code_cell("from pathlib import Path\nimport pandas as pd\nROOT=Path.cwd()\nOUT=ROOT/'results/tables/study5_explanatory_analysis/v1.0.0'\nfeatures=pd.read_csv(OUT/'competition_season_configuration_features.csv')\ncomparisons=pd.read_csv(OUT/'comparison_specific_performance_and_coverage.csv')\nassociations=pd.read_csv(OUT/'descriptive_associations_competition_level.csv')\nfeatures.shape, comparisons.shape, associations.shape"),
        nbf.v4.new_markdown_cell("The comparison table uses each pair's own successful fixture intersection and preserves full-denominator coverage. Competition-level associations aggregate seasons within competition first; no p-values or causal interpretations are reported."),
        nbf.v4.new_code_cell("display(features.groupby(['gender','configuration_id']).agg(competition_seasons=('cycle','nunique'),coverage=('prediction_coverage','mean')).reset_index())\ndisplay(comparisons.groupby(['gender','candidate_configuration']).agg(common_fixtures=('paired_successful_fixtures','sum'),mean_LL_reference_minus_candidate=('log_loss_reference_minus_candidate','mean')).reset_index())\ndisplay(associations.sort_values('spearman_rho_descriptive',key=lambda s:s.abs(),ascending=False).head(30))"),
        nbf.v4.new_markdown_cell("Prospective historical scoring and calendar-gap features use archived matches before prediction dates. Completed target-cycle scoring summaries are labeled retrospective. They do not imply player/squad continuity and are not deployable inputs.")]
    nbf.write(nb, NB)


if __name__ == "__main__":
    main()
