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
from .prepare import LEAGUES, SOURCE_KEY, chronological, validate_prepared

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
    if history.league.nunique() != 1:
        raise ValueError('Model training cannot mix league histories')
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
                 specs: tuple[ModelSpec, ...], progress=None, league: str = 'E0') -> pd.DataFrame:
    """Refit every spec per date on exactly the same eligible historical rows.

    All matches on a date are predicted before any of their results are added.
    Errors are explicit rows with NaN probabilities; KeyboardInterrupt propagates.
    """
    if league not in LEAGUES:
        raise ValueError('Unsupported league')
    if not specs or len({s.name for s in specs}) != len(specs):
        raise ValueError('Expected unique model specifications')
    for data in (initial_history, evaluation):
        validate_prepared(data)
        if data.empty or not data.league.eq(league).all():
            raise ValueError('Only nonempty data from the requested league is eligible')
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


def load_partition(root: Path, partition: str, league: str = 'E0') -> pd.DataFrame:
    if partition not in ('development', 'validation', 'test'):
        raise ValueError('Only development, validation and test partitions are allowed')
    if league not in LEAGUES:
        raise ValueError('Unsupported league')
    data = pd.read_csv(Path(root) / f'data/processed/matches_{partition}.csv',
                       parse_dates=['date'], keep_default_na=False)
    validate_prepared(data)
    expected = {'development': {'2020/21', '2021/22', '2022/23', '2023/24'},
                'validation': {'2024/25'}, 'test': {'2025/26'}}[partition]
    if set(data.season) != expected:
        raise ValueError('Unexpected partition seasons')
    selected = chronological(data.loc[data.league.eq(league)].copy())
    if selected.empty:
        raise ValueError(f'No prepared matches for {league}')
    return selected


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


REFINED_DECAY_GRID = (*DECAY_GRID, 0.005, 0.007)


def read_predictions(path: Path) -> pd.DataFrame:
    """Read archived predictions without changing Python round-trip float values."""
    import csv
    with path.open(newline='') as stream:
        table = pd.DataFrame(csv.DictReader(stream))
    for column in ('date', 'training_first_date', 'training_last_date'):
        table[column] = pd.to_datetime(table[column])
    for column in ('source_row', 'n_training'):
        table[column] = table[column].astype(int)
    for column in ('decay_xi', 'raw_grid_mass', 'p_home', 'p_draw', 'p_away'):
        table[column] = table[column].map(lambda value: float(value) if value else np.nan)
    return table


def preserve_task05(root: Path) -> Path:
    """Create once, then checksum-verify the original comparison before overwriting.

    Aggregate snapshots are versionable; match-level snapshots remain under the
    already ignored data/processed directory. Existing archives are never replaced.
    """
    import shutil
    from importlib.metadata import version

    root = Path(root)
    local = root / 'data/processed/task05_modelling'
    aggregates = root / 'results/tables/task05'
    metadata_path = aggregates / 'archive_manifest.json'
    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text())
        for relative, expected in metadata['archived_sha256'].items():
            if sha256(root / relative) != expected:
                raise ValueError(f'Task 05 archive changed: {relative}')
        return local
    original = root / 'data/processed/modelling_manifest.json'
    metadata = json.loads(original.read_text())
    if tuple(metadata['decay_grid']) != DECAY_GRID or metadata['selected_xi'] != 0.0036:
        raise ValueError('Task 05 originals required before first refinement; archive is absent')
    sources = [original,
        *(root / f'results/tables/premier_league_{part}_predictions.csv'
          for part in ('validation', 'test')),
        *(root / f'results/tables/premier_league_{name}.csv'
          for name in ('validation_metrics', 'test_metrics', 'decay_selection'))]
    if local.exists() or aggregates.exists():
        raise ValueError('Partial Task 05 archive exists; refusing to replace historical files')
    if not all(path.is_file() for path in sources):
        raise FileNotFoundError('Task 05 output required for preservation')
    local.mkdir(parents=True)
    aggregates.mkdir(parents=True)
    archived = {}
    for source in sources:
        destination = ((local if 'predictions' in source.name or source.suffix == '.json'
                        else aggregates) / source.name)
        shutil.copyfile(source, destination)
        archived[str(destination.relative_to(root))] = sha256(destination)
    archive_metadata = dict(task='Task 05', decay_grid=DECAY_GRID, selected_xi=0.0036,
        max_goals=MAX_GOALS, fit_options=FIT_OPTIONS, penaltyblog_version=version('penaltyblog'),
        original_implementation_commit='3cbf4d2', archived_sha256=archived,
        local_prediction_policy='Match-level archives in data/processed/task05_modelling are Git-ignored.')
    metadata_path.write_text(json.dumps(archive_metadata, indent=2) + '\n')
    return local


