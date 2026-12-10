"""Recover missing validation diagnostics using only frozen Task 11 fits."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluation import PROBABILITY_COLUMNS
from .extended_evaluation import BASE, COMPETITIONS, fit_dates, load_matches, split_matches
from .models import ModelSpec, check_prediction_history, read_predictions
from .scoring_profiles import ORIGINAL
from .audit import sha256


def validation_replay(root, league, initial, validation, specs, archived):
    before_test = pd.Timestamp('2025-07-01')
    if not validation.date.lt(before_test).all():
        raise ValueError('Replay must finish before the test period')
    import hashlib
    digest = hashlib.sha256()
    for frame in (initial, validation, archived):
        digest.update(frame.to_csv(index=False).encode())
    for module in ('models.py', 'extended_evaluation.py', 'cross_league_validation.py'):
        digest.update(sha256(Path(__file__).with_name(module)).encode())
    digest.update(repr(specs).encode())
    cache = root / 'data/processed/cross_league_validation_cache' / f'{league}-{digest.hexdigest()[:20]}'
    predictions, fits = fit_dates(cache, initial, validation, specs, diagnostics=True)
    check_prediction_history(predictions, initial, validation)
    keys = ['match_id', 'configuration']
    old = archived.set_index(keys)
    new = predictions.set_index(keys).reindex(old.index)
    if len(new) != len(predictions) or not old.status.eq(new.status).all():
        raise ValueError(f'{league}: validation replay status differs')
    for column in ('date', 'training_sha256', 'observed_outcome'):
        if not new[column].eq(old[column]).all():
            raise ValueError(f'{league}: archived {column} differs')
    ok = old.status.eq('ok')
    columns = list(PROBABILITY_COLUMNS)
    difference = np.max(np.abs(old.loc[ok, columns] - new.loc[ok, columns]).to_numpy())
    if difference > 1e-8:
        raise ValueError(f'{league}: validation replay differs by {difference}')
    print(f'{league}: verified validation replay ({difference:.3g} max difference)', flush=True)
    return predictions, fits.assign(phase='validation'), float(difference)


def recover_validation(root, workers=4):
    root = Path(root).resolve()
    selected = pd.read_csv(root / 'results/tables/extended_evaluation/selected_decay_parameters.csv',
                           float_precision='round_trip').set_index('league').decay_xi
    original = read_predictions(root / 'data/processed/multi_league_validation_predictions.csv')
    _, additional, _, _ = pd.read_pickle(
        root / 'data/processed/extended_evaluation_cache/run_complete.pkl')
    split, _ = split_matches(load_matches(root))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = {}
        for league in COMPETITIONS:
            xi = selected[league]
            specs = (*BASE, ModelSpec('dixon_coles_weighted', xi)) if league in ORIGINAL else BASE[:1]
            archived = original.loc[original.league.eq(league)] if league in ORIGINAL else additional[league][0]
            archived = archived.loc[archived.configuration.isin(s.name for s in specs)]
            jobs[league] = pool.submit(validation_replay, root, league, split[league]['development'],
                                      split[league]['validation'], specs, archived)
        return {league: job.result() for league, job in jobs.items()}
