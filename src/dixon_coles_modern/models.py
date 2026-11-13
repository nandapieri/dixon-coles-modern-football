"""penaltyblog adapters and strictly date-wise expanding-window evaluation."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from penaltyblog.models import DixonColesGoalModel, PoissonGoalsModel, dixon_coles_weights

from .audit import sha256
from .evaluation import check_probabilities, evaluation_summary, select_decay
from .prepare import SOURCE_KEY, chronological, validate_prepared

# Fixed before inspecting validation or test performance: xi has units day^-1.
DECAY_GRID = (0.0, 0.0009, 0.0018, 0.0036)
MAX_GOALS = 20
FIT_OPTIONS = {'maxiter': 1000, 'ftol': 1e-8}


@dataclass(frozen=True)
class ModelSpec:
    model: str
    decay_xi: float = 0.0

    def __post_init__(self):
        if self.model not in ('poisson', 'dixon_coles', 'dixon_coles_weighted'):
            raise ValueError('Unknown model')
        if not np.isfinite(self.decay_xi) or self.decay_xi < 0:
            raise ValueError('Decay must be finite and non-negative')
        if self.model != 'dixon_coles_weighted' and self.decay_xi != 0:
            raise ValueError('Only weighted Dixon-Coles uses decay')

    @property
    def name(self):
        return (f'{self.model}_xi_{self.decay_xi:g}'
                if self.model == 'dixon_coles_weighted' else self.model)


def history_before(history: pd.DataFrame, prediction_date) -> pd.DataFrame:
    """Strict inequality prevents same-calendar-day results from entering any fit."""
    return chronological(history.loc[history.date < pd.Timestamp(prediction_date).normalize()].copy())


def fit_model(history: pd.DataFrame, prediction_date, spec: ModelSpec):
    """Construct and fit a fresh supported library model, with no fallback/retry."""
    prediction_date = pd.Timestamp(prediction_date).normalize()
    if history.empty or not (history.date < prediction_date).all():
        raise ValueError('Training history must be nonempty and strictly before prediction date')
    weights = None
    if spec.model == 'dixon_coles_weighted':
        weights = dixon_coles_weights(history.date, xi=spec.decay_xi, base_date=prediction_date)
    cls = PoissonGoalsModel if spec.model == 'poisson' else DixonColesGoalModel
    model = cls(history.full_time_home_goals, history.full_time_away_goals,
                history.home_team, history.away_team, weights=weights)
    # The installed API raises ValueError when optimization does not converge.
    model.fit(minimizer_options=FIT_OPTIONS.copy(), use_gradient=True)
    if not model.fitted:
        raise RuntimeError('Library fit returned without a fitted model')
    return model


def predict_outcomes(model, home_team: str, away_team: str) -> tuple[np.ndarray, float]:
    """Use library grid normalization consistently; never clip or invent probabilities.

    The installed library returns a max_goals-by-max_goals grid (0..19 here).
    Raw mass is recorded; normalize=True conditions on this finite grid. Invalid
    grids are failures, not repaired predictions. Both calls use identical params.
    """
    raw = model.predict(home_team, away_team, max_goals=MAX_GOALS, normalize=False)
    grid = np.asarray(raw.grid, dtype=float)
    mass = float(grid.sum())
    if (not np.isfinite(grid).all() or (grid < 0).any()
            or mass <= 0 or mass > 1 + 1e-6):
        raise ValueError('Invalid unnormalized score probability grid')
    normalized = model.predict(home_team, away_team, max_goals=MAX_GOALS, normalize=True)
    probabilities = check_probabilities([normalized.home_draw_away])[0]
    return probabilities, mass


def match_ids(frame: pd.DataFrame) -> pd.Series:
    return frame.loc[:, SOURCE_KEY].apply(
        lambda row: json.dumps(row.tolist(), separators=(',', ':')), axis=1)


def walk_forward(initial_history: pd.DataFrame, evaluation: pd.DataFrame,
                 specs: tuple[ModelSpec, ...], progress=None) -> pd.DataFrame:
    """Refit every spec per date on exactly the same eligible historical rows.

    All matches on a date are predicted before any of their results are added.
    Errors are explicit rows with NaN probabilities; KeyboardInterrupt propagates.
    """
    if not specs or len({s.name for s in specs}) != len(specs):
        raise ValueError('Expected unique model specifications')
    for data in (initial_history, evaluation):
        validate_prepared(data)
        if data.empty or not data.league.eq('E0').all():
            raise ValueError('Only nonempty Premier League data is eligible')
        if data.season.eq('2026/27').any():
            raise ValueError('Ongoing 2026/27 is forbidden in this evaluation')
    if initial_history.date.max() >= evaluation.date.min():
        raise ValueError('Initial history must precede the evaluation period')
    combined = chronological(pd.concat([initial_history, evaluation], ignore_index=True))
    validate_prepared(combined)
    records = []
    dates = evaluation.date.drop_duplicates().sort_values()
    for number, prediction_date in enumerate(dates, start=1):
        history = history_before(combined, prediction_date)
        today = evaluation[evaluation.date.eq(prediction_date)]
        fingerprint = hashlib.sha256('\n'.join(match_ids(history)).encode()).hexdigest()
        for spec in specs:
            model, fit_error = None, ''
            try:
                model = fit_model(history, prediction_date, spec)
            except Exception as error:
                fit_error = f'{type(error).__name__}: {error}'
            for row, match_id in zip(today.itertuples(index=False), match_ids(today)):
                record = dict(match_id=match_id, date=row.date, season=row.season, league=row.league,
                    source_file=row.source_file, source_sheet=row.source_sheet, source_row=row.source_row,
                    home_team=row.home_team, away_team=row.away_team,
                    observed_outcome=row.full_time_result, configuration=spec.name, model=spec.model,
                    decay_xi=spec.decay_xi, n_training=len(history),
                    training_first_date=history.date.min(), training_last_date=history.date.max(),
                    training_sha256=fingerprint, status='fit_failed' if fit_error else 'ok',
                    error=fit_error, raw_grid_mass=np.nan, p_home=np.nan, p_draw=np.nan, p_away=np.nan)
                if not fit_error:
                    try:
                        probabilities, mass = predict_outcomes(model, row.home_team, row.away_team)
                        record.update(zip(('p_home', 'p_draw', 'p_away'), probabilities))
                        record['raw_grid_mass'] = mass
                    except Exception as error:
                        record['status'] = 'prediction_failed'
                        record['error'] = f'{type(error).__name__}: {error}'
                records.append(record)
        if progress and (number == 1 or number % 20 == 0 or number == len(dates)):
            progress(f'{number}/{len(dates)} prediction dates completed ({prediction_date.date()})')
    result = pd.DataFrame(records)
    if len(result) != len(evaluation) * len(specs):
        raise RuntimeError('Prediction coverage mismatch')
    if not (result.training_last_date < result.date).all():
        raise RuntimeError('Temporal leakage detected')
    if result.groupby('match_id').training_sha256.nunique().gt(1).any():
        raise RuntimeError('Incomparable model training histories')
    return result


def load_partition(root: Path, partition: str) -> pd.DataFrame:
    if partition not in ('development', 'validation', 'test'):
        raise ValueError('Only development, validation and test partitions are allowed')
    data = pd.read_csv(Path(root) / f'data/processed/matches_{partition}.csv',
                       parse_dates=['date'], keep_default_na=False)
    validate_prepared(data)
    expected = {'development': {'2020/21', '2021/22', '2022/23', '2023/24'},
                'validation': {'2024/25'}, 'test': {'2025/26'}}[partition]
    if set(data.season) != expected:
        raise ValueError('Unexpected partition seasons')
    return chronological(data.loc[data.league.eq('E0')].copy())


def input_hashes(root: Path) -> dict:
    """Hash all original datasets without loading ongoing-season records."""
    paths = [*sorted((root / 'data/raw').glob('*.xlsx')),
             *sorted((root / 'data/processed').glob('matches_*.csv'))]
    return {str(p.relative_to(root)): sha256(p) for p in paths}


def run_experiment(root: Path, progress=print) -> dict:
    """Validation first; load test outcomes only after decay selection is frozen."""
    root = Path(root).resolve()
    before = input_hashes(root)
    development = load_partition(root, 'development')
    validation = load_partition(root, 'validation')
    candidates = (ModelSpec('poisson'), ModelSpec('dixon_coles'),
                  *(ModelSpec('dixon_coles_weighted', xi) for xi in DECAY_GRID))
    validation_predictions = walk_forward(development, validation, candidates, progress)
    validation_metrics, validation_cohort = evaluation_summary(validation_predictions)
    selected_xi, selection = select_decay(validation_metrics)
    destination = root / 'results/tables'
    destination.mkdir(parents=True, exist_ok=True)
    selection.to_csv(destination / 'premier_league_decay_selection.csv', index=False)
    if progress:
        progress(f'Validation-only selection frozen: xi={selected_xi:g} per day. Loading test now.')
    # Test file is parsed for the first time after selection; no test result enters selection.
    test = load_partition(root, 'test')
    final_specs = (ModelSpec('poisson'), ModelSpec('dixon_coles'),
                   ModelSpec('dixon_coles_weighted', selected_xi))
    test_history = chronological(pd.concat([development, validation], ignore_index=True))
    test_predictions = walk_forward(test_history, test, final_specs, progress)
    test_metrics, test_cohort = evaluation_summary(test_predictions)
    after = input_hashes(root)
    if before != after:
        raise RuntimeError('An input dataset changed during evaluation')
    tables = {'premier_league_validation_predictions': validation_predictions,
              'premier_league_validation_metrics': validation_metrics,
              'premier_league_decay_selection': selection,
              'premier_league_test_predictions': test_predictions,
              'premier_league_test_metrics': test_metrics}
    for name, table in tables.items():
        table.to_csv(destination / f'{name}.csv', index=False, date_format='%Y-%m-%d', float_format='%.17g')
    # Local traceability manifest; no match-row export in tracked artifacts.
    manifest = dict(selected_xi=selected_xi, decay_grid=DECAY_GRID,
                    selection_partition='validation_2024_25', selection_metric='log_loss',
                    max_goals=MAX_GOALS, fit_options=FIT_OPTIONS,
                    validation_common_cohort=validation_cohort, test_common_cohort=test_cohort,
                    input_sha256=before)
    (root / 'data/processed/modelling_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return dict(**tables, selected_xi=selected_xi)