def check_prediction_history(predictions: pd.DataFrame, initial: pd.DataFrame,
                             evaluation: pd.DataFrame) -> None:
    """Validate cached histories and fixture coverage against the current inputs."""
    combined = chronological(pd.concat([initial, evaluation], ignore_index=True))
    expected_ids = set(match_ids(evaluation))
    truth = dict(zip(match_ids(evaluation), evaluation.full_time_result))
    for _, group in predictions.groupby('configuration'):
        if len(group) != len(evaluation) or set(group.match_id) != expected_ids:
            raise ValueError('Archived prediction fixture coverage does not match inputs')
    if any(truth.get(row.match_id) != row.observed_outcome for row in predictions.itertuples()):
        raise ValueError('Archived observed outcomes do not match inputs')
    for day, group in predictions.groupby('date'):
        eligible = history_before(combined, day)
        fingerprint = hashlib.sha256('\n'.join(match_ids(eligible)).encode()).hexdigest()
        if (not group.n_training.eq(len(eligible)).all()
                or not group.training_last_date.eq(eligible.date.max()).all()
                or not group.training_first_date.eq(eligible.date.min()).all()
                or not group.training_sha256.eq(fingerprint).all()):
            raise ValueError('Inconsistent cached prediction histories')


def run_decay_refinement(root: Path, progress=print) -> dict:
    """Add only xi=.005/.007 validation fits; select before new weighted test fits.

    Original predictions are reused verbatim numerically. Baseline metrics are
    recomputed on the new common cohort; historical tables remain archived.
    """
    root = Path(root).resolve()
    before = input_hashes(root)
    archive = preserve_task05(root)
    original_manifest = json.loads((archive / 'modelling_manifest.json').read_text())
    if before != original_manifest['input_sha256']:
        raise ValueError('Current source datasets differ from the Task 05 inputs')
    development = load_partition(root, 'development')
    validation = load_partition(root, 'validation')
    old_validation = read_predictions(archive / 'premier_league_validation_predictions.csv')
    check_prediction_history(old_validation, development, validation)
    additions = walk_forward(development, validation,
        tuple(ModelSpec('dixon_coles_weighted', xi) for xi in (0.005, 0.007)), progress)
    validation_predictions = pd.concat([old_validation, additions], ignore_index=True)
    validation_metrics, validation_cohort = evaluation_summary(validation_predictions)
    selected_xi, selection = select_decay(validation_metrics)
    selection['half_life_days'] = selection.decay_xi.map(
        lambda xi: np.inf if xi == 0 else np.log(2) / xi)
    selection['upper_boundary'] = selection.decay_xi.eq(max(REFINED_DECAY_GRID))
    destination = root / 'results/tables'
    # Freeze the validation choice before any test prediction/data is parsed.
    selection.to_csv(destination / 'premier_league_decay_selection.csv', index=False,
                     float_format='%.17g')
    if progress:
        progress(f'Refined validation selection frozen: xi={selected_xi:g} per day; loading test now.')
    test = load_partition(root, 'test')
    test_history = chronological(pd.concat([development, validation], ignore_index=True))
    old_test = read_predictions(archive / 'premier_league_test_predictions.csv')
    baselines = old_test[old_test.model.isin(['poisson', 'dixon_coles'])].copy()
    check_prediction_history(baselines, test_history, test)
    if selected_xi == original_manifest['selected_xi']:
        weighted = old_test[old_test.model.eq('dixon_coles_weighted')].copy()
    else:
        weighted = walk_forward(test_history, test,
            (ModelSpec('dixon_coles_weighted', selected_xi),), progress)
    test_predictions = pd.concat([baselines, weighted], ignore_index=True)
    check_prediction_history(validation_predictions, development, validation)
    check_prediction_history(test_predictions, test_history, test)
    test_metrics, test_cohort = evaluation_summary(test_predictions)
    if before != input_hashes(root):
        raise RuntimeError('An input dataset changed during refinement')
    tables = {'premier_league_validation_predictions': validation_predictions,
              'premier_league_validation_metrics': validation_metrics,
              'premier_league_decay_selection': selection,
              'premier_league_test_predictions': test_predictions,
              'premier_league_test_metrics': test_metrics}
    for name, table in tables.items():
        table.to_csv(destination / f'{name}.csv', index=False,
                     date_format='%Y-%m-%d', float_format='%.17g')
    manifest = dict(task='Task 06', selected_xi=selected_xi, decay_grid=REFINED_DECAY_GRID,
                    selection_partition='validation_2024_25', selection_metric='log_loss',
                    max_goals=MAX_GOALS, fit_options=FIT_OPTIONS,
                    validation_common_cohort=validation_cohort, test_common_cohort=test_cohort,
                    input_sha256=before, task05_archive='results/tables/task05/archive_manifest.json')
    (root / 'data/processed/modelling_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return dict(**tables, selected_xi=selected_xi)


NEW_LEAGUES = ('SP1', 'D1', 'I1', 'F1')


def e0_output_hashes(root: Path) -> dict:
    """Protect the complete existing E0 comparison, including historical artifacts."""
    paths = [*sorted((root / 'results/tables').glob('premier_league_*.csv')),
             *sorted((root / 'results/tables/task05').glob('*')),
             root / 'notebooks/03_statistical_models.ipynb',
             root / 'data/processed/modelling_manifest.json',
             *sorted((root / 'data/processed/task05_modelling').glob('*'))]
    return {str(p.relative_to(root)): sha256(p) for p in paths if p.is_file()}


def run_multi_league(root: Path, progress=print) -> dict:
    """Run the unchanged procedure independently in four leagues; import frozen E0.

    Each league freezes validation-only selection before its test is loaded.
    E0 prediction/metric/selection artifacts are read and integrity-checked only.
    """
    root = Path(root).resolve()
    before, e0_before = input_hashes(root), e0_output_hashes(root)
    e0_manifest = json.loads((root / 'data/processed/modelling_manifest.json').read_text())
    if e0_manifest['selected_xi'] != .005 or before != e0_manifest['input_sha256']:
        raise ValueError('Expected unchanged Task 06 E0 artifacts and source inputs')
    destination = root / 'results/tables'
    validation_predictions = [read_predictions(destination / 'premier_league_validation_predictions.csv')]
    test_predictions = [read_predictions(destination / 'premier_league_test_predictions.csv')]
    validation_metrics = [pd.read_csv(destination / 'premier_league_validation_metrics.csv').assign(league='E0')]
    test_metrics = [pd.read_csv(destination / 'premier_league_test_metrics.csv').assign(league='E0')]
    selections = [pd.read_csv(destination / 'premier_league_decay_selection.csv').assign(league='E0')]
    frozen, cohorts = {'E0': .005}, {}
    # Verify the existing E0 cohort and histories without fitting or selecting it again.
    e0_development, e0_validation = load_partition(root, 'development'), load_partition(root, 'validation')
    e0_test = load_partition(root, 'test')
    check_prediction_history(validation_predictions[0], e0_development, e0_validation)
    check_prediction_history(test_predictions[0], chronological(pd.concat(
        [e0_development, e0_validation], ignore_index=True)), e0_test)
    for phase, predictions, saved in (
        ('validation', validation_predictions[0], validation_metrics[0]),
        ('test', test_predictions[0], test_metrics[0])):
        recomputed, common = evaluation_summary(predictions)
        pd.testing.assert_frame_equal(recomputed, saved.drop(columns='league'),
                                      check_dtype=False, rtol=1e-12, atol=1e-12)
        cohorts[f'E0_{phase}'] = common
    specs = (ModelSpec('poisson'), ModelSpec('dixon_coles'),
             *(ModelSpec('dixon_coles_weighted', xi) for xi in REFINED_DECAY_GRID))
    for league in NEW_LEAGUES:
        def report(message):
            if progress:
                progress(f'{league}: {message}')
        development = load_partition(root, 'development', league)
        validation = load_partition(root, 'validation', league)
        report('validation expanding-window fits starting')
        vp = walk_forward(development, validation, specs, report, league=league)
        vm, validation_cohort = evaluation_summary(vp)
        xi, selection = select_decay(vm)
        frozen[league] = xi
        selection['league'] = league
        selection['half_life_days'] = selection.decay_xi.map(
            lambda value: np.inf if value == 0 else np.log(2) / value)
        selection['upper_boundary'] = selection.decay_xi.eq(max(REFINED_DECAY_GRID))
        report(f'validation-only selection frozen: xi={xi:g}; loading test now')
        test = load_partition(root, 'test', league)
        history = chronological(pd.concat([development, validation], ignore_index=True))
        final_specs = (ModelSpec('poisson'), ModelSpec('dixon_coles'),
                       ModelSpec('dixon_coles_weighted', xi))
        tp = walk_forward(history, test, final_specs, report, league=league)
        tm, test_cohort = evaluation_summary(tp)
        check_prediction_history(vp, development, validation)
        check_prediction_history(tp, history, test)
        validation_predictions.append(vp)
        test_predictions.append(tp)
        validation_metrics.append(vm.assign(league=league))
        test_metrics.append(tm.assign(league=league))
        selections.append(selection)
        cohorts[f'{league}_validation'], cohorts[f'{league}_test'] = validation_cohort, test_cohort
    if input_hashes(root) != before or e0_output_hashes(root) != e0_before:
        raise RuntimeError('An input dataset or existing E0 artifact changed')
    tables = {'multi_league_decay_selection': pd.concat(selections, ignore_index=True),
              'multi_league_validation_metrics': pd.concat(validation_metrics, ignore_index=True),
              'multi_league_test_metrics': pd.concat(test_metrics, ignore_index=True),
              'multi_league_test_predictions': pd.concat(test_predictions, ignore_index=True)}
    for name, table in tables.items():
        table.to_csv(destination / f'{name}.csv', index=False,
                     date_format='%Y-%m-%d', float_format='%.17g')
    local_validation = pd.concat(validation_predictions, ignore_index=True)
    local_validation.to_csv(root / 'data/processed/multi_league_validation_predictions.csv',
                           index=False, date_format='%Y-%m-%d', float_format='%.17g')
    manifest = dict(selected_xi=frozen, decay_grid=REFINED_DECAY_GRID, max_goals=MAX_GOALS,
                    fit_options=FIT_OPTIONS, selection_partition='validation_2024_25',
                    selection_metric='log_loss', common_cohorts=cohorts,
                    input_sha256=before, preserved_e0_sha256=e0_before)
    (root / 'data/processed/multi_league_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return dict(**tables, validation_predictions=local_validation, selected_xi=frozen)
