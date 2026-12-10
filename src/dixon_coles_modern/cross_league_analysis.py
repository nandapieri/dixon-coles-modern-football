"""Descriptive associations between frozen league profiles and forecast gains."""
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluation import PROBABILITY_COLUMNS, evaluation_summary
from .extended_evaluation import COMPETITIONS, SCORELINES, SCORE_COLUMNS
from .extended_results import paired_metrics, low_score_statistics
from .scoring_profiles import ORIGINAL

TEST_START = pd.Timestamp('2025-07-01')
PRIMARY = (
    'avg_total_goals', 'dc_low_score_pct', 'validation_dc_rho_median',
    'validation_dc_rho_median_abs', 'validation_poisson_mae', 'validation_poisson_abs_contrast',
)
SUPPLEMENTARY = (
    'avg_home_goals', 'avg_away_goals', 'draw_pct', 'under_2_5_pct', 'score_0_0_pct',
    'score_1_0_pct', 'score_0_1_pct', 'score_1_1_pct',
)
TEMPORAL = (
    'selected_decay_xi', 'half_life_days', 'validation_weighting_log_loss_gain',
    'validation_rho_shift', 'test_weighting_mae_gain',
)
REGRESSIONS = (PRIMARY[0], PRIMARY[1], PRIMARY[3], PRIMARY[4])
OUTCOMES = tuple(f'{pair}_{metric}_delta' for pair in ('A', 'B') for metric in ('log_loss', 'rps'))
CASE = ('ARG', 'SP2', 'I2', 'SP1', 'D1')
COVERAGE = ('poisson_coverage_pct', 'dixon_coles_coverage_pct', 'A_pair_coverage_pct',
            'dc_minus_poisson_coverage_pp')


def valid_pairs(x, y):
    data = pd.DataFrame({'x': x, 'y': y}).replace([np.inf, -np.inf], np.nan)
    return data.dropna()


def association(x, y):
    data = valid_pairs(x, y)
    result = dict(n=len(data), pearson=np.nan, spearman=np.nan, status='ok')
    if len(data) < 3 or data.nunique().min() < 2:
        result['status'] = 'insufficient observations' if len(data) < 3 else 'constant variable'
        return result
    result['pearson'] = data.x.corr(data.y)
    ranks = data.rank(method='average')
    result['spearman'] = ranks.x.corr(ranks.y)
    for name in ('pearson', 'spearman'):
        result[f'{name}_direction'] = ('positive' if result[name] > 0 else
                                       'negative' if result[name] < 0 else 'zero')
    return result


def associations(frame, predictors, outcomes=OUTCOMES):
    return pd.DataFrame([dict(predictor=x, outcome=y, **association(frame[x], frame[y]))
                         for x in predictors for y in outcomes])


def descriptive_regressions(frame, predictors=REGRESSIONS):
    rows = []
    for name in predictors:
        data = valid_pairs(frame[name], frame.A_log_loss_delta)
        slope = intercept = r_squared = np.nan
        status = association(data.x, data.y)['status']
        if status == 'ok':
            slope, intercept = np.polyfit(data.x, data.y, 1)
            r_squared = data.x.corr(data.y)**2
        rows.append(dict(predictor=name, outcome='A_log_loss_delta', n=len(data),
                         slope=slope, intercept=intercept, r_squared=r_squared, status=status))
    return pd.DataFrame(rows)


def poisson_residuals(residuals):
    """Signed scoreline discrepancies in order 00, 10, 01, 11."""
    values = np.asarray(residuals)
    if values.shape != (4,):
        raise ValueError('Expected four residuals')
    contrast = float(values @ np.array([1, -1, -1, 1]) / 4)
    return dict(zip(('r00', 'r10', 'r01', 'r11'), values), mae=np.abs(values).mean(),
                rmse=np.sqrt(np.square(values).mean()), combined=values.sum(),
                contrast=contrast, abs_contrast=abs(contrast))


def summarize_rho(fits):
    good = fits.loc[fits.fit_status.eq('ok') & fits.rho.notna()]
    if good.date.duplicated().any():
        raise ValueError('Rho summary requires distinct fit dates')
    values = good.rho
    return dict(rho_median=values.median(), rho_median_abs=values.abs().median(),
                rho_iqr=values.quantile(.75)-values.quantile(.25),
                rho_negative_share=values.lt(0).mean(), rho_positive_share=values.gt(0).mean(),
                rho_fit_n=len(values))


