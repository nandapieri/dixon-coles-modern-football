"""Task 12B descriptive analysis using completed prediction and diagnostic artifacts."""
from pathlib import Path

import numpy as np
import pandas as pd

from .cross_league_analysis import (
    COVERAGE, OUTCOMES, PRIMARY, SUPPLEMENTARY, TEMPORAL, associations,
    descriptive_regressions, redistribution, valid_pairs,
)
from .evaluation import evaluation_summary
from .extended_results import paired_metrics
from .inference import COMPARISONS
from .scoring_profiles import ORIGINAL

ADDITIONS = ('SP2', 'I2', 'P1', 'E2', 'N1', 'D2')
EUROPE = ORIGINAL + ADDITIONS
CASE = ('SP2', 'I2', 'SP1', 'D1')
OUTPUT = 'european_cross_league_analysis'
LOSSES = ['baseline_loss', 'candidate_loss', 'delta']


def read_table(directory, name):
    return pd.read_csv(directory / f'{name}.csv', float_precision='round_trip')


def prediction_summaries(predictions):
    """Score paired and common-three cohorts within each competition."""
    paired = paired_metrics(predictions).rename(columns={'paired_matches': 'n_common'})
    rows = []
    for league, group in predictions.groupby('league', sort=False):
        metrics, ids = evaluation_summary(group)
        metrics = metrics.set_index('model')
        for comparison, (baseline, candidate) in COMPARISONS.items():
            for metric in ('log_loss', 'rps'):
                baseline_loss = metrics.loc[baseline, metric]
                candidate_loss = metrics.loc[candidate, metric]
                delta = baseline_loss - candidate_loss
                rows.append(dict(league=league, comparison=comparison, metric=metric,
                                 baseline=baseline, candidate=candidate, n_common=len(ids),
                                 baseline_loss=baseline_loss, candidate_loss=candidate_loss,
                                 delta=delta, relative_improvement_pct=100 * delta / baseline_loss))
    losses = pd.concat([paired.assign(sample='pairwise'),
                        pd.DataFrame(rows).assign(sample='three_model')], ignore_index=True)
    return losses


def pooled_results(losses):
    rows = []
    for (sample, comparison, metric), group in losses.groupby(['sample', 'comparison', 'metric']):
        for weighting, weights in [('match_weighted', group.n_common), ('equal_competition', None)]:
            means = dict(zip(LOSSES, np.average(group[LOSSES], weights=weights, axis=0)))
            rows.append(dict(sample=sample, comparison=comparison, metric=metric,
                             weighting=weighting, n_competitions=len(group),
                             n_common=group.n_common.sum(), **means,
                             relative_improvement_pct=100 * means['delta'] / means['baseline_loss']))
    return pd.DataFrame(rows)


def cohort_counts(predictions):
    rows = predictions.assign(success=predictions.status.eq('ok'))
    counts = rows.groupby(['league', 'model']).success.agg(n_eligible='size', n_successful='sum')
    counts['coverage_pct'] = 100 * counts.n_successful / counts.n_eligible
    return counts.reset_index()


def attach_performance(features, losses, counts):
    frame = features.copy()
    eligible = counts.groupby('league').n_eligible.first()
    np.testing.assert_array_equal(frame.league.map(eligible), frame.test_n)
    frame['test_n'] = frame.league.map(eligible)
    for model, group in counts.groupby('model'):
        group = group.set_index('league')
        for target in ('n_successful', 'coverage_pct'):
            values = frame.league.map(group[target])
            if f'{model}_{target}' in frame:
                np.testing.assert_allclose(frame[f'{model}_{target}'], values, atol=1e-13)
            frame[f'{model}_{target}'] = values
    for (sample, pair, metric), group in losses.groupby(['sample', 'comparison', 'metric']):
        group = group.set_index('league')
        prefix = 'three_' if sample == 'three_model' else ''
        for column, values in {
            f'{prefix}{pair}_{metric}_delta': group.delta,
            f'{prefix}{pair}_{metric}_relative_pct': group.relative_improvement_pct,
            'test_three_model_n' if prefix else f'{pair}_paired_matches': group.n_common,
        }.items():
            mapped = frame.league.map(values)
            if column in frame:
                np.testing.assert_allclose(frame[column], mapped, atol=1e-13)
            frame[column] = mapped
    for pair in ('A', 'B'):
        frame[f'{pair}_pair_coverage_pct'] = 100 * frame[f'{pair}_paired_matches'] / frame.test_n
    frame['three_model_coverage_pct'] = 100 * frame.test_three_model_n / frame.test_n
    frame['dc_minus_poisson_coverage_pp'] = frame.dixon_coles_coverage_pct - frame.poisson_coverage_pct
    return frame


