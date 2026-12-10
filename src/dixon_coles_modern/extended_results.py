"""Descriptive diagnostics and archival checks for the extended evaluation."""
from pathlib import Path

import numpy as np
import pandas as pd

from .audit import sha256
from .evaluation import PROBABILITY_COLUMNS, evaluation_summary
from .extended_evaluation import (
    COMPETITIONS, OFF_COLUMNS, RATE_COLUMNS, SCORE_COLUMNS, SCORELINES, atomic_csv, run_fits,
)
from .inference import COMPARISONS, load_frozen_predictions, match_losses
from .models import check_prediction_history
from .scoring_profiles import LEAGUES, ORIGINAL

DIAGNOSTICS = ['rho', *RATE_COLUMNS, *SCORE_COLUMNS, *OFF_COLUMNS]
MODELS = ('poisson', 'dixon_coles', 'dixon_coles_weighted')
KEYS = ['league', 'match_id', 'configuration']


def archived_test_diagnostics(archived, replay, fits):
    """Attach replay diagnostics to archived results only where they agree."""
    archive = archived.set_index(KEYS)
    replay = replay.set_index(KEYS).reindex(archive.index)
    if replay.date.isna().any():
        raise ValueError('Replay lacks original test fixtures')
    for column in ('date', 'observed_outcome', 'season', 'training_sha256', 'n_training'):
        if not archive[column].eq(replay[column]).all():
            raise ValueError(f'Original replay {column} differs from archive')
    probabilities = list(PROBABILITY_COLUMNS)
    difference = (archive[probabilities] - replay[probabilities]).abs().max(axis=1)
    disagreement = archive.status.ne(replay.status) | (archive.status.eq('ok') & difference.gt(1e-8))
    # A mismatch makes the fitted parameters unverified for that configuration/date.
    bad = replay.loc[disagreement].reset_index()[['date', 'configuration']].drop_duplicates()
    index = pd.MultiIndex.from_frame(bad)
    unverified_rows = pd.MultiIndex.from_frame(
        replay.reset_index()[['date', 'configuration']]).isin(index)
    unverified_fits = pd.MultiIndex.from_frame(fits[['date', 'configuration']]).isin(index)
    extra = replay[['source_season', 'model_home_team', 'model_away_team',
                    'full_time_home_goals', 'full_time_away_goals', *DIAGNOSTICS]].copy()
    extra.loc[unverified_rows, DIAGNOSTICS] = np.nan
    predictions = archive.join(extra).assign(
        prediction_origin='archived', diagnostics_verified=~unverified_rows,
        replay_outcome_max_abs_difference=difference,
    )
    fits = fits.assign(origin='archived_test_replay', archive_verified=~unverified_fits)
    return predictions.reset_index(), fits


def paired_metrics(predictions):
    rows = []
    for league, group in predictions.groupby('league', sort=False):
        for comparison, (baseline, candidate) in COMPARISONS.items():
            first, second = [group.loc[group.model.eq(model) & group.status.eq('ok')]
                             .set_index('match_id') for model in (baseline, candidate)]
            ids = first.index.intersection(second.index)
            side_losses = [match_losses(frame.loc[ids, 'observed_outcome'],
                                        frame.loc[ids, list(PROBABILITY_COLUMNS)])
                           for frame in (first, second)]
            for metric in ('log_loss', 'rps'):
                baseline_loss, candidate_loss = (float(loss[metric].mean()) for loss in side_losses)
                delta = baseline_loss - candidate_loss
                rows.append(dict(league=league, comparison=comparison, metric=metric,
                                 baseline=baseline, candidate=candidate, paired_matches=len(ids),
                                 baseline_loss=baseline_loss, candidate_loss=candidate_loss,
                                 delta=delta, relative_improvement_pct=100 * delta / baseline_loss))
    return pd.DataFrame(rows)


