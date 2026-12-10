"""Study 2 inference and sensitivity tables from frozen match forecasts."""
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
import json
import platform

import numpy as np
import pandas as pd

from .cross_league_analysis import PRIMARY
from .european_analysis import EUROPE, ADDITIONS, OUTPUT as DESCRIPTIVE, read_table
from .european_resampling import (
    BOOTSTRAP, GAIN_COLUMNS, METRICS, SEED, association_bootstrap, association_statistics,
    interval, permutation_test, pooled_draws, summarize_means, temporal_draws,
)
from .evaluation import OUTCOMES, PROBABILITY_COLUMNS
from .inference import COMPARISONS, holm_adjust, match_losses, paired_loss_differences, prediction_validity

OUTPUT = 'european_statistical_inference'
KEYS = ['league', 'match_id']
RELATIONSHIPS = (
    ('H1', PRIMARY[1], 'A', 'positive', 'primary'),
    ('H2', PRIMARY[0], 'A', 'negative', 'secondary_original'),
    ('H3a', PRIMARY[2], 'A', 'negative', 'exploratory'),
    ('H3b', PRIMARY[3], 'A', 'positive', 'exploratory'),
    ('H4a', PRIMARY[4], 'A', 'positive', 'exploratory'),
    ('H4b', PRIMARY[5], 'A', 'positive', 'exploratory'),
    ('H5a', PRIMARY[0], 'B', 'negative', 'exploratory'),
    ('H5b', PRIMARY[1], 'B', 'positive', 'exploratory'),
)
POOL_WEIGHTS = ('match_weighted', 'equal_competition')


def read_inputs(root):
    folder = root / 'results/tables'
    archive = folder / 'extended_evaluation'
    descriptive = folder / DESCRIPTIVE
    features = read_table(descriptive, 'european_competition_features').set_index('league')
    if set(features.index) != set(EUROPE) or not features.index.is_unique or features.country.nunique() != 7:
        raise ValueError('Unexpected European feature sample')
    if not np.isfinite(features[list(PRIMARY)]).all().all():
        raise ValueError('Missing pre-test association features')
    forecast = read_table(archive, 'test_predictions_extended')
    forecast = forecast.loc[forecast.league.isin(EUROPE)].copy()
    for column in ('date', 'training_last_date'):
        forecast[column] = pd.to_datetime(forecast[column], errors='raise')
    metadata = ['date', 'observed_outcome', 'full_time_home_goals', 'full_time_away_goals', 'home_team', 'away_team']
    if (set(forecast.league) != set(EUROPE)
            or forecast[[*KEYS, *metadata, 'model']].isna().any().any()
            or forecast.duplicated([*KEYS, 'model']).any()
            or not forecast.groupby(KEYS).size().eq(3).all()
            or not forecast.groupby(KEYS)[metadata].nunique().eq(1).all().all()
            or not forecast.date.between('2025-07-01', '2026-06-30').all()
            or not forecast.training_last_date.lt(forecast.date).all()
            or not forecast.season.eq('2025/26').all()
            or not forecast.observed_outcome.isin(OUTCOMES).all()):
        raise ValueError('Invalid frozen European fixture metadata')
    valid = prediction_validity(forecast)
    if (not valid.equals(forecast.status.eq('ok'))
            or not forecast.status.isin(['ok', 'fit_failed', 'prediction_failed']).all()
            or not forecast.loc[~valid, 'error'].str.len().gt(0).all()):
        raise ValueError('Invalid or unexplained forecast statuses')
    selected = read_table(archive, 'selected_decay_parameters').set_index('league').loc[list(EUROPE)]
    if not selected.index.is_unique or not selected.selection_partition.eq('validation_2024_25').all():
        raise ValueError('Invalid frozen decay selection')
    np.testing.assert_allclose(selected.decay_xi, features.loc[list(EUROPE), 'selected_decay_xi'], atol=1e-14)
    models = sorted(set().union(*COMPARISONS.values()))
    counts = forecast.groupby(['league', 'model']).size().unstack()
    if sorted(counts.columns) != models:
        raise ValueError('Unexpected model configuration')
    np.testing.assert_array_equal(counts, np.broadcast_to(features.loc[counts.index, ['test_n']], counts.shape))
    for (league, model), group in forecast.groupby(['league', 'model']):
        xi = selected.loc[league, 'decay_xi'] if model == 'dixon_coles_weighted' else 0
        config = f'{model}_xi_{xi:g}' if model == 'dixon_coles_weighted' else model
        if not group.configuration.eq(config).all() or not np.isclose(group.decay_xi, xi, atol=1e-14, rtol=0).all():
            raise ValueError('Forecast differs from frozen validation configuration')
    return features.sort_index(), forecast, descriptive