def annotate_missing(results, frame, key='league'):
    """Name units with nonfinite predictors or outcomes for each complete-pair calculation."""
    results = results.copy()
    missing = []
    for row in results.itertuples():
        valid = valid_pairs(frame[row.predictor], frame[row.outcome])
        missing.append(', '.join(frame.loc[~frame.index.isin(valid.index), key]))
    results['missing_n'] = len(frame) - results.n
    results['missing_units'] = missing
    return results


def describe(frame, predictors, outcomes=OUTCOMES):
    return annotate_missing(associations(frame, predictors, outcomes), frame)


def leave_one_out(frame):
    full = describe(frame, PRIMARY, OUTCOMES[:1]).set_index('predictor')
    leaving = pd.concat([
        describe(frame.loc[frame.league.ne(league)], PRIMARY, OUTCOMES[:1]).assign(excluded=league)
        for league in frame.league
    ], ignore_index=True)
    for method in ('pearson', 'spearman'):
        baseline = leaving.predictor.map(full[method])
        leaving[f'{method}_change'] = leaving[method] - baseline
        leaving[f'{method}_sign_flip'] = (leaving[method] * baseline).lt(0)
    return leaving


def scope_comparison(original, features_all, main, regressions, leaving, pooled, pooled_all):
    archived = read_table(original, 'cross_league_associations')
    archived = archived.loc[archived['sample'].eq('all_12') & archived.period.eq('pretest')]
    old_regressions = descriptive_regressions(features_all, PRIMARY)
    published = read_table(original, 'descriptive_regression_results').set_index('predictor')
    pd.testing.assert_frame_equal(
        old_regressions.set_index('predictor').loc[published.index], published,
        check_dtype=False, atol=1e-13,
    )
    keys = ['predictor', 'outcome']
    coefficients = archived.merge(main, on=keys, suffixes=('_all_12', '_european_11'))
    fits = old_regressions.merge(regressions, on=keys, suffixes=('_all_12', '_european_11'))
    fits['regression_published_task12'] = fits.predictor.isin(published.index)
    original_leaving = read_table(original, 'leave_one_competition_out')
    influence = original_leaving.merge(leaving, on=[*keys, 'excluded'], how='outer',
                                       suffixes=('_all_12', '_european_11'))
    pools = pooled_all.merge(pooled, on=['sample', 'comparison', 'metric', 'weighting'],
                             suffixes=('_all_12', '_european_11'))
    return pd.concat([
        coefficients.assign(record_type='association'), fits.assign(record_type='regression'),
        influence.assign(record_type='leave_one_out'), pools.assign(record_type='pooled_performance'),
    ], ignore_index=True)


