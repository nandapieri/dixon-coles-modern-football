"""Task 11 date-wise fits and resumable diagnostics, isolated from archived results."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd
from penaltyblog.models.football_probability_grid import create_dixon_coles_grid

from .audit import sha256
from .evaluation import PROBABILITY_COLUMNS, check_probabilities, evaluation_summary, select_decay
from .models import (
    FIT_OPTIONS, MAX_GOALS, REFINED_DECAY_GRID, ModelSpec, check_prediction_history,
    fit_model, match_ids, read_predictions,
)
from .prepare import GOALS, PARTITIONS, chronological
from .scoring_profiles import ORIGINAL

ADDITIONAL = ('ARG', 'SP2', 'I2', 'P1', 'E2', 'N1', 'D2')
COMPETITIONS = ORIGINAL + ADDITIONAL
PHASES = ('development', 'validation', 'test')
CUTOFFS = ('2024-07-01', '2025-07-01', '2026-07-01')
BASE = (ModelSpec('poisson'), ModelSpec('dixon_coles'))
VALIDATION_SPECS = (*BASE, *(ModelSpec('dixon_coles_weighted', xi) for xi in REFINED_DECAY_GRID))
SCORELINES = ((0, 0), (1, 0), (0, 1), (1, 1))
SCORE_COLUMNS = tuple(f'p_{h}_{a}' for h, a in SCORELINES)
RATE_COLUMNS = ('expected_home_goals', 'expected_away_goals')
OFF_COLUMNS = tuple(f'{c}_rho_off' for c in SCORE_COLUMNS)


def load_matches(root):
    frame = pd.read_csv(root / 'data/processed/matches_extended.csv', keep_default_na=False,
                        parse_dates=['date'])
    frame = frame.loc[frame.league.isin(COMPETITIONS) & frame.date.lt(CUTOFFS[-1])].copy()
    if set(frame.league) != set(COMPETITIONS):
        raise ValueError('Missing approved competitions')
    for column in ('home_team', 'away_team'):
        frame[f'source_{column}'] = frame[column]
        alias = frame.league.eq('ARG') & frame[column].eq('Colon Santa FE')
        frame.loc[alias, column] = 'Colon Santa Fe'
    if frame.duplicated(['league', 'date', 'home_team', 'away_team']).any():
        raise ValueError('Duplicate fixture after team identity harmonization')
    return chronological(frame)


def split_matches(matches):
    partitions, rows = {}, []
    for league, group in matches.groupby('league', sort=False):
        date_split = pd.cut(group.date, pd.to_datetime(['2020-07-01', *CUTOFFS]),
                            labels=PHASES, right=False)
        if date_split.isna().any():
            raise ValueError(f'{league}: matches outside the study window')
        partitions[league] = {}
        for phase in PHASES:
            by_date = date_split.eq(phase)
            mask = by_date if league == 'ARG' else group.season.isin(PARTITIONS[f'matches_{phase}'])
            selected = group.loc[mask]
            if selected.empty:
                raise ValueError(f'{league}: empty {phase} split')
            partitions[league][phase] = selected
            rows.append(dict(league=league, phase=phase, n_matches=len(selected),
                             first_date=selected.date.min(), last_date=selected.date.max(),
                             calendar_mismatches=int(mask.ne(by_date).sum()),
                             periods=' | '.join(selected.season.unique())))
        dev, val, test = (partitions[league][phase] for phase in PHASES)
        if len(dev) + len(val) + len(test) != len(group) or not (
                dev.date.max() < val.date.min() and val.date.max() < test.date.min()):
            raise ValueError(f'{league}: inconsistent chronological partitions')
    return partitions, pd.DataFrame(rows)


def score_prediction(model, home, away, diagnostics):
    raw = model.predict(home, away, max_goals=MAX_GOALS, normalize=False)
    grid = np.asarray(raw.grid, dtype=float)
    mass = float(grid.sum())
    if not np.isfinite(grid).all() or (grid < 0).any() or mass <= 0 or mass > 1 + 1e-6:
        raise ValueError('Invalid unnormalized score probability grid')
    distribution = model.predict(home, away, max_goals=MAX_GOALS, normalize=True)
    probs = check_probabilities([distribution.home_draw_away])[0]
    values = dict(zip(PROBABILITY_COLUMNS, probs), raw_grid_mass=mass)
    if diagnostics:
        values.update(zip(SCORE_COLUMNS, (distribution.grid[h, a] for h, a in SCORELINES)))
        rates = (distribution.home_goal_expectation, distribution.away_goal_expectation)
        values.update(zip(RATE_COLUMNS, rates))
        if 'rho' in model.get_params():
            independent = create_dixon_coles_grid(*rates, rho=0, max_goals=MAX_GOALS - 1).grid
            values.update(zip(OFF_COLUMNS, (independent[h, a] for h, a in SCORELINES)))
    return values


def atomic_csv(table, path):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        table.to_csv(temp, index=False, date_format='%Y-%m-%d')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def fit_dates(cache, initial, evaluation, specs, diagnostics=False):
    """Checkpoint each date with its match rows and one fit record per configuration."""
    cache.mkdir(parents=True, exist_ok=True)
    combined = chronological(pd.concat([initial, evaluation], ignore_index=True))
    ids = match_ids(combined).to_numpy()
    predictions, fit_records = [], []
    for day, today in evaluation.groupby('date', sort=True):
        checkpoint = cache / f'{day.date()}.pkl'
        if checkpoint.exists():
            saved = pd.read_pickle(checkpoint)
            predictions.extend(saved['predictions'])
            fit_records.extend(saved['fits'])
            continue
        end = int(combined.date.searchsorted(day, side='left'))
        history = combined.iloc[:end]
        fingerprint = hashlib.sha256('\n'.join(ids[:end]).encode()).hexdigest()
        today_ids = match_ids(today)
        results, fits = [], []
        for spec in specs:
            info = dict(league=today.league.iloc[0], date=day, model=spec.model,
                        configuration=spec.name, decay_xi=spec.decay_xi, n_training=end,
                        training_first_date=history.date.min(), training_last_date=history.date.max(),
                        training_sha256=fingerprint)
            try:
                model = fit_model(history, day, spec)
            except Exception as error:
                status, message = 'fit_failed', f'{type(error).__name__}: {error}'
            else:
                status, message = 'ok', ''
            rho = model.get_params().get('rho', np.nan) if status == 'ok' else np.nan
            fits.append(dict(**info, fit_status=status, fit_error=message, rho=rho))
            for match_id, row in zip(today_ids, today.itertuples(index=False)):
                record = dict(**info, match_id=match_id, season=row.season,
                              source_season=row.source_season, source_file=row.source_file,
                              source_sheet=row.source_sheet, source_row=row.source_row,
                              home_team=row.source_home_team, away_team=row.source_away_team,
                              model_home_team=row.home_team, model_away_team=row.away_team,
                              full_time_home_goals=row.full_time_home_goals,
                              full_time_away_goals=row.full_time_away_goals,
                              observed_outcome=row.full_time_result, status=status,
                              error=message, rho=rho, raw_grid_mass=np.nan,
                              **dict.fromkeys(PROBABILITY_COLUMNS, np.nan))
                if status == 'ok':
                    try:
                        record.update(score_prediction(model, row.home_team, row.away_team, diagnostics))
                    except Exception as error:
                        record.update(status='prediction_failed', error=f'{type(error).__name__}: {error}')
                results.append(record)
        temp = checkpoint.with_suffix('.tmp')
        pd.to_pickle({'predictions': results, 'fits': fits}, temp)
        temp.replace(checkpoint)
        predictions.extend(results)
        fit_records.extend(fits)
    result, fits = pd.DataFrame(predictions), pd.DataFrame(fit_records)
    if not result.training_last_date.lt(result.date).all() or fits.duplicated(['date', 'configuration']).any():
        raise ValueError('Invalid prediction timing or duplicated fits')
    return result, fits


def cache_directory(root, league, phase, initial, evaluation, specs):
    fingerprint = hashlib.sha256()
    for data in (initial, evaluation):
        fingerprint.update(data.to_csv(index=False).encode())
    fingerprint.update(repr((specs, FIT_OPTIONS, MAX_GOALS)).encode())
    for dependency in ('numpy', 'scipy', 'penaltyblog', 'pandas'):
        fingerprint.update(version(dependency).encode())
    for module in ('extended_evaluation.py', 'models.py'):
        fingerprint.update(sha256(Path(__file__).with_name(module)).encode())
    return root / 'data/processed/extended_evaluation_cache' / f'{league}-{phase}-{fingerprint.hexdigest()[:20]}'


def run_job(root, league, phase, split, xi=None):
    if phase == 'validation':
        initial, specs = split['development'], VALIDATION_SPECS
    else:
        initial = pd.concat([split['development'], split['validation']], ignore_index=True)
        specs = (*BASE, ModelSpec('dixon_coles_weighted', xi))
    evaluation = split[phase]
    print(f'{phase} {league}: {evaluation.date.nunique()} dates', flush=True)
    cache = cache_directory(root, league, phase, initial, evaluation, specs)
    predictions, fits = fit_dates(cache, initial, evaluation, specs, diagnostics=phase == 'test')
    print(f'{phase} {league}: complete', flush=True)
    return predictions, fits.assign(phase=phase)


def archived_validation(root):
    folder = root / 'results/tables'
    archive = pd.read_csv(folder / 'multi_league_decay_selection.csv', float_precision='round_trip')
    predictions = read_predictions(root / 'data/processed/multi_league_validation_predictions.csv')
    return archive, predictions


def run_fits(root, workers=4):
    root = Path(root).resolve()
    split, split_table = split_matches(load_matches(root))
    outputs = root / 'results/tables/extended_evaluation'
    outputs.mkdir(parents=True, exist_ok=True)
    atomic_csv(split_table, outputs / 'data_split_summary.csv')
    original_decay, original_val = archived_validation(root)
    frozen = original_decay.loc[original_decay.selected].set_index('league').decay_xi.to_dict()
    manifest = json.loads((root / 'data/processed/multi_league_manifest.json').read_text())
    if frozen != manifest['selected_xi'] or manifest['selection_partition'] != 'validation_2024_25':
        raise ValueError('Archived validation selections do not match frozen configurations')
    selections = [original_decay.assign(origin='archived')]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = {league: pool.submit(run_job, root, league, 'validation', split[league])
                for league in ADDITIONAL}
        validation = {}
        for league, job in jobs.items():
            validation[league] = job.result()
            metrics, _ = evaluation_summary(validation[league][0])
            xi, selected = select_decay(metrics)
            frozen[league] = xi
            selections.append(selected.assign(league=league, origin='extended',
                                               upper_boundary=selected.decay_xi.eq(max(REFINED_DECAY_GRID))))
        candidates = pd.concat(selections, ignore_index=True)
        candidates['half_life_days'] = np.log(2) / candidates.decay_xi
        candidates['prediction_coverage_pct'] = 100 * candidates.n_predicted / candidates.n_expected
        atomic_csv(candidates, outputs / 'validation_decay_results.csv')
        atomic_csv(candidates.loc[candidates.selected], outputs / 'selected_decay_parameters.csv')
        # All choices are frozen and written before any test fit is dispatched.
        jobs = {league: pool.submit(run_job, root, league, 'test', split[league], frozen[league])
                for league in COMPETITIONS}
        test = {league: job.result() for league, job in jobs.items()}
    return split, validation, test, original_val