def build_cohorts(features, forecast, descriptive):
    # Score archive rows once to recover baseline and candidate denominators.
    successful = forecast.loc[forecast.status.eq('ok')].copy()
    successful = successful.assign(**match_losses(successful.observed_outcome, successful[list(PROBABILITY_COLUMNS)]))
    common = successful.groupby(KEYS).size()
    common = common.index[common.eq(3)]
    cohorts = {}
    archived = read_table(descriptive, 'european_model_performance').set_index(
        ['sample', 'comparison', 'metric', 'league']).sort_index()
    reconciliation = []
    wide = successful.pivot(index=KEYS, columns='model', values=list(METRICS))
    for comparison, (baseline, candidate) in COMPARISONS.items():
        pairs, coverage = paired_loss_differences(forecast, baseline, candidate)
        keys = pd.MultiIndex.from_frame(pairs[KEYS])
        for metric in METRICS:
            for side, model in [('baseline', baseline), ('candidate', candidate)]:
                pairs[f'{metric}_{side}'] = wide.loc[keys, (metric, model)].to_numpy()
            np.testing.assert_allclose(pairs[f'{metric}_difference'],
                                       pairs[f'{metric}_baseline'] - pairs[f'{metric}_candidate'], atol=1e-15)
        for sample, rows in [('pairwise', pairs), ('three_model', pairs.loc[keys.isin(common)])]:
            cohorts[sample, comparison] = rows
            for metric in METRICS:
                for code, group in rows.groupby('league'):
                    series = group[[f'{metric}_baseline', f'{metric}_candidate', f'{metric}_difference']].mean()
                    reconciliation.append(dict(sample=sample, comparison=comparison, metric=metric,
                        league=code, n_common=len(group), baseline_loss=series.iloc[0],
                        candidate_loss=series.iloc[1], delta=series.iloc[2]))
            if sample == 'pairwise':
                np.testing.assert_array_equal(coverage.set_index('league').loc[features.index, 'paired_matches'],
                                               features[f'{comparison}_paired_matches'])
            else:
                np.testing.assert_array_equal(rows.groupby('league').size().loc[features.index],
                                               features.test_three_model_n)
    computed = pd.DataFrame(reconciliation).set_index(archived.index.names).sort_index()
    columns = ['n_common', 'baseline_loss', 'candidate_loss', 'delta']
    pd.testing.assert_frame_equal(computed[columns], archived[columns], check_dtype=False, atol=1e-13, rtol=0)
    for (sample, comparison), rows in cohorts.items():
        if comparison == 'B':
            zero = rows.league.isin(features.index[features.selected_decay_xi.eq(0)])
            if not rows.loc[zero, GAIN_COLUMNS].eq(0).all().all():
                raise ValueError(f'Zero decay gains must be zero on {sample}')
    pool = read_table(descriptive, 'european_pooled_descriptive_results')
    for row in pool.itertuples():
        data = cohorts[row.sample, row.comparison]
        point = effects(data, row.metric, row.weighting)
        np.testing.assert_allclose(
            [len(data), point['effect_estimate'], point['baseline_loss'], point['candidate_loss']],
            [row.n_common, row.delta, row.baseline_loss, row.candidate_loss], atol=1e-13, rtol=0,
        )
    if len(pool) != 16 or pool.duplicated(['sample', 'comparison', 'metric', 'weighting']).any():
        raise ValueError('Incomplete Task 12B pooled reconciliation')
    return cohorts