def named_values(target, prefix, values):
    target.update({f'{prefix}_{name}': value for name, value in values.items()})


def validation_context(root, replay, selected, rho_history):
    from .models import ModelSpec, read_predictions
    archive = read_predictions(root / 'data/processed/multi_league_validation_predictions.csv')
    _, added, _, _ = pd.read_pickle(root / 'data/processed/extended_evaluation_cache/run_complete.pkl')
    rows = []
    for league in COMPETITIONS:
        xi = selected.loc[league, 'decay_xi']
        weighted = ModelSpec('dixon_coles_weighted', xi).name
        old = archive.loc[archive.league.eq(league)] if league in ORIGINAL else added[league][0]
        old = old.loc[old.configuration.isin(('poisson', 'dixon_coles', weighted))]
        if not old.date.lt(TEST_START).all():
            raise ValueError('Validation reference includes test dates')
        # The complete Task 11 candidate-grid cohort supplies the validation gains.
        grid_reference = archive.loc[archive.league.eq(league)] if league in ORIGINAL else added[league][0]
        metrics, ids = evaluation_summary(grid_reference)
        metrics = metrics.set_index('configuration')
        forecasts, replayed_fits, error = replay[league]
        poisson = forecasts.loc[forecasts.configuration.eq('poisson') & forecasts.match_id.isin(ids)]
        if len(poisson) != len(ids) or not poisson.status.eq('ok').all():
            raise ValueError('Validation exact-score sample differs from archived grid cohort')
        residuals = [float((poisson.full_time_home_goals.eq(h) & poisson.full_time_away_goals.eq(a)).mean())
                     - poisson[column].mean() for (h, a), column in zip(SCORELINES, SCORE_COLUMNS)]
        row = dict(league=league, validation_common_n=len(ids),
                   validation_weighting_log_loss_gain=metrics.loc['dixon_coles','log_loss']-metrics.loc[weighted,'log_loss'],
                   validation_weighting_rps_gain=metrics.loc['dixon_coles','rps']-metrics.loc[weighted,'rps'],
                   validation_replay_max_probability_difference=error,
                   validation_rho_source='verified original replay' if league in ORIGINAL else 'Task 11 cache')
        named_values(row, 'validation_poisson', poisson_residuals(residuals))
        fits = replayed_fits if league in ORIGINAL else rho_history.loc[
            rho_history.league.eq(league) & rho_history.phase.eq('validation')]
        for prefix, config in [('validation_dc', 'dixon_coles'), ('validation_weighted', weighted)]:
            named_values(row, prefix, summarize_rho(fits.loc[fits.configuration.eq(config)]))
        row['validation_rho_shift'] = row['validation_weighted_rho_median']-row['validation_dc_rho_median']
        if xi == 0:
            row['validation_zero_decay_max_difference'] = verify_zero_decay(old)
        rows.append(row)
    return pd.DataFrame(rows)


def verify_zero_decay(frame):
    left = frame.loc[frame.model.eq('dixon_coles')].set_index('match_id').sort_index()
    right = frame.loc[frame.model.eq('dixon_coles_weighted')].set_index('match_id').sort_index()
    if not left.index.equals(right.index) or not left.status.eq(right.status).all():
        raise ValueError('Zero-decay fixtures or statuses differ')
    ok = left.status.eq('ok')
    columns = [c for c in (*PROBABILITY_COLUMNS, *SCORE_COLUMNS) if c in frame]
    difference = np.max(np.abs(left.loc[ok, columns] - right.loc[ok, columns]).to_numpy())
    if not np.isfinite(difference) or difference > 1e-8:
        raise ValueError('Zero-decay predictions disagree')
    return float(difference)


def redistribution(predictions, saved):
    calculated = low_score_statistics(predictions)
    key = ['league', 'model', 'variant', 'scoreline']
    pd.testing.assert_frame_equal(calculated.set_index(key).sort_index(),
                                  saved.set_index(key).sort_index(),
                                  check_dtype=False, atol=1e-13, rtol=1e-12)
    values = ['observed_frequency', 'mean_predicted_probability', 'absolute_gap', 'signed_gap',
              'expected_count', 'observed_count', 'n_common']
    rows = []
    for league, group in calculated.groupby('league'):
        for score, subset in group.groupby('scoreline'):
            row = dict(league=league, scoreline=score)
            for record in subset.itertuples():
                model = {'poisson':'poisson','dixon_coles':'dc','dixon_coles_weighted':'weighted'}[record.model]
                label = model if record.variant == 'fitted_model' else f'{model}_rho_off'
                named_values(row, label, {field: getattr(record, field) for field in values})
            row['dc_absolute_gap_gain'] = row['poisson_absolute_gap']-row['dc_absolute_gap']
            row['weighting_absolute_gap_gain'] = row['dc_absolute_gap']-row['weighted_absolute_gap']
            for model in ('dc', 'weighted'):
                row[f'{model}_isolated_probability_change'] = (
                    row[f'{model}_mean_predicted_probability']-row[f'{model}_rho_off_mean_predicted_probability'])
            if score == 'combined' and max(abs(row[f'{m}_isolated_probability_change']) for m in ('dc','weighted')) > 1e-12:
                raise ValueError('Rho correction changed combined low-score mass')
            rows.append(row)
    return pd.DataFrame(rows)


