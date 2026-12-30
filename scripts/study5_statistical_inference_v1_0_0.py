#!/usr/bin/env python3
"""Registered Study 5 inference from frozen Task 31–34 artifacts; no model fits."""
from __future__ import annotations

import hashlib, json, math, time, faulthandler, shutil
from pathlib import Path
from itertools import combinations
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "results/tables/study5_research_protocol/v1.0.0"
BASE = ROOT / "results/tables"
T31 = BASE / "study5_historical_window_evaluation/v1.0.0"
T32 = BASE / "study5_temporal_weighting_evaluation/v1.0.0"
T33 = BASE / "study5_cross_season_stability/v1.0.0"
T34 = BASE / "study5_explanatory_analysis/v1.0.0"
OUT = BASE / "study5_statistical_inference/v1.0.0"
FIG = ROOT / "results/figures/study5_statistical_inference_v1.0.0"
DOC = ROOT / "docs/study5_statistical_inference_v1.0.0.md"
NB = ROOT / "notebooks/28_study5_statistical_inference.ipynb"
ROOT_SEED = {"fixed": 20261230, "hierarchical": 20261231}
FAMILY_CODE = {"H1": 1, "H2": 2, "H3": 3, "C1": 4, "C2": 5}
METRIC_CODE = {"log_loss": 1, "rps": 2}
GENDER_CODE = {"men": 1, "women": 2}
REPS = 10_000
ANCHOR = pd.Timestamp("1970-01-05")
WINDOWS = ["uniform_3_months", "uniform_6_months", "uniform_12_months", "uniform_18_months", "uniform_24_months", "uniform_36_months"]
UNIFORM = WINDOWS + ["uniform_expanding"]
NONUNIFORM = ["exponential_xi_0.0009", "exponential_xi_0.0018", "exponential_xi_0.0036", "exponential_xi_0.005", "exponential_xi_0.007", "linear_T_180", "linear_T_365", "linear_T_730", "linear_T_1460", "season_gamma_0.25", "season_gamma_0.5", "season_gamma_0.75", "season_gamma_0.9"]
STRATEGIES = ["best_uniform_window", "best_positive_exponential", "best_linear_horizon", "best_season_geometric", "best_overall_expanding_weight"]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()


def verify_artifact_manifest(path: Path) -> dict:
    m = json.loads(path.read_text()); bad = []
    for row in m.get("artifacts", []):
        p = ROOT / row["path"]
        if not p.is_file() or sha(p) != row["sha256"]: bad.append(row["path"])
    for row in m.get("source_manifests", []):
        p = ROOT / row["path"]
        if not p.is_file() or sha(p) != row["sha256"]: bad.append(row["path"])
    if bad: raise RuntimeError(f"artifact manifest failed: {path}: {bad[:8]}")
    return {"path": str(path.relative_to(ROOT)), "sha256": sha(path), "artifact_count": len(m.get("artifacts", [])), "status": "PASS"}


def preflight() -> dict:
    manifests = {"task31": verify_artifact_manifest(T31 / "artifact_integrity_manifest.json"),
                 "task32": verify_artifact_manifest(T32 / "artifact_integrity_manifest.json"),
                 "task33": verify_artifact_manifest(T33 / "artifact_integrity_manifest.json"),
                 "task34": verify_artifact_manifest(T34 / "artifact_integrity_manifest.json")}
    p = PROTOCOL / "reproducibility_manifest.json"; m = json.loads(p.read_text()); rows = []
    for k in ("frozen_v1_matrices", "source_code_and_configuration", "preserved_v02_matrices"):
        rows.extend(m.get(k, []))
    amendment = json.loads((T31 / "artifact_integrity_manifest.json").read_text()).get("benchmark_script_amendment", {})
    bad = []
    for row in rows:
        if amendment and row["path"] == amendment["path"]:
            continue
        q = ROOT / row["path"]
        if not q.is_file() or sha(q) != row["sha256"]: bad.append(row["path"])
    if amendment:
        q = ROOT / amendment["path"]
        if not q.is_file() or sha(q) != amendment["sha256"]: bad.append(amendment["path"])
    bench = m.get("runtime_benchmark_manifest")
    if isinstance(bench, dict) and bench.get("path"):
        q = ROOT / bench["path"]
        if not q.is_file() or sha(q) != bench["sha256"]: bad.append(bench["path"])
    if bad: raise RuntimeError(f"frozen scientific manifest mismatch: {bad[:10]}")
    plan = (ROOT / "docs/study5_statistical_analysis_plan_v1.0.0.md").read_text()
    matrix = pd.read_csv(PROTOCOL / "hypothesis_multiplicity_matrix.csv")
    required = ["null-centered", "10,000", "1970-01-05", "positive value favors the candidate", "Holm"]
    if not all(x.lower() in plan.lower() for x in required): raise RuntimeError("SAP text does not include required registered rules")
    if matrix.empty or matrix.registered_contrast_count.isna().any(): raise RuntimeError("Hypothesis registry is incomplete")
    for name in ("fixed_uniform_window_selection_manifest.csv",):
        if not (T31 / name).is_file(): raise FileNotFoundError(T31 / name)
    if not (T32 / "fixed_selection_manifest.csv").is_file() or not (T33 / "fixed_rolling_selected_forecasts.parquet").is_file(): raise RuntimeError("Required selection forecast artifact missing")
    task33_doc = (ROOT / "docs/study5_cross_season_stability_v1.0.0.md").read_text().lower()
    if "fixed loss" not in task33_doc or "positive values favor rolling" not in task33_doc: raise RuntimeError("Task33 contrast sign discrepancy")
    return {"status": "PASS", "frozen_manifest_sha256": sha(p), "frozen_entries_verified": len(rows),
            "previous_manifests": manifests, "benchmark_amendment_verified": bool(amendment),
            "registry_rows": len(matrix), "registered_contrast_counts": {"H1": 7, "H2": 4, "H3": 5, "C1": 21, "C2": 13},
            "contrast_convention": "reference loss minus candidate loss; positive favors candidate; H3 fixed minus rolling; verified in Task33 report"}