def effects(rows, metric, weighting):
    fields = [f'{metric}_{side}' for side in ('baseline', 'candidate', 'difference')]
    by_league = rows.groupby('league')[fields].mean()
    estimate = rows[fields].mean() if weighting == 'match_weighted' else by_league.mean()
    baseline, candidate, delta = estimate
    gains = by_league.iloc[:, -1]
    return dict(baseline_loss=baseline, candidate_loss=candidate, effect_estimate=delta,
                relative_improvement_pct=100 * delta / baseline,
                positive_competitions=int(gains.gt(0).sum()), negative_competitions=int(gains.lt(0).sum()),
                zero_competitions=int(gains.eq(0).sum()))


def performance_row(features, rows, draws, sample, comparison, metric, weighting, weeks,
                    league=None, test=False):
    index = METRICS.index(metric)
    if league is None:
        samples = pooled_draws(draws, weighting)[:, index]
        occupied = draws['occupied']
        estimand = 'pooled_mean_loss_difference'
    else:
        pos = draws['leagues'].index(league)
        samples = draws['sums'][:, pos, index] / draws['counts'][:, pos]
        occupied = draws['occupied'][[pos]]
        estimand = 'competition_mean_loss_difference'
    eligible = features.loc[rows.league.unique(), 'test_n'].sum()
    point = effects(rows, metric, weighting)
    stats = summarize_means(point['effect_estimate'], samples)
    if not test:
        stats.pop('p_value')
    synchronized = draws['synchronized']
    return dict(
        analysis_id=f'{sample}_{comparison}_{metric}_{league or weighting}_{weeks}w',
        estimand=estimand, sample=sample, comparison=comparison, metric=metric,
        outcome=f'{comparison}_{metric}_delta', league=league, weighting=weighting,
        inference_method='synchronized_calendar_block' if synchronized else 'within_competition_calendar_block',
        block_length_weeks=weeks, observation_count=len(rows), eligible_fixtures=eligible,
        coverage_pct=100 * len(rows) / eligible, n_competitions=rows.league.nunique(),
        n_occupied_blocks=int(occupied.sum()), min_competition_blocks=int(occupied.min()),
        n_calendar_blocks=draws['calendar_blocks'], seed=SEED, replications=len(samples),
        warning='fewer than 10 occupied blocks in at least one competition' if occupied.min() < 10 else '',
        **point, **interval(samples), **stats,
    )