def competition_rows(root, replay):
    folder = root / 'results/tables/extended_evaluation'
    def read(name, **kwargs):
        return pd.read_csv(folder / f'{name}.csv', float_precision='round_trip', **kwargs)
    pretest = pd.read_csv(root / 'results/tables/scoring_profiles_pretest.csv').set_index('league')
    if not pd.to_datetime(pretest.last_date).lt(TEST_START).all():
        raise ValueError('Task 10 profile extends into test')
    profile = pretest.loc[list(COMPETITIONS), ['country','competition','n_matches', *PRIMARY[:2], *SUPPLEMENTARY]].copy()
    reference = read('cross_league_model_summary').set_index('league')
    selected = read('selected_decay_parameters').set_index('league')
    rho = read('rho_fit_history', parse_dates=['date'])
    forecast = read('test_predictions_extended', parse_dates=['date', 'training_last_date'])
    if (set(forecast.league) != set(COMPETITIONS) or not forecast.date.ge(TEST_START).all()
            or not forecast.date.lt('2026-07-01').all()
            or not forecast.training_last_date.lt(forecast.date).all()
            or forecast.duplicated(['league', 'match_id', 'model']).any()
            or not forecast.groupby(['league', 'match_id']).size().eq(3).all()):
        raise ValueError('Invalid test fixture cohort')
    paired = paired_metrics(forecast)
    keys = ['league', 'comparison', 'metric']
    pd.testing.assert_frame_equal(paired.set_index(keys).sort_index(),
                                  read('pairwise_performance_differences').set_index(keys).sort_index(),
                                  check_dtype=False, atol=1e-13, rtol=1e-12)
    move = redistribution(forecast, read('low_score_diagnostics'))
    columns = ['test_n','n_common','selected_decay_xi','half_life_days','A_paired_matches',
               'B_paired_matches','poisson_coverage_pct','dixon_coles_coverage_pct',
               'dixon_coles_weighted_coverage_pct', *OUTCOMES,
               *(name.replace('_delta','_relative_pct') for name in OUTCOMES)]
    frame = profile.join(reference[columns]).join(validation_context(root, replay, selected, rho).set_index('league'))
    frame['validation_dc_abs_median_rho'] = frame.validation_dc_rho_median.abs()
    frame['group'] = ['original' if league in ORIGINAL else 'additional' for league in frame.index]
    frame['A_pair_coverage_pct'] = 100 * frame.A_paired_matches / frame.test_n
    frame['B_pair_coverage_pct'] = 100 * frame.B_paired_matches / frame.test_n
    frame['dc_minus_poisson_coverage_pp'] = frame.dixon_coles_coverage_pct-frame.poisson_coverage_pct
    supplement = []
    for league, rows in forecast.groupby('league'):
        metrics, ids = evaluation_summary(rows)
        metrics = metrics.set_index('model')
        row = dict(league=league, test_three_model_n=len(ids))
        for pair, base, candidate in [('A','poisson','dixon_coles'), ('B','dixon_coles','dixon_coles_weighted')]:
            for metric in ('log_loss','rps'):
                row[f'three_{pair}_{metric}_delta'] = metrics.loc[base,metric]-metrics.loc[candidate,metric]
        if selected.loc[league,'decay_xi'] == 0:
            row['test_zero_decay_max_difference'] = verify_zero_decay(rows)
        for label, model in [('test_dc','dixon_coles'),('test_weighted','dixon_coles_weighted')]:
            fits = rho.loc[rho.league.eq(league) & rho.model.eq(model) & rho.phase.eq('test')
                           & rho.archive_verified]
            named_values(row, label, summarize_rho(fits))
        gaps = move.loc[move.league.eq(league)].set_index('scoreline')
        singles = gaps.loc[['0-0','1-0','0-1','1-1']]
        named_values(row, 'test_poisson', poisson_residuals(singles.poisson_signed_gap))
        row['test_dc_mae_gain'] = singles.dc_absolute_gap_gain.mean()
        row['test_weighting_mae_gain'] = singles.weighting_absolute_gap_gain.mean()
        row['test_low_score_n'] = gaps.poisson_n_common.iloc[0]
        row['test_rho_shift'] = row['test_weighted_rho_median']-row['test_dc_rho_median']
        supplement.append(row)
    return frame.join(pd.DataFrame(supplement).set_index('league')).reset_index(), move