def rho_statistics(fits):
    rows = []
    successful = fits.loc[fits.fit_status.eq('ok') & fits.rho.notna()]
    keys = ['league', 'phase', 'configuration']
    if successful.duplicated([*keys, 'date']).any():
        raise ValueError('Rho observations must be unique by configuration and date')
    for _, group in successful.groupby(keys, sort=False):
        group = group.sort_values('date')
        rho = group.rho
        q1, q3 = rho.quantile([.25, .75])
        row = group.iloc[0]
        rows.append(dict(league=row.league, phase=row.phase, model=row.model,
                         configuration=row.configuration, decay_xi=row.decay_xi,
                         n_successful_fits=len(rho), mean=rho.mean(), median=rho.median(),
                         sd=rho.std(), minimum=rho.min(), maximum=rho.max(),
                         q1=q1, q3=q3, iqr=q3-q1, n_positive=int(rho.gt(0).sum()),
                         n_negative=int(rho.lt(0).sum()), n_zero=int(rho.eq(0).sum()),
                         positive_pct=100*rho.gt(0).mean(), negative_pct=100*rho.lt(0).mean(),
                         first_date=row.date, last_date=group.date.iloc[-1],
                         first_rho=rho.iloc[0], last_rho=rho.iloc[-1],
                         first_half_median=rho.iloc[:(len(rho)+1)//2].median(),
                         second_half_median=rho.iloc[(len(rho)+1)//2:].median()))
    return pd.DataFrame(rows)


def low_score_statistics(predictions):
    rows = []
    for league, group in predictions.groupby('league', sort=False):
        valid = group.status.eq('ok') & group[list(SCORE_COLUMNS)].notna().all(axis=1)
        available = group.loc[valid]
        ids = available.groupby('match_id').model.nunique()
        common = available.loc[available.match_id.isin(ids.index[ids.eq(len(MODELS))])]
        for model, fixtures in common.groupby('model', sort=False):
            scores = [(f'{h}-{a}', fixtures.full_time_home_goals.eq(h)
                       & fixtures.full_time_away_goals.eq(a)) for h, a in SCORELINES]
            observed = pd.DataFrame(dict(scores), index=fixtures.index)
            observed['combined'] = observed.any(axis=1)
            variants = [('fitted_model', SCORE_COLUMNS)]
            if model != 'poisson':
                variants.append(('same_rates_rho_off', OFF_COLUMNS))
            for variant, columns in variants:
                probs = fixtures[list(columns)].copy()
                probs.columns = [label for label, _ in scores]
                probs['combined'] = probs.sum(axis=1)
                for score in probs:
                    projected = probs[score]
                    occurrence = observed[score]
                    if not projected.between(0, 1).all():
                        raise ValueError('Invalid event probabilities')
                    gap = occurrence.mean() - projected.mean()
                    rows.append(dict(league=league, model=model, variant=variant,
                                     scoreline=score, n_common=len(fixtures),
                                     observed_count=int(occurrence.sum()), observed_frequency=occurrence.mean(),
                                     expected_count=projected.sum(), mean_predicted_probability=projected.mean(),
                                     signed_gap=gap, absolute_gap=abs(gap)))
    return pd.DataFrame(rows)


def optimization_statistics(predictions, fits, phase):
    rows = []
    for (league, config), group in predictions.groupby(['league', 'configuration'], sort=False):
        tally = fits.loc[fits.league.eq(league) & fits.configuration.eq(config)]
        success = tally.fit_status.eq('ok').sum()
        failures = group.loc[group.status.ne('ok')].groupby(['status', 'error']).size()
        reasons = '; '.join(f'{status} ×{count}: {error}' for (status, error), count in failures.items())
        rows.append(dict(phase=phase, league=league, configuration=config, model=group.model.iloc[0],
                         decay_xi=group.decay_xi.iloc[0], attempted_fits=len(tally),
                         successful_fits=success, failed_fits=len(tally)-success,
                         eligible_matches=len(group), successful_predictions=int(group.status.eq('ok').sum()),
                         missing_predictions=int(group.status.ne('ok').sum()),
                         coverage_pct=100*group.status.eq('ok').mean(), failure_reasons=reasons))
    return pd.DataFrame(rows)


def combined_summary(root, performance, pairs, rho, low, selections):
    pretest = pd.read_csv(root / 'results/tables/scoring_profiles_pretest.csv').set_index('league')
    rows = []
    for league in COMPETITIONS:
        profile = pretest.loc[league]
        metrics = performance.loc[performance.league.eq(league)]
        selected = selections.loc[selections.league.eq(league)].iloc[0]
        row = dict(league=league, competition=profile.competition,
                   pretest_avg_total_goals=profile.avg_total_goals,
                   pretest_dc_low_score_pct=profile.dc_low_score_pct,
                   test_n=metrics.n_expected.iloc[0], n_common=metrics.n_scored.iloc[0],
                   selected_decay_xi=selected.decay_xi, half_life_days=selected.half_life_days)
        for metric in metrics.itertuples():
            for field in ('log_loss', 'rps', 'n_predicted', 'coverage_pct'):
                row[f'{metric.model}_{field}'] = getattr(metric, field)
        for fit in rho.loc[rho.league.eq(league) & rho.phase.eq('test')].itertuples():
            row[f'{fit.model}_median_rho'] = fit.median
        for pair in pairs.loc[pairs.league.eq(league)].itertuples():
            row[f'{pair.comparison}_{pair.metric}_delta'] = pair.delta
            row[f'{pair.comparison}_{pair.metric}_relative_pct'] = pair.relative_improvement_pct
            row[f'{pair.comparison}_paired_matches'] = pair.paired_matches
        for diag in low.loc[low.league.eq(league) & low.variant.eq('fitted_model')].itertuples():
            row[f'{diag.model}_{diag.scoreline}_absolute_gap'] = diag.absolute_gap
            row['low_score_common_n'] = diag.n_common
        rows.append(row)
    return pd.DataFrame(rows)


def publish_results(root, result):
    split, validation, test, original_validation = result
    directory = root / 'results/tables/extended_evaluation'
    frozen = load_frozen_predictions(root)
    archived_metrics = pd.read_csv(root / 'results/tables/multi_league_test_metrics.csv')
    predictions, fit_tables, performance, coverage = [], [], [], []
    replay_fits = []
    for league in COMPETITIONS:
        partitions = split[league]
        initial = pd.concat([partitions['development'], partitions['validation']], ignore_index=True)
        matches, fits = test[league]
        check_prediction_history(matches, initial, partitions['test'])
        if league in ORIGINAL:
            source = frozen.loc[frozen.league.eq(league)]
            check_prediction_history(source, initial, partitions['test'])
            matches, replay = archived_test_diagnostics(source, matches, fits)
            replay_fits.append(replay)
            fits = source[['league', 'date', 'configuration', 'status']].drop_duplicates(
                ['date', 'configuration']).assign(fit_status=lambda x: np.where(
                    x.status.eq('fit_failed'), 'fit_failed', 'ok'))
        else:
            matches = matches.assign(prediction_origin='extended', diagnostics_verified=True)
            replay_fits.append(fits.assign(origin='extended', archive_verified=True))
        predictions.append(matches)
        metrics, _ = evaluation_summary(matches)
        if league in ORIGINAL:
            saved = archived_metrics.loc[archived_metrics.league.eq(league)].set_index('configuration')
            scored = metrics.set_index('configuration').reindex(saved.index)
            cols = ['n_expected', 'n_predicted', 'n_scored', 'log_loss', 'rps']
            pd.testing.assert_frame_equal(scored[cols], saved[cols], check_dtype=False,
                                          rtol=1e-12, atol=1e-12)
        performance.append(metrics.assign(league=league,
                                          coverage_pct=100*metrics.n_predicted/metrics.n_expected))
        coverage.append(optimization_statistics(matches, fits, 'test'))
    for league in COMPETITIONS:
        if league in ORIGINAL:
            matches = original_validation.loc[original_validation.league.eq(league)]
            fits = matches[['league', 'date', 'configuration', 'status']].drop_duplicates(
                ['date', 'configuration']).assign(fit_status=lambda x: np.where(
                    x.status.eq('fit_failed'), 'fit_failed', 'ok'))
        else:
            matches, fits = validation[league]
            replay_fits.append(fits.assign(origin='extended', archive_verified=True))
        check_prediction_history(matches, split[league]['development'], split[league]['validation'])
        coverage.append(optimization_statistics(matches, fits, 'validation'))
    predictions = pd.concat(predictions, ignore_index=True)
    predictions['competition'] = predictions.league.map({k: v[1] for k, v in LEAGUES.items()})
    predictions['match_stage'] = ''
    predictions['venue_status'] = ''
    for tournament, knockout_start, final_date in (
        ('2025 Clausura', '2025-11-22', '2025-12-14'),
        ('2026 Apertura', '2026-05-09', '2026-05-24'),
    ):
        period = predictions.league.eq('ARG') & predictions.season.eq(tournament)
        predictions.loc[period & predictions.date.lt(knockout_start), 'match_stage'] = 'zonal'
        predictions.loc[period & predictions.date.ge(knockout_start), 'match_stage'] = 'knockout'
        final = period & predictions.date.eq(final_date)
        if predictions.loc[final, 'match_id'].nunique() != 1:
            raise ValueError(f'Expected a single verified final in {tournament}')
        predictions.loc[final, ['match_stage', 'venue_status']] = ('final', 'verified neutral')
    performance = pd.concat(performance, ignore_index=True)
    fit_history = pd.concat(replay_fits, ignore_index=True)
    rho_fits = fit_history.loc[fit_history.model.ne('poisson')].copy()
    rho = rho_statistics(rho_fits.loc[rho_fits.archive_verified])
    low = low_score_statistics(predictions)
    pairs = paired_metrics(predictions)
    selections = pd.read_csv(directory / 'selected_decay_parameters.csv')
    tables = dict(test_predictions_extended=predictions, model_performance_extended=performance,
                  pairwise_performance_differences=pairs, rho_fit_history=rho_fits, rho_summary=rho,
                  low_score_diagnostics=low, optimization_diagnostics=pd.concat(coverage, ignore_index=True),
                  cross_league_model_summary=combined_summary(root, performance, pairs, rho, low, selections))
    for name, table in tables.items():
        atomic_csv(table, directory / f'{name}.csv')
    return tables


def input_hashes(root):
    return {str(path.relative_to(root)): sha256(path) for path in [
        root / 'data/processed/matches_extended.csv',
        root / 'data/processed/multi_league_validation_predictions.csv',
        root / 'data/processed/modelling_manifest.json',
        root / 'data/processed/multi_league_manifest.json',
        *(root / 'results/tables' / name for name in (
            'multi_league_test_predictions.csv', 'premier_league_test_predictions.csv',
            'multi_league_test_metrics.csv', 'multi_league_decay_selection.csv',
            'scoring_profiles_pretest.csv')),
    ]}


def run_extended_evaluation(root: Path, workers=4):
    before = input_hashes(root)
    tables = publish_results(root, run_fits(root, workers=workers))
    if input_hashes(root) != before:
        raise RuntimeError('An original input or archived result changed')
    return tables