def performance_analysis(features, cohorts):
    league_rows, pooled_rows, block_rows, sync_rows, sensitivity_rows = [], [], [], [], []
    association_draws = {}
    for (sample, comparison), rows in cohorts.items():
        draws = temporal_draws(rows)
        # Keep both metrics aligned to identical temporal resamples.
        association_draws[sample, comparison] = {
            metric: pd.DataFrame(draws['sums'][:, :, i] / draws['counts'], columns=draws['leagues'])
            for i, metric in enumerate(METRICS)
        }
        for metric in METRICS:
            for weight in POOL_WEIGHTS:
                pooled_rows.append(performance_row(features, rows, draws, sample, comparison,
                                                    metric, weight, 1, test=sample == 'pairwise'))
            for league, group in rows.groupby('league'):
                league_rows.append(performance_row(features, group, draws, sample, comparison,
                    metric, 'match_weighted', 1, league, test=sample == 'pairwise'))
        if sample != 'pairwise':
            continue
        for weeks in (1, 2, 4):
            stratified = draws if weeks == 1 else temporal_draws(rows, weeks)
            synchronized = temporal_draws(rows, weeks, synchronized=True)
            for metric in METRICS:
                for weight in POOL_WEIGHTS:
                    block_rows.append(performance_row(features, rows, stratified, sample, comparison, metric, weight, weeks))
                    sync_rows.append(performance_row(features, rows, synchronized, sample, comparison, metric, weight, weeks))
                for league, group in rows.groupby('league'):
                    block_rows.append(performance_row(features, group, stratified, sample, comparison,
                                                      metric, 'match_weighted', weeks, league))
        subsets = {'without_bundesliga': list(set(EUROPE) - {'D1'}),
                   'original_five': list(set(EUROPE) - set(ADDITIONS)), 'new_six': ADDITIONS}
        if comparison == 'B':
            subsets['positive_decay'] = features.index[features.selected_decay_xi.gt(0)]
        for label, codes in subsets.items():
            subset = rows.loc[rows.league.isin(codes)]
            subset_draws = temporal_draws(subset)
            for metric in METRICS:
                for weight in POOL_WEIGHTS:
                    sensitivity_rows.append(performance_row(features, subset, subset_draws, label,
                                                             comparison, metric, weight, 1))
    league_table, pooled_table = pd.DataFrame(league_rows), pd.DataFrame(pooled_rows)
    mask = league_table['sample'].eq('pairwise')
    league_table.loc[mask, 'testing_family'] = ('F5_competition_' + league_table.comparison + '_' + league_table.metric)[mask]
    mask = pooled_table['sample'].eq('pairwise')
    pooled_table.loc[mask, 'testing_family'] = (
        'secondary_pooled_' + pooled_table.weighting + '_' + pooled_table.metric)[mask]
    pooled_table.loc[mask & pooled_table.weighting.eq('match_weighted') & pooled_table.metric.eq('log_loss'),
                     'testing_family'] = 'F4_pooled_log_loss'
    return (league_table, pooled_table, pd.DataFrame(block_rows), pd.DataFrame(sync_rows),
            pd.DataFrame(sensitivity_rows), association_draws)


def association_rows(frame, draws=None, *, sample, bootstrap=False, conditional=False,
                     cluster=False, test=False, unit='competition', omit=None):
    rows = []
    for hypothesis, predictor, comparison, expected, tier in RELATIONSHIPS:
        if sample == 'positive_decay' and comparison != 'B':
            continue
        for metric in METRICS:
            outcome = f'{comparison}_{metric}_delta'
            x, y = frame[predictor].to_numpy(), frame[outcome].to_numpy()
            point = association_statistics(x, y)
            intercept = y.mean() - point['slope'] * x.mean()
            stats = {}
            if bootstrap:
                country = frame.country.to_numpy() if cluster else None
                method = 'country_cluster_bootstrap' if cluster else 'paired_competition_bootstrap'
                stats[method] = association_bootstrap(x, y, clusters=country)
            if conditional:
                y_draws = draws[comparison][metric].loc[:, frame.index].to_numpy()
                stats['conditional_calendar_week_bootstrap'] = association_statistics(x, y_draws)
            if not stats:
                stats['descriptive'] = {}
            permutation = permutation_test(x, y) if test else {}
            for method, replicates in stats.items():
                for statistic, estimate in point.items():
                    detail = interval(replicates[statistic]) if replicates else {}
                    direction = ('undefined' if not np.isfinite(estimate) else 'positive' if estimate > 0
                                 else 'negative' if estimate < 0 else 'zero')
                    warning = {
                        'paired_competition_bootstrap': 'small, deliberately selected sample; permutation requires exchangeability',
                        'country_cluster_bootstrap': 'seven clusters; interval may be unstable',
                        'conditional_calendar_week_bootstrap': 'fixed competitions and features; feature uncertainty not propagated',
                        'descriptive': 'country means change the unit of analysis' if unit == 'country' else '',
                    }[method]
                    rows.append(dict(
                        analysis_id=f'{sample}_{hypothesis}_{metric}_{statistic}_{method}_{omit or "none"}',
                        estimand='association_among_country_means' if unit == 'country' else 'cross_competition_association',
                        sample=sample, unit=unit, omitted=omit, hypothesis=hypothesis, tier=tier,
                        predictor=predictor, outcome=outcome, comparison=comparison, metric=metric,
                        statistic=statistic, inference_method=method, observation_count=len(frame),
                        effect_estimate=float(estimate), intercept=float(intercept),
                        r_squared=float(point['pearson'] ** 2), expected_direction=expected,
                        observed_direction=direction, agrees_with_hypothesis=direction == expected,
                        seed=SEED if replicates else None, replications=BOOTSTRAP if replicates else 0,
                        n_country_clusters=frame.country.nunique() if cluster else None,
                        warning=warning, **detail,
                        **{key: value for key, value in permutation.items() if key.startswith('permutation_')},
                        p_value=permutation.get(statistic, np.nan),
                    ))
    return pd.DataFrame(rows)