def run_cross_league(root: Path, replay):
    frame, move = competition_rows(root, replay)
    if len(frame) != 12 or frame[list(PRIMARY)].isna().any().any():
        raise ValueError('Expected all twelve competitions with complete primary features')
    main = associations(frame, (*PRIMARY, *SUPPLEMENTARY)).assign(sample='all_12', period='pretest')
    positive = frame.loc[frame.selected_decay_xi.gt(0)]
    temporal = associations(positive, (*PRIMARY, *TEMPORAL[:-1]), OUTCOMES[2:]).assign(
        sample='positive_decay', period='pretest')
    retrospective = associations(frame, ('test_dc_rho_median','test_dc_rho_median_abs',
        'test_poisson_mae','test_poisson_abs_contrast','test_weighting_mae_gain','test_rho_shift')).assign(
        sample='all_12', period='retrospective_test')
    samples = {
        'all_12': frame, 'without_argentina': frame.loc[frame.league.ne('ARG')],
        'without_bundesliga': frame.loc[frame.league.ne('D1')],
        'without_both': frame.loc[~frame.league.isin(['ARG','D1'])],
        'additional_only': frame.loc[frame.group.eq('additional')],
    }
    sensitivity = pd.concat([
        associations(group, PRIMARY, OUTCOMES).assign(sample=name, comparison_sample='pairwise')
        for name, group in samples.items()
    ] + [associations(frame, PRIMARY, [f'three_{o}' for o in OUTCOMES]).assign(
        sample='all_12', comparison_sample='three_model').assign(outcome=lambda t:t.outcome.str.removeprefix('three_'))],
        ignore_index=True)
    full = main.loc[main.outcome.eq(OUTCOMES[0])].set_index('predictor')
    leaving = pd.concat([
        associations(frame.loc[frame.league.ne(league)], PRIMARY, OUTCOMES[:1]).assign(excluded=league)
        for league in frame.league
    ], ignore_index=True)
    for method in ('pearson', 'spearman'):
        leaving[f'{method}_change'] = leaving[method]-leaving.predictor.map(full[method])
        leaving[f'{method}_sign_flip'] = (leaving[method]*leaving.predictor.map(full[method])).lt(0)
    coverage = associations(frame, COVERAGE, OUTCOMES).merge(
        associations(frame, COVERAGE, [f'three_{o}' for o in OUTCOMES]).assign(
            outcome=lambda t:t.outcome.str.removeprefix('three_')),
        on=['predictor','outcome'], suffixes=('_pairwise','_three_model'))
    for league in frame.itertuples():
        # Include the observed coverage data in the competition features table.
        if league.A_pair_coverage_pct > 100:
            raise ValueError('Invalid common prediction coverage')
    countries = frame.groupby('country')[[*PRIMARY, *OUTCOMES]].mean().reset_index()
    counts = frame.groupby('country').size()
    country_associations = associations(countries, PRIMARY).assign(record_type='association')
    countries['n_competitions'] = countries.country.map(counts)
    country_table = pd.concat([countries.assign(record_type='country_mean'), country_associations], ignore_index=True)
    case = frame.set_index('league').loc[list(CASE)].reset_index()
    tables = dict(competition_explanatory_features=frame,
                  cross_league_associations=pd.concat([main, temporal, retrospective], ignore_index=True),
                  descriptive_regression_results=descriptive_regressions(frame), sensitivity_analysis=sensitivity,
                  leave_one_competition_out=leaving, coverage_sensitivity=coverage,
                  country_level_sensitivity=country_table, low_score_redistribution=move, argentina_case_study=case)
    out = root / 'results/tables/cross_league_analysis'
    out.mkdir(parents=True, exist_ok=True)
    for name, records in tables.items():
        records.to_csv(out / f'{name}.csv', index=False)
    return tables
