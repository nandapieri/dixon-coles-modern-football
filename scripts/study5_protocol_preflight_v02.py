"""Build Study 5 v0.2 pre-fit coverage/fingerprint matrices; never fits a model."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.study5_short_window_audit import load_fixtures

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/tables/study5_research_protocol/v0.2"
OUT.mkdir(parents=True, exist_ok=True)
WINDOWS = (3, 6, 12, 18, 24, 36, None)
EXPS = (0.0009, 0.0018, 0.0036, 0.005, 0.007)
LINEAR_DAYS = (180, 365, 730, 1460)
SEASON_GAMMAS = (0.25, 0.5, 0.75, 0.9)
CONFIGS = []
for months in WINDOWS:
    label = "expanding" if months is None else f"{months}_months"
    CONFIGS.append(dict(configuration_id=f"uniform_{label}", family="uniform",
                        input_window=label, nominal_months="" if months is None else months,
                        parameter="", value="", finite_support_days=""))
for xi in EXPS:
    CONFIGS.append(dict(configuration_id=f"exponential_xi_{xi:g}", family="exponential",
                        input_window="expanding", nominal_months="", parameter="xi_per_day",
                        value=xi, finite_support_days=""))
for t in LINEAR_DAYS:
    CONFIGS.append(dict(configuration_id=f"linear_T_{t}", family="linear_finite_horizon",
                        input_window="expanding", nominal_months="", parameter="T_days",
                        value=t, finite_support_days=t))
for gamma in SEASON_GAMMAS:
    CONFIGS.append(dict(configuration_id=f"season_gamma_{gamma:g}", family="season_geometric",
                        input_window="expanding", nominal_months="", parameter="gamma_per_cycle",
                        value=gamma, finite_support_days=""))
assert len(CONFIGS) == 20 and len({c["configuration_id"] for c in CONFIGS}) == 20

SELECTIONS = {
    "best_uniform_window": [c["configuration_id"] for c in CONFIGS if c["family"] == "uniform"],
    "best_positive_exponential": [c["configuration_id"] for c in CONFIGS if c["family"] == "exponential"],
    "best_linear_horizon": [c["configuration_id"] for c in CONFIGS if c["family"] == "linear_finite_horizon"],
    "best_season_geometric": [c["configuration_id"] for c in CONFIGS if c["family"] == "season_geometric"],
    "best_overall_expanding_weight": [c["configuration_id"] for c in CONFIGS
        if c["configuration_id"] == "uniform_expanding" or c["family"] != "uniform"],
}


def canonical_cycle(value):
    value = str(value).strip()
    if len(value) == 9 and value[4] in "-/":
        return value[:4] + "/" + value[-2:]
    return value.replace("-", "/")


def cycle_year(value):
    value = canonical_cycle(value)
    try:
        return int(value[:4])
    except (ValueError, TypeError):
        return None


def read_csv(path):
    return pd.read_csv(ROOT / path, keep_default_na=False, dtype=str)


def write_csv(name, rows):
    pd.DataFrame(rows).to_csv(OUT / name, index=False, lineterminator="\n")


def sha_bytes(parts):
    h = hashlib.sha256()
    for part in parts:
        h.update(part)
    return h.hexdigest()


def age_support(rows, config, prediction_date, target_cycle_year):
    if rows.empty:
        return rows.assign(_weight=pd.Series(dtype=float))
    age = (prediction_date - rows["date"]).dt.days.to_numpy(dtype=np.int64)
    family = config["family"]
    if family == "uniform":
        months = config["nominal_months"]
        if months == "":
            selected = rows.copy()
        else:
            cutoff = prediction_date - pd.DateOffset(months=int(months))
            selected = rows.loc[rows.date.ge(cutoff)].copy()
        selected["_weight"] = 1.0
        return selected
    if family == "exponential":
        weights = np.exp(-float(config["value"]) * age)
    elif family == "linear_finite_horizon":
        weights = np.maximum(0.0, 1.0 - age / float(config["value"]))
    elif family == "season_geometric":
        years = rows["_cycle_year"].to_numpy(dtype=float)
        if target_cycle_year is None or np.isnan(years).any():
            raise ValueError("Missing cycle year for season-geometric weighting")
        k = target_cycle_year - years.astype(int)
        if (k < 0).any():
            raise ValueError("Training cycle is later than prediction cycle")
        weights = np.power(float(config["value"]), k)
    else:
        raise ValueError(f"Unknown weighting family {family}")
    out = rows.copy()
    out["_weight"] = weights
    # Zero-weight rows are removed before fingerprints, ESS, and model/team support.
    return out.loc[out["_weight"].gt(0)].copy()


def main():
    availability = read_csv("results/tables/study5_historical_availability/competition_availability.csv")
    fixtures = load_fixtures()
    fixtures["date"] = pd.to_datetime(fixtures["date"], errors="raise").dt.normalize()
    fixtures["cycle"] = fixtures["cycle"].map(canonical_cycle)
    fixtures["_cycle_year"] = fixtures["cycle"].map(cycle_year)
    fixtures["home"] = fixtures["home"].astype(str)
    fixtures["away"] = fixtures["away"].astype(str)
    fixtures = fixtures.sort_values(["gender", "code", "date", "match_key"], kind="stable").reset_index(drop=True)
    if fixtures.duplicated(["gender", "code", "match_key"]).any():
        raise ValueError("Candidate fixture keys are not unique within competition")

    comp_map = {}
    for r in availability.to_dict("records"):
        key = (r["gender"], r["competition_code"])
        complete = {canonical_cycle(x) for x in r["complete_cycle_ids"].split(";") if x}
        incomplete = {canonical_cycle(x) for x in r["incomplete_or_unverified_cycle_ids"].split(";") if x}
        comp_map[key] = dict(row=r, complete=complete, incomplete=incomplete)

    role_rows = []
    roles = {}
    for (gender, code, comp), data in fixtures.groupby(["gender", "code", "competition"], sort=True):
        meta = comp_map[(gender, code)]
        cycle_data = []
        for season, g in data.groupby("cycle", sort=False):
            cycle_data.append((g.date.min(), season, len(g), g.date.max()))
        cycle_data.sort(key=lambda x: x[0])
        complete_rank = 0
        for first, season, n, last in cycle_data:
            if season in meta["complete"]:
                complete_rank += 1
                role = "warmup" if complete_rank == 1 else "initial_validation" if complete_rank == 2 else "out_of_sample"
                evidence = "ledger_complete; independent schedule verification not asserted"
            elif season in meta["incomplete"]:
                role = "flagged_training_history_only"
                if code == "WSL" and season == "2020/21":
                    evidence = "genuinely_incomplete_scored_cycle: one awarded 2020/21 WSL fixture has no played regulation score and is excluded"
                else:
                    evidence = "Task 28 combines incomplete/unverified; requires source-level distinction"
            else:
                role = "outside_cycle_ledger"
                evidence = "observed result cycle not classified in Task 28 ledger"
            roles[(gender, code, season)] = role
            role_rows.append(dict(gender=gender, competition_code=code, competition=comp, cycle=season,
                cycle_status="complete" if season in meta["complete"] else "incomplete_or_unverified" if season in meta["incomplete"] else "unclassified",
                completeness_evidence=evidence, proposed_role=role, complete_cycle_rank=complete_rank if season in meta["complete"] else "",
                first_fixture_date=first.date().isoformat(), last_fixture_date=last.date().isoformat(), candidate_result_fixtures=n,
                prior_study_exposure="see prior_study_exposure_matrix.csv"))
    role_df = pd.DataFrame(role_rows)

    # Map exact prior Study 3/4 roles where the frozen config exposes them.
    prior = []
    s3 = json.loads((ROOT / "config/study3_protocol.json").read_text())
    s3_map = {}
    for item in s3.get("sample", []):
        s3_map[item["code"]] = {"development": set(item.get("development", "").split()),
                                 "validation": set(item.get("validation", "").split()),
                                 "test": set(item.get("test", "").split())}
    s4 = json.loads((ROOT / "config/study4_protocol.json").read_text())
    s4_map = {}
    for item in s4["primary_cohort"]:
        # Map by the official candidate competition code found in Task 28 metadata.
        comp_name = item["competition"]
        for (gender, code), record in comp_map.items():
            if gender == "women" and record["row"]["competition"] == comp_name:
                s4_map[code] = {period: {canonical_cycle(x) for x in values}
                                for period, values in item["cycles"].items()}
    for row in role_rows:
        g, code, season = row["gender"], row["competition_code"], row["cycle"]
        exposure = []
        if g == "women" and code in s4_map:
            for period, values in s4_map[code].items():
                if season in values: exposure.append(f"Study 4 {period}")
            exposure.append("Study 4 cohort; other cycle-level profile/evaluation analyses also exist")
        elif g == "men" and code in s3_map:
            for period, values in s3_map[code].items():
                if season in {canonical_cycle(x) for x in values}: exposure.append(f"Study 3 {period}")
        elif g == "men" and code in set(s3.get("european_reference", [])):
            exposure.append("Studies 1–3 European reference; exact prior forecast partition not asserted")
        if g == "men": exposure.append("competition-level prior examination in Studies 1–3")
        prior.append(dict(gender=g, competition_code=code, competition=row["competition"], cycle=season,
                          study3_role=";".join(x for x in exposure if x.startswith("Study 3")),
                          study4_role=";".join(x for x in exposure if x.startswith("Study 4")),
                          prior_study_exposure="; ".join(exposure) if exposure else "not mapped by frozen partition; verify prior artifacts",
                          independent_replication_claim="no: some candidate seasons/competitions were previously examined"))
    write_csv("competition_cycle_role_matrix.csv", role_rows)
    write_csv("prior_study_exposure_matrix.csv", prior)

    # Candidate rows and date-level model supports for second-cycle validation and all later OOS folds.
    fingerprint_rows = []
    support_rows = []
    fold_rows = []
    validation_groups = []
    workload = defaultdict(lambda: defaultdict(int))
    fit_fingerprints_by_stage = defaultdict(set)
    selection_config_ids = {name: set(ids) for name, ids in SELECTIONS.items()}

    for (gender, code, competition), comp_data in fixtures.groupby(["gender", "code", "competition"], sort=True):
        comp_data = comp_data.sort_values(["date", "match_key"], kind="stable").reset_index(drop=True)
        archive_start = comp_data.date.min()
        team_values = sorted(set(comp_data.home) | set(comp_data.away))
        team_lookup = {team: i for i, team in enumerate(team_values)}
        comp_data["_home_idx"] = comp_data.home.map(team_lookup).astype(int)
        comp_data["_away_idx"] = comp_data.away.map(team_lookup).astype(int)
        comp_data["_payload"] = [
            ("\x1f".join([str(r.match_key), str(r.home), str(r.away), str(int(r.hg)), str(int(r.ag)), r.date.date().isoformat()])).encode()
            for r in comp_data.itertuples()
        ]
        meta = comp_map[(gender, code)]
        complete_cycles = sorted(meta["complete"], key=lambda s: comp_data.loc[comp_data.cycle.eq(s), "date"].min())
        evaluation_cycles = {s: ("initial_validation" if rank == 1 else "out_of_sample")
                             for rank, s in enumerate(complete_cycles[1:], start=1)}
        cycle_rows = comp_data[comp_data.cycle.isin(evaluation_cycles)].copy()
        cycles_for_oos = [s for s in complete_cycles[2:] if s in set(comp_data.cycle)]
        if len(complete_cycles) < 3:
            raise ValueError(f"Expected a validation cycle and OOS cycle for {gender} {code}")
        # This is the known 144 competition-cycle OOS fold universe, independent of config count.
        for season in complete_cycles[1:]:
            target = comp_data.loc[comp_data.cycle.eq(season)]
            if target.empty:
                continue
            stage = evaluation_cycles[season]
            date_fixtures = target.groupby("date", sort=True)
            for prediction_date, fixtures_today in date_fixtures:
                target_year = cycle_year(season)
                history = comp_data.loc[comp_data.date.lt(prediction_date)].copy()
                histories = {}
                per_date_config = []
                for config in CONFIGS:
                    supported = age_support(history, config, prediction_date, target_year)
                    weights = supported["_weight"].to_numpy(dtype=np.float64)
                    positive = weights > 0
                    # age_support already removes zero weights; guard the invariant explicitly.
                    supported = supported.loc[positive].copy()
                    weights = weights[positive]
                    n_positive = len(supported)
                    if n_positive:
                        ages = np.asarray((prediction_date - supported["date"]).dt.days, dtype=np.int64)
                        min_age, max_age = int(ages.min()), int(ages.max())
                        realized_span = max_age - min_age
                        ess_comp = float(weights.sum() ** 2 / np.square(weights).sum())
                        hidx = supported["_home_idx"].to_numpy(dtype=int)
                        aidx = supported["_away_idx"].to_numpy(dtype=int)
                        total_w = np.bincount(np.concatenate([hidx, aidx]), weights=np.concatenate([weights, weights]), minlength=len(team_values))
                        total_w2 = np.bincount(np.concatenate([hidx, aidx]), weights=np.concatenate([weights**2, weights**2]), minlength=len(team_values))
                        team_ess = np.divide(total_w**2, total_w2, out=np.zeros_like(total_w), where=total_w2 > 0)
                        team_pos_counts = np.bincount(np.concatenate([hidx, aidx]), minlength=len(team_values))
                        team_idx_today = np.unique(np.concatenate([fixtures_today["_home_idx"].to_numpy(), fixtures_today["_away_idx"].to_numpy()]))
                        live_ess = team_ess[team_idx_today]
                        live_counts = team_pos_counts[team_idx_today]
                        live_cold = int((live_counts == 0).sum())
                        payload = b"\n".join(supported["_payload"].to_list())
                        input_fingerprint = sha_bytes([b"study5-positive-input-v02\n", payload])
                        weight_bytes = np.asarray(weights, dtype="<f8").tobytes(order="C")
                        fit_fp = sha_bytes([b"dixon-coles-penaltyblog-1.13.1-v02\n", payload, b"\nweights\n", weight_bytes])
                    else:
                        min_age = max_age = realized_span = ""
                        ess_comp = 0.0
                        live_ess = np.zeros(0)
                        live_counts = np.zeros(0)
                        live_cold = len(np.unique(np.concatenate([fixtures_today["_home_idx"].to_numpy(), fixtures_today["_away_idx"].to_numpy()])))
                        input_fingerprint = fit_fp = ""
                    family = config["family"]
                    if family == "uniform" and config["nominal_months"] != "":
                        lower = prediction_date - pd.DateOffset(months=int(config["nominal_months"]))
                        full_window = bool(archive_start <= lower)
                        full_reason = "archive_left_boundary_covered" if full_window else "archive_starts_inside_nominal_window"
                        nominal = f"{config['nominal_months']} calendar months"
                    elif family == "linear_finite_horizon":
                        lower = prediction_date - pd.Timedelta(days=int(config["value"]))
                        full_window = bool(archive_start <= lower)
                        full_reason = "archive_left_boundary_covered" if full_window else "archive_starts_inside_linear_horizon"
                        nominal = f"{config['value']} days effective weight horizon"
                    else:
                        full_window = "not_applicable_unbounded_support"
                        full_reason = "support has no hard age cutoff"
                        nominal = "expanding archive"
                    info = dict(gender=gender, competition_code=code, competition=competition,
                        prediction_date=prediction_date.date().isoformat(), cycle=season, stage=stage,
                        configuration_id=config["configuration_id"], weight_family=family,
                        nominal_window_length=nominal, input_history_rows=len(history),
                        input_window_rows=n_positive,
                        positive_weight_matches=n_positive, zero_weight_observations_excluded=int(len(history) - n_positive),
                        oldest_positive_match_age_days=max_age, newest_positive_match_age_days=min_age,
                        realized_positive_history_span_days=realized_span,
                        positive_weight_teams=int((team_pos_counts > 0).sum()) if n_positive else 0,
                        prediction_team_count=len(np.unique(np.concatenate([fixtures_today["_home_idx"].to_numpy(), fixtures_today["_away_idx"].to_numpy()]))),
                        prediction_team_cold_starts=live_cold,
                        prediction_team_ess_min=float(live_ess.min()) if len(live_ess) else 0,
                        prediction_team_ess_median=float(np.median(live_ess)) if len(live_ess) else 0,
                        prediction_team_ess_max=float(live_ess.max()) if len(live_ess) else 0,
                        competition_weighted_ess=ess_comp,
                        full_window_available=full_window, full_window_basis=full_reason,
                        positive_input_fingerprint=input_fingerprint, weighted_fit_fingerprint=fit_fp,
                        fit_reuse_group=fit_fp[:16] if fit_fp else "empty_training")
                    fingerprint_rows.append(info)
                    per_date_config.append(info)
                    histories[config["configuration_id"]] = info
                    if stage == "initial_validation":
                        workload[gender]["initial_validation_prediction_rows"] += len(fixtures_today)
                    else:
                        workload[gender]["oos_prediction_rows"] += len(fixtures_today)
                    if n_positive:
                        workload[gender][f"{stage}_fit_requests"] += 1
                        fit_fingerprints_by_stage[(gender, stage)].add(fit_fp)
                    workload[gender][f"{stage}_config_prediction_rows"] += len(fixtures_today)

                for config in CONFIGS:
                    info = histories[config["configuration_id"]]
                    # Pre-fit support is date-level: all fixtures on a date share a training history.
                    # Forecast-level success/intersection is deliberately unknown until future model runs.
                    support_rows.append(dict(gender=gender, competition_code=code, competition=competition,
                        cycle=season, stage=stage, date=prediction_date.date().isoformat(),
                        candidate_fixture_count=len(fixtures_today), configuration_id=config["configuration_id"],
                        weighted_fit_fingerprint=info["weighted_fit_fingerprint"],
                        positive_weight_matches=info["positive_weight_matches"], full_window_available=info["full_window_available"]))

    fpd = pd.DataFrame(fingerprint_rows)
    # Global within-gender fit cache count; the same math fingerprint is reusable across dates/configs.
    fit_summary = []
    for gender in ("men", "women"):
        sub = fpd[fpd.gender.eq(gender)]
        for stage in ("initial_validation", "out_of_sample"):
            part = sub[sub.stage.eq(stage)]
            requests = int(part.weighted_fit_fingerprint.ne("").sum())
            unique = int(part.loc[part.weighted_fit_fingerprint.ne(""), "weighted_fit_fingerprint"].nunique())
            fit_summary.append(dict(gender=gender, stage=stage, prediction_configuration_rows=len(part),
                positive_support_fit_requests=requests, unique_mathematical_fit_fingerprints=unique,
                cache_reuse_opportunities=max(0, requests - unique),
                note="Pre-fit fingerprint count; no convergence or runtime measured."))
        oos = role_df[(role_df.gender.eq(gender)) & (role_df.proposed_role.eq("out_of_sample"))]
        fold_n = len(oos)
        rolling_events = sum(max(0, sum(1 for x in role_rows if x["gender"] == gender and x["competition_code"] == code0 and x["proposed_role"] == "out_of_sample") - 1)
                             for code0 in oos.competition_code.unique())
        fit_summary.append(dict(gender=gender, stage="all_unique", prediction_configuration_rows=len(sub),
            positive_support_fit_requests=int(sub.weighted_fit_fingerprint.ne("").sum()),
            unique_mathematical_fit_fingerprints=int(sub.loc[sub.weighted_fit_fingerprint.ne(""), "weighted_fit_fingerprint"].nunique()),
            cache_reuse_opportunities=int(sub.weighted_fit_fingerprint.ne("").sum() - sub.loc[sub.weighted_fit_fingerprint.ne(""), "weighted_fit_fingerprint"].nunique()),
            note=f"OOS folds={fold_n}; rolling reselection events={rolling_events * 5}; reselection uses stored candidate predictions, zero added model fits if cache is complete."))
    write_csv("training_history_fingerprints.csv", fingerprint_rows)
    write_csv("fixture_configuration_support.csv", support_rows)
    write_csv("computational_workload_estimate.csv", fit_summary)

    # Competition-season/configuration pre-fit fold and validation matrix.
    detail = fpd.groupby(["gender", "competition_code", "competition", "cycle", "stage", "configuration_id"], sort=True)
    grouped_rows = []
    support_df = pd.DataFrame(support_rows)
    support_by_group = {(key if isinstance(key, tuple) else (key,)): part
                        for key, part in support_df.groupby(["gender", "competition_code", "cycle", "stage", "configuration_id"], sort=False)}
    for key, g in detail:
        eligible_fixtures = 0
        fixture_count = 0
        cold_slots = 0
        full_window_dates = 0
        # Support table repeats per config/date; recover fixture counts by date from the fixture support table.
        ss = support_by_group.get((key[0], key[1], key[3], key[4], key[5]), pd.DataFrame())
        fixture_count = int(ss.candidate_fixture_count.sum())
        fixture_counts_by_date = ss.groupby("date").candidate_fixture_count.sum()
        info_by_date = g.set_index("prediction_date")
        common_dates = fixture_counts_by_date.index.intersection(info_by_date.index)
        for d in common_dates:
            nfixtures = int(fixture_counts_by_date.loc[d])
            row = info_by_date.loc[d]
            if int(row.positive_weight_matches) > 0:
                eligible_fixtures += nfixtures
            cold_slots += int(row.prediction_team_cold_starts) * nfixtures / max(1, int(row.prediction_team_count))
            if row.full_window_available is True or row.full_window_available == True:
                full_window_dates += nfixtures
        grouped_rows.append(dict(gender=key[0], competition_code=key[1], competition=key[2], cycle=key[3],stage=key[4],
            configuration_id=key[5],candidate_fixtures=fixture_count,unique_prediction_dates=g.prediction_date.nunique(),
            fixtures_with_positive_training_support=int(eligible_fixtures),fixtures_with_empty_positive_support=fixture_count-int(eligible_fixtures),
            full_window_available_fixture_count=int(full_window_dates),cold_start_team_slots_approx=round(cold_slots,3),
            positive_weight_matches_min=int(g.positive_weight_matches.min()),positive_weight_matches_median=float(g.positive_weight_matches.median()),
            positive_weight_matches_max=int(g.positive_weight_matches.max()),oldest_positive_age_days_median=float(pd.to_numeric(g.oldest_positive_match_age_days,errors="coerce").median()),
            realized_span_days_median=float(pd.to_numeric(g.realized_positive_history_span_days,errors="coerce").median()),
            competition_ess_median=float(g.competition_weighted_ess.median()),
            prediction_team_ess_median=float(g.prediction_team_ess_median.median()),
            zero_weight_rows_excluded=int(pd.to_numeric(g.zero_weight_observations_excluded,errors="coerce").sum())))
    fold_matrix = pd.DataFrame(grouped_rows)
    write_csv("competition_fold_eligibility.csv", grouped_rows)

    # Selection-set-specific validation preflight; actual successful intersections only exist after model fitting.
    val_detail = fold_matrix[fold_matrix.stage.eq("initial_validation")]
    selection_rows = []
    validation_rules = {"min_successful_fixture_count": 100, "min_successful_fraction_of_cycle": 0.80}
    for (gender, code, competition, cycle), group in val_detail.groupby(["gender", "competition_code", "competition", "cycle"], sort=True):
        base = int(group.candidate_fixtures.max())
        for name, ids in SELECTIONS.items():
            cand = fpd[(fpd.gender.eq(gender)) & fpd.competition_code.eq(code) & fpd.cycle.eq(cycle) &
                       fpd.stage.eq("initial_validation") & fpd.configuration_id.isin(ids)]
            all_positive = cand.groupby("prediction_date").positive_weight_matches.apply(
                lambda x: len(x) == len(ids) and bool((x.astype(float) > 0).all()))
            date_counts = (support_df[(support_df.gender.eq(gender)) & support_df.competition_code.eq(code) &
                          support_df.cycle.eq(cycle) & support_df.stage.eq("initial_validation") &
                          support_df.configuration_id.eq(ids[0])].set_index("date").candidate_fixture_count)
            common_support = int(date_counts.reindex(all_positive.index[all_positive]).fillna(0).sum())
            all_full = cand.groupby("prediction_date").full_window_available.apply(
                lambda x: len(x) == len(ids) and all(v is True or v == True for v in x))
            full_common = int(date_counts.reindex(all_full.index[all_full]).fillna(0).sum())
            selection_rows.append(dict(gender=gender,competition_code=code,competition=competition,validation_cycle=cycle,
                selection_strategy=name,candidate_configurations=len(ids),candidate_fixture_denominator=base,
                minimum_successful_fixtures_required=validation_rules["min_successful_fixture_count"],
                minimum_success_fraction_required=validation_rules["min_successful_fraction_of_cycle"],
                prefit_common_nonempty_support_fixtures=common_support,
                full_window_common_fixture_count=full_common,
                fit_success_intersection="unknown until candidate fits; never substitute OOS results",
                prefit_adequacy="possible" if common_support >= validation_rules["min_successful_fixture_count"] and common_support/base >= validation_rules["min_successful_fraction_of_cycle"] else "not demonstrated by pre-fit support",
                unavailable_rule="no winner; keep all candidate forecasts descriptive, do not fall back or use OOS to select"))
    write_csv("validation_selection_preflight.csv", selection_rows)

    # Window/family coverage summary over validation + OOS, separated by gender.
    summary_rows = []
    for (gender, config_id), g in fpd.groupby(["gender", "configuration_id"], sort=True):
        # fixture support counts across stages from matching fingerprint rows/date counts.
        ss = support_df
        ss = ss[(ss.gender.eq(gender)) & ss.configuration_id.eq(config_id)]
        eligible_dates = g[g.positive_weight_matches.astype(int).gt(0)]
        total_fixtures = int(ss.candidate_fixture_count.sum())
        positive_fixtures = 0
        full_fixtures = 0
        zero_team_total = 0
        team_slot_total = 0
        info_lookup = {(r.competition_code, r.prediction_date, r.stage): r for r in g.itertuples(index=False)}
        for d, z in ss.groupby(["competition_code", "date", "stage"], sort=False):
            code, date, stage = d
            info = info_lookup[(code, date, stage)]
            n = int(z.candidate_fixture_count.sum())
            if int(info.positive_weight_matches) > 0: positive_fixtures += n
            if info.full_window_available is True or info.full_window_available == True: full_fixtures += n
            zero_team_total += int(info.prediction_team_cold_starts) * n / max(1,int(info.prediction_team_count))
            team_slot_total += 2*n
        summary_rows.append(dict(gender=gender,configuration_id=config_id,weight_family=g.weight_family.iloc[0],
            candidate_validation_and_oos_fixtures=total_fixtures,fixtures_with_positive_training_support=int(positive_fixtures),
            fixtures_with_empty_positive_support=total_fixtures-int(positive_fixtures),
            full_window_available_fixture_count=int(full_fixtures),full_window_available_pct=round(100*full_fixtures/total_fixtures,3) if total_fixtures else 0,
            positive_weight_matches_median=float(g.positive_weight_matches.median()),positive_weight_matches_q10=float(g.positive_weight_matches.quantile(.10)),
            positive_weight_matches_q90=float(g.positive_weight_matches.quantile(.90)),realized_oldest_age_days_median=float(pd.to_numeric(g.oldest_positive_match_age_days,errors="coerce").median()),
            competition_ess_median=float(g.competition_weighted_ess.median()),prediction_team_ess_median=float(g.prediction_team_ess_median.median()),
            cold_start_team_slot_pct=round(100*zero_team_total/team_slot_total,3) if team_slot_total else 0,
            support_note="all zero-weight observations excluded from positive counts, fingerprints and team eligibility"))
    write_csv("window_coverage_summary.csv", summary_rows)

    # Fixed workload and rolling reselection event matrix.
    reselection_rows = []
    for (gender, code, comp), group in role_df[role_df.proposed_role.eq("out_of_sample")].groupby(["gender", "competition_code", "competition"], sort=True):
        folds = len(group)
        for strategy in SELECTIONS:
            reselection_rows.append(dict(gender=gender,competition_code=code,competition=comp,selection_strategy=strategy,
                fixed_initial_selection_events=1,rolling_reselection_events=max(0,folds-1),candidate_configurations=len(SELECTIONS[strategy]),
                additional_candidate_model_fits_if_all_config_predictions_cached=0,
                selection_prediction_source="stored validation/OOS candidate predictions"))
    write_csv("rolling_reselection_workload.csv", reselection_rows)

    # Config matrix with explicit mathematical definitions and finite support.
    config_rows = []
    for c in CONFIGS:
        if c["family"] == "uniform":
            formula = "w_i=1 on [d-H,d), otherwise excluded; expanding uses all t_i<d"
            support = "hard date window" if c["nominal_months"] != "" else "expanding archive"
        elif c["family"] == "exponential":
            formula = f"w_i=exp(-{c['value']:g}*age_days)"
            support = "expanding archive; positive weights except floating underflow (not expected in audited horizon)"
        elif c["family"] == "linear_finite_horizon":
            formula = f"w_i=max(0,1-age_days/{int(c['value'])})"
            support = f"finite effective support: age_days < {int(c['value'])}; zero-weight rows excluded"
        else:
            formula = f"w_i={c['value']:g}**cycle_age"
            support = "expanding archive; all k>=0 receive positive weight"
        config_rows.append(dict(configuration_id=c["configuration_id"],family=c["family"],input_window=c["input_window"],
            nominal_window_length=c["nominal_months"] or "expanding",parameter=c["parameter"],parameter_value=c["value"],
            formula=formula,effective_support=support,zero_weight_rule="filter before fit fingerprint, team universe, ESS and model constructor",
            reuse_key="positive match content + exact float64 positive weights + Dixon-Coles implementation/version"))
    write_csv("experimental_configuration_matrix.csv", config_rows)
    print(f"wrote v0.2 preflight matrices to {OUT}; no model fitting performed")

if __name__ == "__main__":
    main()