def add_omission_change(rows, main):
    points = main.set_index(['hypothesis', 'metric', 'statistic']).effect_estimate
    keys = ['hypothesis', 'metric', 'statistic']
    rows = rows.join(points.rename('full_sample_estimate'), on=keys)
    rows['change'] = rows.effect_estimate - rows.full_sample_estimate
    rows['sign_flip'] = (rows.effect_estimate * rows.full_sample_estimate).lt(0)
    return rows


def association_analysis(features, draws, cohorts):
    def for_sample(sample):
        frame = features.copy()
        for comparison in COMPARISONS:
            means = cohorts[sample, comparison].groupby('league')[GAIN_COLUMNS].mean()
            for metric in METRICS:
                frame[f'{comparison}_{metric}_delta'] = means[f'{metric}_difference']
        return frame

    paired = for_sample('pairwise')
    matched_draws = {comparison: draws['pairwise', comparison] for comparison in COMPARISONS}
    main = association_rows(paired, sample='all_11', bootstrap=True, test=True)
    tested = main.statistic.ne('slope')
    main.loc[tested, 'testing_family'] = (
        'secondary_association_' + main.comparison + '_' + main.metric + '_' + main.statistic)[tested]
    log_pearson = main.metric.eq('log_loss') & main.statistic.eq('pearson')
    main.loc[log_pearson & main.hypothesis.eq('H1'), 'testing_family'] = 'F1_primary_low_score_frequency'
    main.loc[log_pearson & main.comparison.eq('A') & main.hypothesis.ne('H1'),
             'testing_family'] = 'F2_secondary_A_log_loss'
    main.loc[log_pearson & main.comparison.eq('B'), 'testing_family'] = 'F3_temporal_weighting_associations'
    conditional = association_rows(paired, matched_draws, sample='all_11', conditional=True)
    common = for_sample('three_model')
    robust = {
        'all_11': paired, 'without_bundesliga': paired.drop('D1'),
        'original_five': paired.loc[~paired.index.isin(ADDITIONS)],
        'new_six': paired.loc[paired.index.isin(ADDITIONS)],
        'three_model': common,
    }
    subsets = []
    for name, group in robust.items():
        cohort = 'three_model' if name == 'three_model' else 'pairwise'
        relevant_draws = {comparison: draws[cohort, comparison] for comparison in COMPARISONS}
        subsets.append(association_rows(group, relevant_draws, sample=name, bootstrap=True, conditional=True))
    loo = pd.concat([association_rows(paired.drop(code), sample='leave_one_competition_out', omit=code)
                     for code in paired.index], ignore_index=True)
    loco = pd.concat([association_rows(paired.loc[paired.country.ne(country)],
                                      sample='leave_one_country_out', omit=country)
                      for country in sorted(paired.country.unique())], ignore_index=True)
    goals = [f'{comparison}_{metric}_delta' for comparison in COMPARISONS for metric in METRICS]
    country_means = paired.groupby('country')[[*PRIMARY, *goals]].mean()
    countries = association_rows(country_means, sample='seven_country_means', unit='country')
    countries['country_membership'] = ', '.join(country_means.index)
    cluster = association_rows(paired, sample='all_11', bootstrap=True, cluster=True)
    weighting = pd.concat([
        main.loc[main.comparison.eq('B')].drop(columns=['p_value', 'testing_family']),
        conditional.loc[conditional.comparison.eq('B')],
        association_rows(paired.loc[paired.selected_decay_xi.gt(0)], matched_draws,
                         sample='positive_decay', bootstrap=True, conditional=True),
    ], ignore_index=True)
    return (main, conditional, pd.concat(subsets, ignore_index=True), add_omission_change(loo, main),
            countries, country_means, cluster, add_omission_change(loco, main), weighting)