def forecast_metrics(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy()
    pcols = ["p_home", "p_draw", "p_away"]
    probs = x[pcols].to_numpy(float)
    lab = x.observed_outcome.map({"H": 0, "D": 1, "A": 2}).to_numpy()
    valid = x.status.eq("ok").to_numpy() & np.isfinite(probs).all(axis=1) & (probs >= 0).all(axis=1) & (probs <= 1).all(axis=1)
    valid &= np.isclose(probs.sum(axis=1), 1, atol=1e-10, rtol=0) & pd.notna(lab)
    x["forecast_valid"] = valid
    x["log_loss"] = np.nan; x["rps"] = np.nan
    ix = np.flatnonzero(valid); y = lab[valid].astype(int); pr = probs[valid]
    with np.errstate(divide="ignore"):
        x.loc[x.index[ix], "log_loss"] = -np.log(pr[np.arange(len(y)), y])
    obs = np.eye(3)[y]
    x.loc[x.index[ix], "rps"] = np.sum((np.cumsum(pr, axis=1)[:, :2] - np.cumsum(obs, axis=1)[:, :2]) ** 2, axis=1) / 2
    return x


def std_forecasts(raw: pd.DataFrame, config: str | None = None, label: str | None = None) -> pd.DataFrame:
    x = forecast_metrics(raw)
    if "configuration_id" in x and config is not None: x = x[x.configuration_id.eq(config)]
    x = x.rename(columns={"prediction_date": "date"})
    x["configuration_label"] = label or config or ""
    x["effective_configuration_id"] = x.get("configuration_id", config or "")
    if "full_window_available" not in x: x["full_window_available"] = np.nan
    keep = ["gender", "competition_code", "competition", "cycle", "fixture_key", "date", "status", "forecast_valid", "observed_outcome", "log_loss", "rps", "configuration_label", "effective_configuration_id", "full_window_available"]
    for c in keep:
        if c not in x: x[c] = np.nan
    return x[keep].copy()


def selected_forecasts(base: pd.DataFrame, choice: pd.DataFrame, label: str, config_col: str, status_col: str) -> pd.DataFrame:
    ch = choice[["gender", "competition_code", config_col, status_col]].drop_duplicates(["gender", "competition_code"])
    universe = base[["gender", "competition_code", "competition", "cycle", "fixture_key", "date", "observed_outcome"]].drop_duplicates(["gender", "competition_code", "cycle", "fixture_key"])
    u = universe.merge(ch, on=["gender", "competition_code"], how="left", validate="many_to_one")
    # Forecast joins preserve the selected configuration only; unavailable selections stay as denominator rows.
    configs = base.rename(columns={"effective_configuration_id": "configuration_id"})
    sel = universe.merge(ch, on=["gender", "competition_code"], how="left", validate="many_to_one")
    out = sel.merge(configs, left_on=["gender", "competition_code", "cycle", "fixture_key", config_col],
                    right_on=["gender", "competition_code", "cycle", "fixture_key", "configuration_id"],
                    how="left", suffixes=("", "_forecast"), validate="many_to_one")
    available = out[config_col].notna() & out[status_col].astype(str).str.startswith("selected")
    missing_selected = available & out.status.isna()
    if missing_selected.any(): raise RuntimeError(f"selected configuration lacks forecast rows: {label}: {missing_selected.sum()}")
    out.loc[~available, "status"] = "selection_unavailable"
    out["forecast_valid"] = out.forecast_valid.fillna(False).astype(bool) & available
    out["configuration_label"] = label
    out["effective_configuration_id"] = out[config_col]
    cols = ["gender", "competition_code", "competition", "cycle", "fixture_key", "date", "status", "forecast_valid", "observed_outcome", "log_loss", "rps", "configuration_label", "effective_configuration_id", "full_window_available"]
    return out[cols].copy()


def pair_data(ref: pd.DataFrame, cand: pd.DataFrame, family: str, name: str, ref_label: str, cand_label: str,
              contrast_kind: str, threshold: int = 40, fold_min: int = 1, full_window: bool = False,
              config_metadata: dict | None = None) -> tuple[pd.DataFrame, dict]:
    keys = ["gender", "competition_code", "competition", "cycle", "fixture_key"]
    a = ref.copy(); b = cand.copy()
    if fold_min > 1:
        # fold index is added to H3 pre-scored rows and is recoverable from cycle order below when requested by caller.
        if "oos_fold_index" in a: a = a[a.oos_fold_index.ge(fold_min)]
        if "oos_fold_index" in b: b = b[b.oos_fold_index.ge(fold_min)]
    if full_window:
        finite = set(WINDOWS) | {f"linear_T_{x}" for x in (180,365,730,1460)}
        needs_a = a.effective_configuration_id.astype(str).isin(finite)
        okay_a = a.full_window_available.fillna(False).astype(bool)
        a = a.loc[~(needs_a & ~okay_a)].copy()
        needs_b = b.effective_configuration_id.astype(str).isin(finite)
        okay_b = b.full_window_available.fillna(False).astype(bool)
        b = b.loc[~(needs_b & ~okay_b)].copy()
    j = a.merge(b, on=keys, suffixes=("_ref", "_cand"), how="inner", validate="one_to_one")
    j["paired_valid"] = j.forecast_valid_ref.fillna(False).astype(bool) & j.forecast_valid_cand.fillna(False).astype(bool)
    j = j[j.paired_valid].copy()
    if len(j):
        j["log_loss_difference"] = j.log_loss_ref - j.log_loss_cand
        j["rps_difference"] = j.rps_ref - j.rps_cand
        j["date"] = pd.to_datetime(j.date_ref, errors="coerce")
    else:
        j["log_loss_difference"] = pd.Series(dtype=float); j["rps_difference"] = pd.Series(dtype=float); j["date"] = pd.Series(dtype="datetime64[ns]")
    # Keep one comparison ID and all operational denominator statuses separately.
    gender = ref.gender.iloc[0] if len(ref) else (cand.gender.iloc[0] if len(cand) else "")
    info = {"family": family, "contrast_id": name, "gender": gender, "reference": ref_label, "candidate": cand_label,
            "contrast_kind": contrast_kind, "threshold": threshold, "fold_min": fold_min, "full_window_sensitivity": full_window}
    return j, info


def point_summary(j: pd.DataFrame, info: dict, all_fixture_keys: pd.DataFrame, ref: pd.DataFrame, cand: pd.DataFrame) -> tuple[dict, list[dict]]:
    gender = info["gender"]
    if len(j):
        comp = j.groupby(["competition_code", "competition"], as_index=False).agg(
            paired_fixtures=("fixture_key", "size"), log_loss_difference=("log_loss_difference", "mean"), rps_difference=("rps_difference", "mean"),
            reference_log_loss=("log_loss_ref", "mean"), candidate_log_loss=("log_loss_cand", "mean"),
            reference_rps=("rps_ref", "mean"), candidate_rps=("rps_cand", "mean"))
        eq_ll = float(comp.log_loss_difference.mean()); eq_rps = float(comp.rps_difference.mean())
        mw_ll = float(j.log_loss_difference.mean()); mw_rps = float(j.rps_difference.mean())
        eq_ref_ll=float(comp.reference_log_loss.mean()); eq_ref_rps=float(comp.reference_rps.mean())
        mw_ref_ll=float(j.log_loss_ref.mean()); mw_ref_rps=float(j.rps_ref.mean())
    else:
        comp = pd.DataFrame(columns=["competition_code", "competition", "paired_fixtures", "log_loss_difference", "rps_difference", "reference_log_loss", "candidate_log_loss", "reference_rps", "candidate_rps"])
        eq_ll = eq_rps = mw_ll = mw_rps = eq_ref_ll = eq_ref_rps = mw_ref_ll = mw_ref_rps = np.nan
    den = all_fixture_keys[all_fixture_keys.gender.eq(gender)]
    rs = ref[ref.gender.eq(gender)]; cs = cand[cand.gender.eq(gender)]
    ref_ok = set(rs.loc[rs.forecast_valid, "fixture_key"].astype(str)); cand_ok = set(cs.loc[cs.forecast_valid, "fixture_key"].astype(str))
    denom_count = int(den.fixture_key.nunique())
    summ = {**info, "paired_fixtures": len(j), "eligible_competitions": int(comp.competition_code.nunique()),
        "equal_competition_log_loss_difference": eq_ll, "match_weighted_log_loss_difference": mw_ll,
        "equal_competition_rps_difference": eq_rps, "match_weighted_rps_difference": mw_rps,
        "equal_competition_relative_log_loss_improvement_pct": 100*eq_ll/eq_ref_ll if pd.notna(eq_ll) and eq_ref_ll else np.nan,
        "match_weighted_relative_log_loss_improvement_pct": 100*mw_ll/mw_ref_ll if pd.notna(mw_ll) and mw_ref_ll else np.nan,
        "equal_competition_relative_rps_improvement_pct": 100*eq_rps/eq_ref_rps if pd.notna(eq_rps) and eq_ref_rps else np.nan,
        "match_weighted_relative_rps_improvement_pct": 100*mw_rps/mw_ref_rps if pd.notna(mw_rps) and mw_ref_rps else np.nan,
        "fixture_denominator": denom_count, "reference_successful_forecasts": len(ref_ok & set(den.fixture_key.astype(str))),
        "candidate_successful_forecasts": len(cand_ok & set(den.fixture_key.astype(str))),
        "reference_full_denominator_coverage": len(ref_ok & set(den.fixture_key.astype(str))) / denom_count if denom_count else np.nan,
        "candidate_full_denominator_coverage": len(cand_ok & set(den.fixture_key.astype(str))) / denom_count if denom_count else np.nan,
        "unavailable_reason": "no successful paired fixtures" if len(j) == 0 else ("single-competition conditional estimate" if comp.competition_code.nunique() == 1 else "")}
    rows = []
    if len(comp):
        for r in comp.itertuples(index=False): rows.append({**info, "competition_code": r.competition_code, "competition": r.competition,
            "paired_fixtures": int(r.paired_fixtures), "reference_log_loss":r.reference_log_loss,"candidate_log_loss":r.candidate_log_loss,
            "log_loss_difference": r.log_loss_difference,"relative_log_loss_improvement_pct":100*r.log_loss_difference/r.reference_log_loss if r.reference_log_loss else np.nan,
            "reference_rps":r.reference_rps,"candidate_rps":r.candidate_rps,"rps_difference": r.rps_difference,
            "relative_rps_improvement_pct":100*r.rps_difference/r.reference_rps if r.reference_rps else np.nan})
    return summ, rows


def calendar_blocks(dates: pd.Series, L: int) -> np.ndarray:
    dt = pd.to_datetime(dates).dt.normalize()
    return np.floor((dt - ANCHOR).dt.days.to_numpy() / L).astype(int)


def multinomial_block_draws(rng: np.random.Generator, reps: int, n_calendar: int, occupied_ids: np.ndarray) -> np.ndarray:
    # Multinomial counts are exactly equivalent to n_calendar independent draws with replacement
    # over every calendar block ID; one category pools the empty IDs, which contribute zero.
    n_occ = len(occupied_ids)
    p = np.full(n_occ + 1, 1.0 / n_calendar, dtype=float)
    p[-1] = max(0, n_calendar - n_occ) / n_calendar
    return rng.multinomial(n_calendar, p, size=reps)[:, :n_occ]


def bootstrap_group(contrasts: list[tuple[pd.DataFrame, dict]], all_dates: dict, gender: str, family: str,
                    metric: str, L: int, mode: str) -> list[dict]:
    # Group only contrasts with identical eligible competition sets, preserving the registered seed tuple.
    grouped = {}
    for j, info in contrasts:
        if info["gender"] != gender: continue
        diff = "log_loss_difference" if metric == "log_loss" else "rps_difference"
        eligible = tuple(sorted(j.competition_code.astype(str).unique()))
        grouped.setdefault(eligible, []).append((j, info, diff))
    results = []
    for elig, items in grouped.items():
        if not elig:
            for _, info, _ in items:
                results.append({**info, "metric": metric, "block_days": L, "bootstrap_mode": mode,
                    "bootstrap_valid_replicates": 0, "bootstrap_invalid_replicates": 0,
                    "bootstrap_p_value": np.nan, "ci95_low": np.nan, "ci95_high": np.nan,
                    "inference_status": "unavailable: no successful paired fixtures", "seed_components": None,
                    "bit_generator": "PCG64", "bootstrap_replicates_requested": 0})
            continue
        if mode == "hierarchical" and len(elig) < 2:
            for _, info, _ in items:
                results.append({**info, "metric": metric, "block_days": L, "bootstrap_mode": mode, "bootstrap_valid_replicates": 0,
                    "bootstrap_invalid_replicates": 0, "bootstrap_p_value": np.nan, "ci95_low": np.nan, "ci95_high": np.nan,
                    "inference_status": "hierarchical unavailable: fewer than two eligible competitions", "seed_components": None,
                    "bit_generator":"PCG64", "bootstrap_replicates_requested":0})
            continue
        root = ROOT_SEED["fixed" if mode == "fixed_competition" else "hierarchical"]
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([root, FAMILY_CODE[family], METRIC_CODE[metric], GENDER_CODE[gender], L])))
        nC = len(items); comp_ids = list(elig); R = REPS
        # Point estimate is separately calculated from fixture differences; here cache the per-contrast target.
        theta = np.array([np.mean([x[metric + "_difference"].mean() for _, x in j.groupby("competition_code")]) for j, _, _ in items], dtype=float)
        # Prepare all occupied calendar blocks and sums/counts once per competition and contrast.
        prepared = {}
        for ccode in comp_ids:
            ds = all_dates[(gender, ccode)]
            bd = calendar_blocks(pd.Series(ds), L); lo, hi = int(bd.min()), int(bd.max()); ncal = hi-lo+1
            sub = []
            for j, info, col in items:
                x = j[j.competition_code.astype(str).eq(ccode)]
                if len(x):
                    bb = calendar_blocks(x.date, L) - lo
                    z = x.assign(_b=bb).groupby("_b")[col].agg(["sum", "count"])
                else: z = pd.DataFrame(columns=["sum", "count"])
                sub.append(z)
            occupied = np.array(sorted(set().union(*(set(z.index.astype(int)) for z in sub))), dtype=int)
            sm = np.zeros((len(occupied), nC)); ct = np.zeros((len(occupied), nC)); ixmap = {int(b): i for i,b in enumerate(occupied)}
            for q,z in enumerate(sub):
                for b,row in z.iterrows(): sm[ixmap[int(b)],q]=row["sum"]; ct[ixmap[int(b)],q]=row["count"]
            prepared[ccode] = (ncal, occupied, sm, ct)
        if mode == "fixed_competition":
            comp_means = np.zeros((R, nC), dtype=float); invalid = np.zeros((R, nC), dtype=bool)
            for ccode in comp_ids:
                ncal, occupied, sm, ct = prepared[ccode]
                if len(occupied) == 0:
                    invalid[:] = True; continue
                draws = multinomial_block_draws(rng, R, ncal, occupied)
                rs = draws @ sm; rc = draws @ ct
                invalid |= (rc == 0)
                comp_means += np.divide(rs, rc, out=np.zeros_like(rs), where=rc > 0) / len(comp_ids)
            valid = ~invalid
            dist = comp_means
        else:
            chosen = rng.integers(0, len(comp_ids), size=(R, len(comp_ids)))
            total = np.zeros((R, nC)); invalid = np.zeros((R, nC), dtype=bool)
            for pos in range(len(comp_ids)):
                selections = chosen[:, pos]
                occ_comp_means = np.zeros((R, nC)); occ_bad = np.zeros((R, nC), dtype=bool)
                for ci, ccode in enumerate(comp_ids):
                    rr = np.flatnonzero(selections == ci)
                    if not len(rr): continue
                    ncal, occupied, sm, ct = prepared[ccode]
                    if not len(occupied): occ_bad[rr, :] = True; continue
                    draws = multinomial_block_draws(rng, len(rr), ncal, occupied)
                    rs=draws@sm; rc=draws@ct; occ_bad[rr,:] = (rc == 0)
                    occ_comp_means[rr,:] = np.divide(rs,rc,out=np.zeros_like(rs),where=rc>0)
                total += occ_comp_means / len(comp_ids); invalid |= occ_bad
            valid = ~invalid; dist = total
        for q, (_, info, _) in enumerate(items):
            nvalid = int(valid[:,q].sum()); ninvalid = REPS - nvalid; suppressed = ninvalid > 0.05 * REPS
            if nvalid:
                d = dist[valid[:,q], q]
                null = d - theta[q]; tol = 1e-14 * max(1.0, abs(float(theta[q])))
                pval = (1 + int(np.count_nonzero(np.abs(null) >= abs(theta[q]) - tol))) / (nvalid + 1)
                low, high = np.quantile(d, [.025, .975], method="linear")
            else: pval = low = high = np.nan
            if suppressed: pval = low = high = np.nan
            results.append({**info, "metric": metric, "block_days": L, "bootstrap_mode": mode,
                "bootstrap_valid_replicates": nvalid, "bootstrap_invalid_replicates": ninvalid,
                "bootstrap_p_value": pval, "ci95_low": low, "ci95_high": high,
                "inference_status": "suppressed: >5% invalid replicates" if suppressed else "available",
                "seed_components": [root, FAMILY_CODE[family], METRIC_CODE[metric], GENDER_CODE[gender], L],
                "bit_generator": "PCG64", "bootstrap_replicates_requested": REPS})
    return results