def run_european_analysis(root: Path):
    tables_root = root / 'results/tables'
    original = tables_root / 'cross_league_analysis'
    extended = tables_root / 'extended_evaluation'
    features_all = read_table(original, 'competition_explanatory_features')
    frame = features_all.set_index('league').loc[list(EUROPE)].reset_index()
    if (frame.league.duplicated().any() or frame.country.nunique() != 7
            or set(frame.loc[frame.group.eq('original'), 'league']) != set(ORIGINAL)):
        raise ValueError('Unexpected European competition sample')
    all_predictions = read_table(extended, 'test_predictions_extended')
    forecasts = all_predictions.loc[all_predictions.league.isin(EUROPE)]
    if (set(forecasts.league) != set(EUROPE)
            or not forecasts.date.between('2025-07-01', '2026-06-30').all()
            or not forecasts.training_last_date.lt(forecasts.date).all()
            or forecasts.duplicated(['league', 'match_id', 'model']).any()
            or not forecasts.groupby(['league', 'match_id']).size().eq(3).all()):
        raise ValueError('Unexpected European forecast cohort')
    counts = cohort_counts(forecasts)
    losses = prediction_summaries(forecasts)
    frame = attach_performance(frame, losses, counts)
    pooled = pooled_results(losses)
    pooled_all = pooled_results(prediction_summaries(all_predictions))
    diagnostics = read_table(extended, 'optimization_diagnostics')
    diagnostics = diagnostics.loc[diagnostics.phase.eq('test'), [
        'league', 'model', 'attempted_fits', 'failed_fits', 'missing_predictions', 'failure_reasons',
    ]]
    model_counts = counts.merge(diagnostics, on=['league', 'model'], validate='one_to_one')
    performance = losses
    for side in ('baseline', 'candidate'):
        side_counts = model_counts.rename(columns=lambda c: f'{side}_{c}').rename(
            columns={f'{side}_league': 'league', f'{side}_model': side},
        )
        performance = performance.merge(side_counts, on=['league', side], validate='many_to_one')
    performance = performance.merge(frame[['league', 'country', 'competition', 'group']],
                                    on='league', validate='many_to_one')
    performance['common_coverage_pct'] = 100 * performance.n_common / performance.baseline_n_eligible

    main = describe(frame, (*PRIMARY, *SUPPLEMENTARY)).assign(sample='all_11', period='pretest')
    positive = frame.loc[frame.selected_decay_xi.gt(0)]
    temporal = describe(positive, (*PRIMARY, *TEMPORAL[:-1]), OUTCOMES[2:]).assign(sample='positive_decay')
    temporal_all = describe(frame, TEMPORAL[:-1], OUTCOMES[2:]).assign(sample='all_11')
    retrospective = describe(frame, ('test_dc_rho_median', 'test_dc_rho_median_abs',
        'test_poisson_mae', 'test_poisson_abs_contrast', 'test_weighting_mae_gain', 'test_rho_shift')
    ).assign(sample='all_11', period='retrospective_test')
    association_table = pd.concat([main, temporal.assign(period='pretest'),
                                   temporal_all.assign(period='pretest'), retrospective], ignore_index=True)
    regressions = annotate_missing(descriptive_regressions(frame, PRIMARY), frame)
    samples = {
        'all_11': frame, 'without_bundesliga': frame.loc[frame.league.ne('D1')],
        'original_only': frame.loc[frame.group.eq('original')],
        'additional_only': frame.loc[frame.group.eq('additional')],
    }
    three = frame.assign(**{name: frame[f'three_{name}'] for name in OUTCOMES})
    sensitivity = pd.concat([
        describe(group, PRIMARY).assign(sample=name, comparison_sample='pairwise')
        for name, group in samples.items()
    ] + [describe(three, PRIMARY).assign(sample='all_11', comparison_sample='three_model')], ignore_index=True)
    leaving = leave_one_out(frame)
    coverage = pd.concat([
        describe(group, (*COVERAGE, 'dixon_coles_weighted_coverage_pct', 'B_pair_coverage_pct',
                         'three_model_coverage_pct')).assign(sample=name)
        for name, group in [('pairwise', frame), ('three_model', three),
                            ('pairwise_without_bundesliga', samples['without_bundesliga'])]
    ], ignore_index=True)
    countries = frame.groupby('country')[[*PRIMARY, *OUTCOMES]].mean().reset_index()
    countries['n_competitions'] = countries.country.map(frame.groupby('country').size())
    country_table = pd.concat([
        countries.assign(record_type='country_mean'),
        annotate_missing(associations(countries, PRIMARY), countries, key='country')
        .assign(record_type='association'),
    ], ignore_index=True)
    saved_move = read_table(extended, 'low_score_diagnostics')
    move = redistribution(forecasts, saved_move.loc[saved_move.league.isin(EUROPE)])
    comparison = scope_comparison(original, features_all, main, regressions, leaving, pooled, pooled_all)

    tables = dict(
        european_competition_features=frame, european_model_performance=performance,
        european_pooled_descriptive_results=pooled, european_cross_league_associations=association_table,
        european_descriptive_regressions=regressions, european_sensitivity_analysis=sensitivity,
        european_leave_one_competition_out=leaving, european_coverage_sensitivity=coverage,
        european_country_level_sensitivity=country_table, european_low_score_redistribution=move,
        european_comparative_case_study=frame.set_index('league').loc[list(CASE)].reset_index(),
        geographical_scope_comparison=comparison,
    )
    out = tables_root / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(out / f'{name}.csv', index=False)
    return tables