def apply_holm(*tables):
    all_tests = []
    for table in tables:
        tested = table.loc[table.testing_family.notna()].copy()
        for family, group in tested.groupby('testing_family'):
            p = group.p_value.to_numpy()
            if not np.isfinite(p).all():
                raise ValueError(f'Undefined primary-cohort test in {family}')
            adjusted = holm_adjust(p)
            table.loc[group.index, 'p_value_holm'] = adjusted
            table.loc[group.index, 'family_size'] = len(group)
        all_tests.append(table.loc[tested.index])
    columns = ['analysis_id', 'estimand', 'sample', 'league', 'comparison', 'metric', 'hypothesis',
               'predictor', 'outcome', 'statistic', 'observation_count', 'inference_method',
               'effect_estimate', 'p_value', 'p_value_holm', 'testing_family', 'family_size']
    summary = pd.concat(all_tests, ignore_index=True).reindex(columns=columns)
    summary['alpha'] = .05
    summary['holm_below_alpha'] = summary.p_value_holm.lt(.05)
    return summary.sort_values(['testing_family', 'analysis_id'])


def coverage_diagnostics(forecast, cohorts):
    rows = []
    basic = forecast.loc[forecast.model.eq('poisson'), [*KEYS, 'date', 'observed_outcome',
        'home_team', 'away_team', 'full_time_home_goals', 'full_time_away_goals']].copy()
    basic['total_goals'] = basic.full_time_home_goals + basic.full_time_away_goals
    basic['four_scoreline'] = basic.full_time_home_goals.le(1) & basic.full_time_away_goals.le(1)
    basic['month'] = basic.date.dt.strftime('%Y-%m')
    for (league, model), group in forecast.groupby(['league', 'model']):
        failed = group.loc[group.status.ne('ok')]
        rows.append(dict(record_type='model_summary', league=league, model=model, sample='eligible',
                         observation_count=len(group), n_successful=len(group)-len(failed),
                         n_missing=len(failed), coverage_pct=100*(len(group)-len(failed))/len(group),
                         failed_fit_dates=failed.loc[failed.status.eq('fit_failed'), 'date'].nunique()))
        for (day, status, error), events in failed.groupby(['date', 'status', 'error']):
            rows.append(dict(record_type='failure_by_date', league=league, model=model, sample='eligible',
                             date=day.date(), status=status, reason=error, observation_count=len(events)))
    for (sample, comparison), pair in cohorts.items():
        ids = pd.MultiIndex.from_frame(pair[KEYS])
        included = pd.MultiIndex.from_frame(basic[KEYS]).isin(ids)
        joined = basic.assign(included=included)
        for league, group in joined.groupby('league'):
            for membership, subset in [('eligible', group), ('included', group[group.included]),
                                       ('excluded', group[~group.included])]:
                info = dict(league=league, sample=sample, comparison=comparison, membership=membership)
                rows.append(dict(record_type='cohort_composition', observation_count=len(subset),
                    n_eligible=len(group), n_included=int(group.included.sum()),
                    coverage_pct=100*group.included.mean(), mean_total_goals=subset.total_goals.mean(),
                    four_scoreline_pct=100*subset.four_scoreline.mean(), **info,
                    **{f'observed_{o}_pct': 100*subset.observed_outcome.eq(o).mean() for o in OUTCOMES}))
                for dimension in ('month', 'observed_outcome', 'home_team', 'away_team'):
                    for category, count in subset[dimension].value_counts().items():
                        rows.append(dict(record_type='cohort_category', dimension=dimension, category=category,
                                         observation_count=count, **info))
        # Fixture-level records make the available-case exclusions reproducible.
        missing = joined.loc[~joined.included].drop(columns='included')
        rows.extend(missing.assign(record_type='excluded_fixture', sample=sample,
                                   comparison=comparison, membership='excluded').to_dict('records'))
    return pd.DataFrame(rows)