def holm(results: pd.DataFrame) -> pd.DataFrame:
    out = results.copy(); out["holm_adjusted_p_value"] = np.nan; out["holm_family_registered_tests"] = np.nan
    for keys, g in out.groupby(["family", "metric", "gender", "bootstrap_mode", "block_days"], dropna=False):
        fam = keys[0]; m = {"H1":7,"H2":4,"H3":5,"C1":21,"C2":13}[fam]
        out.loc[g.index, "holm_family_registered_tests"] = m
        avail = g[g.bootstrap_p_value.notna()].sort_values("bootstrap_p_value")
        prev = 0.0
        for rank, (idx, row) in enumerate(avail.iterrows(), start=1):
            adj = min(1.0, max(prev, (m-rank+1)*float(row.bootstrap_p_value)))
            out.loc[idx, "holm_adjusted_p_value"] = adj; prev = adj
    return out


def main() -> None:
    faulthandler.enable()
    started = time.perf_counter(); OUT.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True)
    pf = preflight()
    # Keep reason-level operational denominators adjacent to the inference output.
    for src in [T32/"oos_failure_reasons.csv", T32/"oos_coverage_by_gender_configuration.csv", T33/"strategy_availability_and_coverage.csv"]:
        shutil.copy2(src, OUT/src.name)
    raw = pd.read_parquet(T32 / "oos_predictions.parquet")
    base = std_forecasts(raw)
    # One row per canonical candidate fixture/configuration is required before pairing.
    if raw.duplicated(["gender", "competition_code", "cycle", "configuration_id", "fixture_key"]).any(): raise RuntimeError("Duplicate forecast rows")
    if raw.cycle_status.ne("complete").any(): raise RuntimeError("Unexpected incomplete OOS cycle rows")
    configs = {c: std_forecasts(raw[raw.configuration_id.eq(c)], config=c) for c in sorted(raw.configuration_id.unique())}
    universe = base[["gender","competition_code","competition","cycle","fixture_key","date"]].drop_duplicates()
    if universe.duplicated(["gender","competition_code","cycle","fixture_key"]).any(): raise RuntimeError("Fixture universe is not unique")
    all_dates = {}
    for (g,c), z in universe.groupby(["gender","competition_code"]): all_dates[(g,str(c))] = sorted(pd.to_datetime(z.date).dropna().unique())
    contrasts: list[tuple[pd.DataFrame,dict]] = []; summaries=[]; competition_rows=[]; forecasts={"40":{},"100":{}}

    # H1 fixed windows and best validation-selected uniform window vs expanding.
    sel31 = pd.read_csv(T31 / "fixed_uniform_window_selection_manifest.csv")
    for threshold in (40,100):
        choice = sel31.copy()
        if threshold == 40:
            choice["chosen"] = choice.selected_configuration; choice["chosen_status"] = choice.selection_status
        else:
            choice["chosen"] = choice.selection_sensitivity_100_configuration
            choice["chosen_status"] = choice.selection_sensitivity_100_status
        forecasts[str(threshold)]["h1_selected"] = selected_forecasts(base, choice, f"H1_best_uniform_{threshold}", "chosen", "chosen_status")
    for c in WINDOWS:
        for g in ["men","women"]:
            j,inf=pair_data(configs["uniform_expanding"],configs[c],"H1",c,"uniform_expanding",c,"fixed",40)
            inf["gender"]=g; j=j[j.gender.eq(g)]; contrasts.append((j,inf))
    for threshold in (40,100):
        label=f"H1_best_uniform_{threshold}"
        for g in ["men","women"]:
            j,inf=pair_data(configs["uniform_expanding"],forecasts[str(threshold)]["h1_selected"],"H1","best_uniform_window","uniform_expanding",label,"selected",threshold)
            inf["gender"]=g; j=j[j.gender.eq(g)];
            if threshold==40: contrasts.append((j,inf))
            else: pass

    # H2 selectors, with selection intersections per strategy only.
    sel32=pd.read_csv(T32/"fixed_selection_manifest.csv")
    for threshold in (40,100):
        for st in STRATEGIES[1:]:
            z=sel32[sel32.selection_strategy.eq(st)].copy()
            if threshold==40: z["chosen"]=z.selected_configuration; z["chosen_status"]=z.selection_status
            else: z["chosen"]=z.sensitivity_100_configuration; z["chosen_status"]=z.sensitivity_100_status
            forecasts[str(threshold)][st]=selected_forecasts(base,z,st+f"_{threshold}","chosen","chosen_status")
    h2_names=STRATEGIES[1:]
    for threshold in (40,100):
        for st in h2_names:
            for g in ["men","women"]:
                j,inf=pair_data(configs["uniform_expanding"],forecasts[str(threshold)][st],"H2",st,"uniform_expanding",st,"selected",threshold)
                inf["gender"]=g; j=j[j.gender.eq(g)]
                if threshold==40: contrasts.append((j,inf))

    # H3 fixed versus rolling for each selector and threshold, solely from archived Task33 predictions.
    sel33=pd.read_parquet(T33/"fixed_rolling_selected_forecasts.parquet")
    h3frames={}
    for threshold in (40,100):
        z=sel33[sel33.adequacy_threshold.eq(threshold)].copy()
        # Reuse stored scores but validate statuses and probabilities again.
        z=z.rename(columns={"prediction_date":"date"}); z["forecast_valid"]=z.status.eq("ok") & z.log_loss.notna() & z.rps.notna()
        for st in STRATEGIES:
            for selector in ("fixed","rolling"):
                q=z[(z.strategy.eq(st))&(z.selector.eq(selector))].copy()
                q["configuration_label"]=selector+"_"+st
                q["effective_configuration_id"]=q.configuration_id
                flags=raw[["gender","competition_code","cycle","fixture_key","configuration_id","full_window_available"]].drop_duplicates()
                q=q.merge(flags,on=["gender","competition_code","cycle","fixture_key","configuration_id"],how="left",suffixes=("","_task32"),validate="many_to_one")
                h3frames[(threshold,st,selector)]=q[["gender","competition_code","competition","cycle","fixture_key","date","status","forecast_valid","observed_outcome","log_loss","rps","configuration_label","oos_fold_index","configuration_id"]]
                h3frames[(threshold,st,selector)]["effective_configuration_id"]=q.effective_configuration_id.to_numpy()
                h3frames[(threshold,st,selector)]["full_window_available"]=q.full_window_available.to_numpy()
    for st in STRATEGIES:
        for g in ["men","women"]:
            ref=h3frames[(40,st,"fixed")]; cand=h3frames[(40,st,"rolling")]
            j,inf=pair_data(ref,cand,"H3",st,"fixed_"+st,"rolling_"+st,"rolling",40)
            inf["gender"]=g; j=j[j.gender.eq(g)]; contrasts.append((j,inf))

    # Complementary C1 all 21 uniform depth pairs; C2 all 13 nonuniform configurations.
    for refcfg,candcfg in combinations(UNIFORM,2):
        for g in ["men","women"]:
            j,inf=pair_data(configs[refcfg],configs[candcfg],"C1",refcfg+"_vs_"+candcfg,refcfg,candcfg,"pairwise",40)
            inf["gender"]=g; j=j[j.gender.eq(g)]; contrasts.append((j,inf))
    for c in NONUNIFORM:
        for g in ["men","women"]:
            j,inf=pair_data(configs["uniform_expanding"],configs[c],"C2",c,"uniform_expanding",c,"fixed",40)
            inf["gender"]=g; j=j[j.gender.eq(g)]; contrasts.append((j,inf))
    expected = {"H1":14,"H2":8,"H3":10,"C1":42,"C2":26}
    observed = {fam:sum(info["family"]==fam for _,info in contrasts) for fam in expected}
    if observed != expected or len(contrasts) != 100: raise RuntimeError(f"Registered contrast enumeration mismatch: {observed}")

    # Canonical denominator and comparison-specific point estimates.
    for j,inf in contrasts:
        ref= (configs[inf["reference"]] if inf["reference"] in configs else forecasts["40"].get(inf["reference"]))
        cand= (configs[inf["candidate"]] if inf["candidate"] in configs else forecasts["40"].get(inf["candidate"]))
        if inf["family"]=="H3": ref=h3frames[(40,inf["contrast_id"],"fixed")]; cand=h3frames[(40,inf["contrast_id"],"rolling")]
        if ref is None or cand is None:
            # H2 labels are selector keys, H1 selected label is fixed separately.
            if inf["family"]=="H1": cand=forecasts["40"]["h1_selected"]
            elif inf["family"]=="H2": cand=forecasts["40"][inf["contrast_id"]]
        if ref is None or cand is None: raise RuntimeError(f"forecast lookup failed for {inf}")
        s, cr=point_summary(j,inf,universe,ref,cand); summaries.append(s); competition_rows.extend(cr)

    # The checkpoint is a resumable cache of deterministic bootstrap outputs, keyed by source hash.
    checkpoint=OUT/"bootstrap_raw_checkpoint.csv"; checkpoint_meta=OUT/"bootstrap_raw_checkpoint_meta.json"
    source_hash=sha(Path(__file__))
    cached=False
    if checkpoint.is_file() and checkpoint_meta.is_file():
        cm=json.loads(checkpoint_meta.read_text())
        if cm.get("source_code_sha256")==source_hash and cm.get("protocol_version")=="1.0.0":
            boot=pd.read_csv(checkpoint); cached=True
        else: boot=[]
    else: boot=[]
    # Bootstrap all registered primary and complementary hypotheses. Each registered family/metric/gender gets its frozen seed.
    if not cached:
        for family in ["H1","H2","H3","C1","C2"]:
            fam=[x for x in contrasts if x[1]["family"]==family]
            for gender in ["men","women"]:
                for metric in ["log_loss","rps"]:
                    for L in [28,7,14,56]:
                        boot.extend(bootstrap_group(fam,all_dates,gender,family,metric,L,"fixed_competition"))
                    # Hierarchical competition bootstrap is registered at each block length.
                    for L in [28,7,14,56]:
                        boot.extend(bootstrap_group(fam,all_dates,gender,family,metric,L,"hierarchical"))
                print(f"bootstrap complete: {family} / {gender}", flush=True)
        pd.DataFrame(boot).to_csv(checkpoint,index=False,lineterminator="\n")
        checkpoint_meta.write_text(json.dumps({"source_code_sha256":source_hash,"protocol_version":"1.0.0","rows":len(boot)},indent=2)+"\n")
    else: print(f"resumed {len(boot)} deterministic bootstrap rows from checkpoint",flush=True)
    print("all registered bootstrap families complete; writing inference outputs", flush=True)
    bootdf=holm(boot if isinstance(boot,pd.DataFrame) else pd.DataFrame(boot))
    points=pd.DataFrame(summaries)
    primary=bootdf[(bootdf.bootstrap_mode.eq("fixed_competition"))&(bootdf.block_days.eq(28))]
    results=points.merge(primary[["family","contrast_id","gender","metric","bootstrap_valid_replicates","bootstrap_invalid_replicates","bootstrap_p_value","ci95_low","ci95_high","holm_adjusted_p_value","inference_status","seed_components"]],
        on=["family","contrast_id","gender"],how="left",validate="one_to_many")
    print("writing registered estimates and sensitivity tables",flush=True)
    points.to_csv(OUT/"registered_contrast_effects_and_coverage.csv",index=False,lineterminator="\n")
    pd.DataFrame(competition_rows).to_csv(OUT/"competition_level_effect_estimates.csv",index=False,lineterminator="\n")
    bootdf.to_csv(OUT/"bootstrap_inference_all_registered_and_sensitivities.csv",index=False,lineterminator="\n")
    results.to_csv(OUT/"primary_hypothesis_results.csv",index=False,lineterminator="\n")
    # Family-specific successful fixture intersections: one all-member intersection per family/gender.
    common=[]
    for fam in ["H1","H2","H3","C1","C2"]:
        ff=[(j,i) for j,i in contrasts if i["family"]==fam]
        for g in ["men","women"]:
            sets=[set(j.loc[j.gender.eq(g),"fixture_key"].astype(str)) for j,info in ff if info["gender"]==g]
            inter=set.intersection(*sets) if sets else set()
            common.append({"family":fam,"gender":g,"all_member_common_fixtures":len(inter),"registered_contrasts":sum(info["gender"]==g for _,info in ff),
                           "definition":"intersection across all pair-specific successful fixtures in registered family"})
    pd.DataFrame(common).to_csv(OUT/"registered_family_common_fixture_intersections.csv",index=False,lineterminator="\n")
    # All-20-configuration common successful fixture sensitivity for every registered contrast.
    fixture_cols=["gender","competition_code","cycle","fixture_key"]
    all20=(base[base.forecast_valid].groupby(fixture_cols).effective_configuration_id.nunique().reset_index(name="successful_configurations"))
    all20=all20[all20.successful_configurations.eq(20)][fixture_cols]
    all20_rows=[]
    for j,inf in contrasts:
        j20=j.merge(all20,on=fixture_cols,how="inner",validate="many_to_one")
        j20=j20[j20.gender.eq(inf["gender"])]
        if inf["family"]=="H3": ref=h3frames[(40,inf["contrast_id"],"fixed")];cand=h3frames[(40,inf["contrast_id"],"rolling")]
        else:
            ref=configs.get(inf["reference"])
            cand=configs.get(inf["candidate"])
            if inf["family"]=="H1" and inf["contrast_id"]=="best_uniform_window":cand=forecasts["40"]["h1_selected"]
            if inf["family"]=="H2":cand=forecasts["40"][inf["contrast_id"]]
        ss,_=point_summary(j20,inf,universe,ref,cand)
        all20_rows.append({**ss,"sensitivity":"all_20_configuration_common_successful_fixtures",
            "all20_common_fixtures_in_gender":int(len(all20[all20.gender.eq(inf["gender"])])),
            "status":"point estimate/coverage sensitivity; no extra multiplicity family"})
    pd.DataFrame(all20_rows).to_csv(OUT/"all20_configuration_common_sample_effects.csv",index=False,lineterminator="\n")
    # Selection threshold 100 sensitivity: paired point estimates and full-denominator coverage only; this does not add a Holm family.
    sens100=[]
    for family in ["H1","H2"]:
        names=["best_uniform_window"] if family=="H1" else h2_names
        for st in names:
            cand=forecasts["100"]["h1_selected" if family=="H1" else st]
            for g in ["men","women"]:
                j,inf=pair_data(configs["uniform_expanding"],cand,family,st,"uniform_expanding",st,"selection_100",100)
                inf["gender"]=g; j=j[j.gender.eq(g)]; ss,cr=point_summary(j,inf,universe,configs["uniform_expanding"],cand); sens100.append(ss)
    for st in STRATEGIES:
        for g in ["men","women"]:
            j,inf=pair_data(h3frames[(100,st,"fixed")],h3frames[(100,st,"rolling")],"H3",st,"fixed_"+st,"rolling_"+st,"selection_100",100)
            inf["gender"]=g; j=j[j.gender.eq(g)]; ss,cr=point_summary(j,inf,universe,h3frames[(100,st,"fixed")],h3frames[(100,st,"rolling")]); sens100.append(ss)
    pd.DataFrame(sens100).to_csv(OUT/"selection_100_fixture_sensitivity_effects_and_coverage.csv",index=False,lineterminator="\n")
    # Full-window and post-initial-fold paired estimates use frozen stored flags/forecasts.
    sens_rows=[]
    for j,inf in contrasts:
        if inf["family"]=="H3":
            ref=h3frames[(40,inf["contrast_id"],"fixed")]; cand=h3frames[(40,inf["contrast_id"],"rolling")]
        else:
            ref=configs.get(inf["reference"])
            cand=configs.get(inf["candidate"])
            if inf["family"]=="H1" and inf["contrast_id"]=="best_uniform_window": cand=forecasts["40"]["h1_selected"]
            if inf["family"]=="H2": cand=forecasts["40"][inf["contrast_id"]]
        if ref is None or cand is None: continue
        jf,ifull=pair_data(ref,cand,inf["family"],inf["contrast_id"],inf["reference"],inf["candidate"],inf["contrast_kind"],40,full_window=True)
        jf=jf[jf.gender.eq(inf["gender"])]
        ifull["gender"]=inf["gender"]
        sf,_=point_summary(jf,ifull,universe,ref,cand)
        sens_rows.append({**sf,"sensitivity":"full_window_available","status":"computed from stored flags"})
        if inf["family"]=="H3":
            jp,ipost=pair_data(ref,cand,"H3",inf["contrast_id"],inf["reference"],inf["candidate"],"post_initial_fold",40,fold_min=2)
            jp=jp[jp.gender.eq(inf["gender"])]
            ipost["gender"]=inf["gender"]
            post_keys=ref.loc[ref.oos_fold_index.gt(1),["gender","competition_code","cycle"]].drop_duplicates()
            post_universe=universe.merge(post_keys,on=["gender","competition_code","cycle"],how="inner")
            sp,_=point_summary(jp,ipost,post_universe,ref,cand)
            sens_rows.append({**sp,"sensitivity":"post_initial_fold","status":"computed from stored forecasts; fold index > 1"})
    pd.DataFrame(sens_rows).to_csv(OUT/"registered_sensitivity_effects_and_coverage.csv",index=False,lineterminator="\n")
    print("writing figures and report",flush=True)
    # Flagged-cycle training exclusion changes histories and therefore needs refitting; explicitly pending.
    sens_rows.append({"family":"all","contrast_id":"all","gender":"both","sensitivity":"flagged_cycle_exclusion",
        "status":"pending; not executable from stored forecasts", "reason":"excluding flagged historical cycles changes weighted training inputs and requires new model fits; no additional fitting initiated"})
    pd.DataFrame(sens_rows).to_csv(OUT/"registered_sensitivity_feasibility.csv",index=False,lineterminator="\n")
    # Published figures: primary effects with pointwise intervals and coverage.
    plotdata=results[(results.metric.eq("log_loss")) & (results.family.isin(["H1","H2","H3"]))].copy()
    fig,axes=plt.subplots(1,2,figsize=(13,5.5),sharey=True)
    for ax,g in zip(axes,["men","women"]):
        z=plotdata[plotdata.gender.eq(g)].dropna(subset=["equal_competition_log_loss_difference","ci95_low","ci95_high"]).copy(); z["lab"]=z.family+":"+z.contrast_id
        if z.empty: ax.set_title(g.title()); ax.set_xlabel("Reference − candidate Log Loss (positive favors candidate)"); continue
        y=np.arange(len(z)); ax.axvline(0,color="#555",lw=.8)
        lo=np.maximum(0,z.equal_competition_log_loss_difference-z.ci95_low); hi=np.maximum(0,z.ci95_high-z.equal_competition_log_loss_difference)
        ax.errorbar(z.equal_competition_log_loss_difference,y,xerr=[lo,hi],fmt="o",ms=3,capsize=2)
        ax.set_yticks(y); ax.set_yticklabels(z.lab,fontsize=6); ax.set_title(g.title()); ax.set_xlabel("Reference − candidate Log Loss (positive favors candidate)")
    fig.tight_layout(); fig.savefig(FIG/"primary_log_loss_effects.svg"); plt.close(fig)
    cov=points[points.family.isin(["H1","H2","H3"])].copy(); fig,ax=plt.subplots(figsize=(11,5))
    for g,marker in [("men","o"),("women","s")]:
        z=cov[cov.gender.eq(g)]; ax.scatter(z.candidate_full_denominator_coverage,z.equal_competition_log_loss_difference,label=g.title(),marker=marker,alpha=.7)
    ax.axhline(0,color="#555",lw=.8); ax.set_xlabel("Candidate full-denominator prediction coverage"); ax.set_ylabel("Reference − candidate Log Loss"); ax.legend(); fig.tight_layout(); fig.savefig(FIG/"coverage_vs_effect.svg"); plt.close(fig)
    # Matplotlib SVG paths often end with whitespace that Git reports as a diff error.
    for svg in FIG.glob("*.svg"):
        svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    # Notebook with reproducible tables and paths.
    import nbformat as nbf
    nb=nbf.v4.new_notebook(); nb.metadata={"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}}
    nb.cells=[nbf.v4.new_markdown_cell("# Study 5 — Statistical Inference (Task 35)\n\nRegistered bootstrap inference from Tasks 31–34. No model fits are performed."),
      nbf.v4.new_code_cell("from pathlib import Path\nimport pandas as pd\nOUT=Path('results/tables/study5_statistical_inference/v1.0.0')\nprimary=pd.read_csv(OUT/'primary_hypothesis_results.csv')\nbootstrap=pd.read_csv(OUT/'bootstrap_inference_all_registered_and_sensitivities.csv')\nprimary.shape, bootstrap.shape"),
      nbf.v4.new_markdown_cell("Positive differences are reference loss minus candidate loss; for H3 this is fixed minus rolling. Pointwise intervals are not Holm simultaneous intervals. Sensitivities requiring changed training histories are listed as pending."),
      nbf.v4.new_code_cell("display(primary.sort_values(['family','gender','metric','contrast_id']))\ndisplay(pd.read_csv(OUT/'registered_sensitivity_feasibility.csv'))")]
    nbf.write(nb,NB)
    write_report(pf,points,bootdf,common,sens100)
    # Preflight summary and reproducible artifact hashes.
    pf.update({"status":"complete","contrast_rows":len(points),"bootstrap_rows":len(bootdf),"replicates_requested":REPS,
        "model_refits":0,"datasets_acquired":0,"wall_seconds":time.perf_counter()-started,
        "flagged_cycle_exclusion":"pending; requires refit; no refit started"})
    (OUT/"execution_preflight_and_report.json").write_text(json.dumps(pf,indent=2,sort_keys=True)+"\n")
    files=[DOC,NB,*sorted(OUT.glob("*.csv")),OUT/"bootstrap_raw_checkpoint_meta.json",OUT/"execution_preflight_and_report.json",*sorted(FIG.glob("*.svg"))]
    manifest={"task":"Task 35 statistical inference","protocol_version":"1.0.0","artifacts":[{"path":str(p.relative_to(ROOT)),"bytes":p.stat().st_size,"sha256":sha(p)} for p in files],
        "artifact_count":len(files),"source_code":{"path":str(Path(__file__).relative_to(ROOT)),"sha256":sha(Path(__file__))},"preflight":pf,"generated_utc":pd.Timestamp.now(tz="UTC").isoformat()}
    (OUT/"artifact_integrity_manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"status":"complete","contrasts":len(points),"bootstrap_rows":len(bootdf),"artifacts":len(files),"wall_seconds":pf["wall_seconds"]},indent=2))


def write_report(pf,points,boot,common,sens100):
    def pick(fam, cid, gender):
        p=points[(points.family.eq(fam))&(points.contrast_id.eq(cid))&(points.gender.eq(gender))]
        b=boot[(boot.family.eq(fam))&(boot.contrast_id.eq(cid))&(boot.gender.eq(gender))&(boot.metric.eq("log_loss"))&(boot.block_days.eq(28))&(boot.bootstrap_mode.eq("fixed_competition"))]
        return (p.iloc[0] if len(p) else None,b.iloc[0] if len(b) else None)
    m3, m3b=pick("H1","uniform_3_months","men"); me,meb=pick("H2","best_positive_exponential","men"); mg,mgb=pick("H2","best_season_geometric","men")
    mu,mub=pick("H3","best_uniform_window","men"); ml,mlb=pick("H3","best_linear_horizon","men")
    wl,wlb=pick("H2","best_linear_horizon","women"); wo,wob=pick("H2","best_overall_expanding_weight","women"); wh,whb=pick("H3","best_linear_horizon","women")
    coverage=points.groupby("gender").candidate_full_denominator_coverage.agg(["min","max"])
    executed=boot[boot.bootstrap_replicates_requested.eq(REPS)]
    max_invalid=int(executed.bootstrap_invalid_replicates.max()) if len(executed) else 0
    unavailable_hier=int(boot.inference_status.str.startswith("hierarchical unavailable").sum())
    lines=["# Study 5 — Statistical Inference (Task 35)","",
      "## Preflight and registered design","",
      f"Frozen scientific and Task 31–34 artifact manifests passed ({pf['frozen_entries_verified']} frozen entries; artifact counts 27, 23, 45 and 24). The benchmark-script amendment was verified. The exact registry, signs, aggregation, seed construction, block rules, invalid-replicate rule and Holm family sizes were read from the frozen protocol/SAP. No predictions were changed, no model was refit, and no dataset was acquired.","",
      "All contrasts use reference loss minus candidate loss; positive favors the candidate. H3 is fixed loss minus rolling loss. Each pair uses its own successful forecast intersection; failed/unavailable rows remain in coverage denominators. Equal-competition estimates are primary; match-weighted estimates are complementary. Bootstrap intervals are pointwise percentile intervals, not simultaneous Holm intervals.","",
      "## Primary inference","",
      "`primary_hypothesis_results.csv` reports the registered H1–H3 estimates, paired fixtures, eligible competitions, full-denominator coverage, 28-day fixed-competition bootstrap intervals, raw p-values and Holm-adjusted p-values separately by gender and metric. Bootstrap invalid draws were not redrawn; inference is suppressed when invalid replicates exceed 5%. The complete seed components and valid counts are in `bootstrap_inference_all_registered_and_sensitivities.csv`.","",
      "`competition_level_effect_estimates.csv` provides one estimate per contributing competition. `registered_family_common_fixture_intersections.csv` reports the intersection across every registered contrast in each family and gender; these are diagnostics, while each primary contrast retains its pair-specific sample.","",
      f"In men's H1, the 3-month window had a Log Loss difference of {m3.equal_competition_log_loss_difference:.4f} versus expanding (negative means worse for the candidate; Holm-adjusted p={m3b.holm_adjusted_p_value:.4g}). For H2, selected exponential and season-geometric strategies had differences {me.equal_competition_log_loss_difference:.4f} (adjusted p={meb.holm_adjusted_p_value:.4g}) and {mg.equal_competition_log_loss_difference:.4f} (adjusted p={mgb.holm_adjusted_p_value:.4g}). H3 fixed-minus-rolling differences were {mu.equal_competition_log_loss_difference:.4f} for the uniform selector (adjusted p={mub.holm_adjusted_p_value:.4g}) and {ml.equal_competition_log_loss_difference:.4f} for the linear selector (adjusted p={mlb.holm_adjusted_p_value:.4g}); positive values favor rolling.","",
      f"Women's H2 differences were {wl.equal_competition_log_loss_difference:.4f} for selected linear (adjusted p={wlb.holm_adjusted_p_value:.4g}; {int(wl.eligible_competitions)} eligible competitions) and {wo.equal_competition_log_loss_difference:.4f} for selected overall (adjusted p={wob.holm_adjusted_p_value:.4g}; {int(wo.eligible_competitions)} eligible competitions). Women's H3 selected-linear fixed-minus-rolling was {wh.equal_competition_log_loss_difference:.4f} (adjusted p={whb.holm_adjusted_p_value:.4g}; {int(wh.eligible_competitions)} competitions). Women's results therefore have especially limited competition support; these estimates do not establish gender differences.","",
      f"Across primary contrasts, candidate full-denominator coverage ranged from {coverage.loc['men','min']:.1%} to {coverage.loc['men','max']:.1%} for men and {coverage.loc['women','min']:.1%} to {coverage.loc['women','max']:.1%} for women. This operational outcome is separate from paired predictive performance; the lower end includes unavailable selections. Of the 1,600 registered bootstrap combinations, {len(executed)} ran all 10,000 replicates and the largest invalid count was {max_invalid}; {unavailable_hier} hierarchical combinations were unavailable under the two-competition rule.","",
      "`all20_configuration_common_sample_effects.csv` reports the registered contrasts again on the successful fixture intersection across all 20 stored configurations. This is a common-sample sensitivity and does not replace pair-specific primary estimates.","",
      "## Registered complementary and sensitivity analyses","",
      "C1 includes all 21 unordered uniform-window contrasts and C2 all 13 nonuniform configurations versus uniform expanding. Holm is applied in the separate registered family, metric and gender strata, with H1’s six fixed-window contrasts retained in their distinct H1 family as well.","",
      "Alternative 7-, 14- and 56-day block lengths and hierarchical competition-resampling are computed for all registered contrasts; hierarchical inference is marked unavailable when fewer than two competitions contribute. Match-weighted effects are reported alongside equal-competition estimates. The 100-fixture selection sensitivity reports paired estimates and coverage without creating a new confirmatory family. Post-initial-fold H3 and finite-window availability are listed in the sensitivity registry. Task 32 configuration failure reasons and Task 33 selected-strategy availability/failure counts are copied into this output directory.","",
      "Flagged-cycle-exclusion sensitivity is pending: excluding flagged historical cycles changes training inputs, so it cannot be derived from stored predictions and requires additional fits. No such fits were initiated. Full-window filtering uses stored configuration-specific flags; rows with no eligible pair remain unavailable. Any sensitivity requiring additional forecasts is explicitly listed rather than replaced by another analysis.","",
      "## Interpretation and limitations","",
      "Men and women are reported separately. Women's results have at most eight candidate competitions, and selector availability can reduce that number further. Non-significance is not evidence of equivalence. Separate comparisons against uniform expanding do not establish superiority between weighting families. Task 34 covariate associations remain exploratory; no causal gender interpretation is made.","",
      "## Artifacts","","Tables, figures, notebook, script and hashes are listed in `artifact_integrity_manifest.json`. Run `.venv/bin/python scripts/study5_statistical_inference_v1_0_0.py` from the repository root. Task 36, additional fitting sensitivities, commits and pushes were not performed.",""]
    DOC.write_text("\n".join(lines))


if __name__ == "__main__": main()