def run_european_inference(root: Path):
    start = perf_counter()
    if not (root / 'docs/study_2_inference_protocol.md').is_file():
        raise FileNotFoundError('Study 2 inference protocol is required before execution')
    features, forecasts, reference = read_inputs(root)
    cohorts = build_cohorts(features, forecasts, reference)
    league, pooled, blocks, synchronized, subset_pooled, draws = performance_analysis(features, cohorts)
    main, conditional, subsets, loo, country, country_means, cluster, loco, weighting = association_analysis(
        features, draws, cohorts)
    intervals = main.drop(columns=[c for c in main if c.startswith(('p_value', 'permutation_'))])
    corrections = apply_holm(main, pooled, league)
    sample_summary = features.reset_index()[['league', 'country', 'competition', 'group', 'n_matches',
        'test_n', 'A_paired_matches', 'B_paired_matches', 'test_three_model_n', 'selected_decay_xi',
        'poisson_n_successful', 'dixon_coles_n_successful', 'dixon_coles_weighted_n_successful']]
    sample_summary['analysis_id'] = 'frozen_european_sample'
    sample_summary['sample'] = 'all_11'
    for pair in COMPARISONS:
        sample_summary[f'{pair}_pair_coverage_pct'] = 100 * sample_summary[f'{pair}_paired_matches'] / sample_summary.test_n
    sample_summary['three_model_coverage_pct'] = 100 * sample_summary.test_three_model_n / sample_summary.test_n
    practical = pooled.copy()
    coverage = coverage_diagnostics(forecasts, cohorts)
    tables = dict(
        inference_sample_summary=sample_summary, competition_level_inference=league,
        pooled_model_inference=pooled, cross_league_association_inference=main,
        association_bootstrap_intervals=intervals, conditional_association_uncertainty=conditional,
        multiple_comparison_adjustments=corrections, block_length_sensitivity=blocks,
        synchronized_block_sensitivity=synchronized,
        competition_subset_sensitivity=pd.concat([subsets, subset_pooled], ignore_index=True),
        leave_one_competition_out_inference=loo,
        country_level_inference=pd.concat([country.assign(record_type='association'),
            country_means.reset_index().assign(record_type='country_mean', unit='country')], ignore_index=True),
        country_cluster_bootstrap=cluster, leave_one_country_out=loco,
        prediction_coverage_diagnostics=coverage, temporal_weighting_sensitivity=weighting,
        practical_predictive_improvements=practical,
    )
    out = root / 'results/tables' / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    for name, records in tables.items():
        records.to_csv(out / f'{name}.csv', index=False)
    metadata = dict(
        analysis_seconds=round(perf_counter()-start, 3), python=platform.python_version(),
        dependencies={name: version(name) for name in ('numpy', 'pandas', 'scipy', 'matplotlib', 'nbformat', 'penaltyblog')},
        bootstrap_seed=SEED, permutation_seed=SEED+1, bootstrap_replications=BOOTSTRAP,
    )
    (out / 'execution_metadata.json').write_text(json.dumps(metadata, indent=2)+'\n')
    return tables
