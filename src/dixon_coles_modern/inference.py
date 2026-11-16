"""Inference on frozen forecasts only: paired calendar-week block bootstrap."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .audit import markdown_table, sha256
from .evaluation import OUTCOMES, PROBABILITY_COLUMNS, check_probabilities, score_inputs
from .models import e0_output_hashes, input_hashes, read_predictions

LEAGUES = ('E0', 'SP1', 'D1', 'I1', 'F1')
COMPARISONS = {
    'A': ('poisson', 'dixon_coles'),
    'B': ('dixon_coles', 'dixon_coles_weighted'),
}
N_BOOTSTRAP = 5000
SEED = 20261113


def prediction_validity(frame: pd.DataFrame) -> pd.Series:
    """No clipping, imputation or substitution; failed statuses remain unavailable."""
    probabilities = frame.loc[:, list(PROBABILITY_COLUMNS)].to_numpy(dtype=float)
    valid = (np.isfinite(probabilities).all(axis=1)
             & ((probabilities >= 0) & (probabilities <= 1)).all(axis=1)
             & np.isclose(probabilities.sum(axis=1), 1, atol=1e-10, rtol=0)
             & frame.status.eq('ok').to_numpy())
    return pd.Series(valid, index=frame.index)


def match_losses(outcomes, probabilities) -> dict[str, np.ndarray]:
    """Per-match versions of the existing natural-log loss and normalized H/D/A RPS."""
    labels, probabilities = score_inputs(outcomes, probabilities)
    with np.errstate(divide='ignore'):
        ll = -np.log(probabilities[np.arange(len(labels)), labels])
    cumulative = np.cumsum(probabilities, axis=1)[:, :2] - np.cumsum(np.eye(3)[labels], axis=1)[:, :2]
    return {'log_loss': ll, 'rps': (cumulative ** 2).sum(axis=1) / 2}


def calendar_weeks(dates: pd.Series) -> pd.Series:
    """Monday-through-Sunday blocks, identified by full Monday date (including year)."""
    values = pd.to_datetime(dates, errors='raise')
    if values.isna().any():
        raise ValueError('Missing match date cannot be assigned a week')
    return values.dt.to_period('W-SUN').dt.start_time


def paired_loss_differences(predictions: pd.DataFrame, baseline: str,
                            candidate: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Outer-match fixtures, retain pairwise valid cases, and account for exclusions."""
    if predictions.duplicated(['league', 'match_id', 'model']).any():
        raise ValueError('Duplicate match-model observations')
    left = predictions[predictions.model.eq(baseline)].copy()
    right = predictions[predictions.model.eq(candidate)].copy()
    for table in (left, right):
        table['valid'] = prediction_validity(table)
    fields = ['league', 'match_id', 'date', 'observed_outcome', 'valid', *PROBABILITY_COLUMNS]
    matched = left[fields].merge(right[fields], on=['league', 'match_id'], how='outer',
                                 suffixes=('_baseline', '_candidate'), validate='one_to_one')
    both = matched.date_baseline.notna() & matched.date_candidate.notna()
    if ((matched.loc[both, 'date_baseline'] != matched.loc[both, 'date_candidate']).any()
            or (matched.loc[both, 'observed_outcome_baseline'] != matched.loc[both, 'observed_outcome_candidate']).any()):
        raise ValueError('Inconsistent match dates or observed outcomes across paired models')
    base_valid = matched.valid_baseline.eq(True)
    cand_valid = matched.valid_candidate.eq(True)
    keep = base_valid & cand_valid
    coverage = []
    for league, indices in matched.groupby('league').groups.items():
        available = keep.loc[indices]
        coverage.append(dict(league=league, baseline=baseline, candidate=candidate,
            total_eligible_fixtures=len(indices), paired_matches=int(available.sum()),
            excluded_matches=int((~available).sum()), coverage_pct=100 * available.mean(),
            baseline_missing_or_invalid=int((~base_valid.loc[indices]).sum()),
            candidate_missing_or_invalid=int((~cand_valid.loc[indices]).sum()),
            both_missing_or_invalid=int((~base_valid.loc[indices] & ~cand_valid.loc[indices]).sum())))
    selected = matched.loc[keep].copy()
    if selected.empty:
        raise ValueError('No valid paired predictions')
    result = selected[['league', 'match_id']].copy()
    result['date'] = selected.date_baseline
    result['observed_outcome'] = selected.observed_outcome_baseline
    result['week_start'] = calendar_weeks(result.date)
    baseline_loss = match_losses(selected.observed_outcome_baseline,
        selected[[f'{c}_baseline' for c in PROBABILITY_COLUMNS]])
    candidate_loss = match_losses(selected.observed_outcome_candidate,
        selected[[f'{c}_candidate' for c in PROBABILITY_COLUMNS]])
    for metric in ('log_loss', 'rps'):
        difference = baseline_loss[metric] - candidate_loss[metric]
        if not np.isfinite(difference).all():
            raise ValueError('Nonfinite paired loss: bootstrap is undefined; no clipping or deletion permitted')
        result[f'{metric}_difference'] = difference
    return result.sort_values(['league', 'date', 'match_id']).reset_index(drop=True), pd.DataFrame(coverage)


def bootstrap_distribution(pairs: pd.DataFrame, value_column: str,
                           n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED) -> np.ndarray:
    """Resample all match differences in entire occupied weeks, within each league.

    A league contributes its original number of occupied paired-match weeks in
    every draw. Block sums/counts are sufficient statistics for the match-weighted
    mean; this is exactly equivalent to copying every matched observation in each
    sampled block. Replicate match counts can vary with unequal block sizes.
    """
    if n_bootstrap < 2 or pairs.empty:
        raise ValueError('At least two replications and nonempty paired data are required')
    values = pairs[value_column].to_numpy(dtype=float)
    if not np.isfinite(values).all() or pairs[['league', 'week_start']].isna().any().any():
        raise ValueError('Bootstrap requires finite differences and complete block identifiers')
    if pairs[['league', 'week_start']].drop_duplicates().groupby('league').size().lt(2).any():
        raise ValueError('At least two occupied weeks per league are required')
    rng = np.random.default_rng(seed)
    total_loss = np.zeros(n_bootstrap)
    total_matches = np.zeros(n_bootstrap, dtype=int)
    for _, league in pairs.groupby('league', sort=True):
        blocks = league.groupby('week_start', sort=True)[value_column].agg(['sum', 'count'])
        draws = rng.integers(0, len(blocks), size=(n_bootstrap, len(blocks)))
        total_loss += blocks['sum'].to_numpy()[draws].sum(axis=1)
        total_matches += blocks['count'].to_numpy()[draws].sum(axis=1)
    return total_loss / total_matches


def centered_p_value(observed_mean: float, bootstrap_means) -> float:
    """Two-sided null test after subtracting the observed mean, with +1 correction.

    Subtracting observed_mean from each original match difference before drawing
    gives exactly bootstrap_mean - observed_mean even with variable block sizes.
    Pooled centering uses the global match-weighted mean, not separate league
    means, so the null constrains only the pooled mean and retains heterogeneity.
    """
    samples = np.asarray(bootstrap_means, dtype=float)
    if samples.ndim != 1 or not len(samples) or not np.isfinite(samples).all() or not np.isfinite(observed_mean):
        raise ValueError('Finite nonempty bootstrap means required')
    null = samples - observed_mean
    # Tiny tolerance includes ties affected only by floating-point subtraction.
    threshold = abs(observed_mean) - 1e-14 * max(1, abs(observed_mean))
    return float((1 + np.count_nonzero(np.abs(null) >= threshold)) / (len(samples) + 1))


def block_bootstrap(pairs: pd.DataFrame, metric: str,
                    n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED) -> dict:
    column = f'{metric}_difference'
    observed = float(pairs[column].mean())  # Every eligible match contributes equally.
    means = bootstrap_distribution(pairs, column, n_bootstrap, seed)
    lower, upper = np.quantile(means, [.025, .975], method='linear')
    return dict(metric=metric, n_paired=len(pairs),
        n_week_blocks=len(pairs[['league', 'week_start']].drop_duplicates()),
        mean_loss_difference=observed, ci_lower=float(lower), ci_upper=float(upper),
        ci_includes_zero=bool(lower <= 0 <= upper),
        p_value=centered_p_value(observed, means), bootstrap_replications=n_bootstrap, seed=seed)


def holm_adjust(p_values) -> np.ndarray:
    """Holm step-down Bonferroni adjusted p-values, returned in original order."""
    values = np.asarray(p_values, dtype=float)
    if values.ndim != 1 or not len(values) or not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
        raise ValueError('Expected finite p-values between zero and one')
    order = np.argsort(values, kind='stable')
    adjusted = np.minimum(1, np.maximum.accumulate(values[order] * np.arange(len(values), 0, -1)))
    result = np.empty_like(adjusted)
    result[order] = adjusted
    return result


def inference_input_hashes(root: Path) -> dict:
    """Guard all underlying datasets, predictions and historical E0 artifacts."""
    root = Path(root)
    hashes = {**input_hashes(root), **e0_output_hashes(root)}
    for path in sorted((root / 'results/tables').glob('*predictions.csv')):
        hashes[str(path.relative_to(root))] = sha256(path)
    for filename in ('multi_league_manifest.json', 'multi_league_validation_predictions.csv'):
        path = root / 'data/processed' / filename
        if path.exists():
            hashes[str(path.relative_to(root))] = sha256(path)
    return hashes


def load_frozen_predictions(root: Path) -> pd.DataFrame:
    """Validate two existing test sources, compare E0 overlap, include it once only."""
    root = Path(root)
    paths = [root / 'results/tables/multi_league_test_predictions.csv',
             root / 'results/tables/premier_league_test_predictions.csv',
             root / 'data/processed/multi_league_manifest.json',
             root / 'data/processed/modelling_manifest.json',
             root / 'results/tables/multi_league_test_metrics.csv',
             root / 'results/tables/multi_league_decay_selection.csv']
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f'Required frozen prediction artifact unavailable; no reconstruction: {path}')
    reader_fields = {'match_id', 'league', 'date', 'season', 'observed_outcome', 'model',
        'configuration', 'decay_xi', 'source_file', 'source_sheet', 'source_row',
        'status', 'error', 'training_first_date', 'training_last_date', 'n_training',
        'raw_grid_mass', *PROBABILITY_COLUMNS}
    for path in paths[:2]:
        if not reader_fields.issubset(pd.read_csv(path, nrows=0).columns):
            raise ValueError(f'Frozen prediction schema is incomplete: {path.name}')
    multi, e0 = read_predictions(paths[0]), read_predictions(paths[1])
    manifest, e0_manifest = (json.loads(path.read_text()) for path in paths[2:4])
    if manifest['selection_partition'] != 'validation_2024_25' or e0_manifest['selection_partition'] != 'validation_2024_25':
        raise ValueError('Frozen configurations must originate exclusively from validation')
    selected = manifest['selected_xi']
    if set(selected) != set(LEAGUES) or selected['E0'] != e0_manifest['selected_xi']:
        raise ValueError('Frozen league configurations disagree')
    metrics = pd.read_csv(paths[4])
    selection = pd.read_csv(paths[5])
    chosen = selection[selection.selected]
    if len(chosen) != 5 or set(chosen.league) != set(LEAGUES):
        raise ValueError('Expected exactly one frozen selection per league')
    for row in chosen.itertuples():
        if not np.isclose(row.decay_xi, selected[row.league], atol=1e-14, rtol=0):
            raise ValueError('Selected configuration differs between frozen artifacts')
    required = {'match_id', 'league', 'date', 'season', 'observed_outcome', 'model', 'configuration',
                'decay_xi', 'source_file', 'source_sheet', 'source_row', 'status', 'error',
                'training_last_date', *PROBABILITY_COLUMNS}
    for data, expected_leagues in ((multi, set(LEAGUES)), (e0, {'E0'})):
        if not required.issubset(data.columns):
            raise ValueError('Frozen prediction schema is incomplete')
        if data.duplicated(['league', 'match_id', 'model']).any():
            raise ValueError('Duplicate match-model observations')
        if set(data.league) != expected_leagues or not data.season.eq('2025/26').all():
            raise ValueError('Expected final 2025/26 test predictions only')
        if data[['match_id', 'date', 'observed_outcome', 'source_file', 'source_sheet', 'source_row']].isna().any().any():
            raise ValueError('Missing fixture metadata')
        if not data.observed_outcome.isin(OUTCOMES).all() or not (data.training_last_date < data.date).all():
            raise ValueError('Invalid observed outcomes or chronological training boundaries')
        if not data.status.isin(['ok', 'fit_failed', 'prediction_failed']).all():
            raise ValueError('Unknown prediction status')
        if not data.loc[data.status.ne('ok'), 'error'].str.len().gt(0).all():
            raise ValueError('Unexplained failed prediction')
        for league, group in data.groupby('league'):
            if set(group.model) != {'poisson', 'dixon_coles', 'dixon_coles_weighted'}:
                raise ValueError('Unexpected final model configurations')
            if group.groupby('match_id')[['date', 'observed_outcome']].nunique().gt(1).any().any():
                raise ValueError('Inconsistent fixture metadata between models')
            expected = metrics[metrics.league.eq(league)].n_expected.unique()
            if len(expected) != 1 or group.groupby('model').size().ne(expected[0]).any():
                raise ValueError('Unaccounted missing fixture rows in frozen prediction file')
            ids = [set(model.match_id) for _, model in group.groupby('model')]
            if any(values != ids[0] for values in ids):
                raise ValueError('Models lack identical expected fixture IDs')
            for row in group.itertuples():
                xi = selected[league] if row.model == 'dixon_coles_weighted' else 0
                name = f'dixon_coles_weighted_xi_{xi:g}' if row.model == 'dixon_coles_weighted' else row.model
                if row.configuration != name or not np.isclose(row.decay_xi, xi, atol=1e-14, rtol=0):
                    raise ValueError('Prediction differs from final frozen configuration')
            good = group.status.eq('ok')
            if good.any():
                check_probabilities(group.loc[good, list(PROBABILITY_COLUMNS)])
    overlap = multi[multi.league.eq('E0')].sort_values(['match_id', 'model']).reset_index(drop=True)
    pd.testing.assert_frame_equal(overlap, e0.sort_values(['match_id', 'model']).reset_index(drop=True))
    combined = pd.concat([multi[multi.league.ne('E0')], e0], ignore_index=True)
    return combined.sort_values(['league', 'date', 'match_id', 'model']).reset_index(drop=True)


def run_inference(root: Path, n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED) -> dict:
    """Read frozen predictions only. No fitting, prediction generation, or tuning."""
    if n_bootstrap < 2000:
        raise ValueError('The research run requires at least 2,000 bootstrap replications')
    root = Path(root).resolve()
    predictions = load_frozen_predictions(root)  # Fail before producing any outputs if missing.
    before = inference_input_hashes(root)
    league_results, pooled_results, coverage_tables = [], [], []
    for number, (comparison, (baseline, candidate)) in enumerate(COMPARISONS.items()):
        pairs, coverage = paired_loss_differences(predictions, baseline, candidate)
        coverage.insert(0, 'comparison', comparison)
        coverage_tables.append(coverage)
        for index, league in enumerate(LEAGUES):
            subset = pairs[pairs.league.eq(league)]
            for metric in ('log_loss', 'rps'):
                result = block_bootstrap(subset, metric, n_bootstrap, seed + number * 100 + index)
                league_results.append(dict(league=league, comparison=comparison, baseline=baseline,
                    candidate=candidate, p_value_scope='exploratory_unadjusted', **result))
        for metric in ('log_loss', 'rps'):
            result = block_bootstrap(pairs, metric, n_bootstrap, seed + number * 100 + len(LEAGUES))
            pooled_results.append(dict(comparison=comparison, baseline=baseline, candidate=candidate,
                weighting='equal_weight_per_paired_match', p_value_scope='pooled_primary', **result))
    by_league = pd.DataFrame(league_results)
    pooled = pd.DataFrame(pooled_results)
    for metric, indices in pooled.groupby('metric').groups.items():
        if len(indices) != 2:
            raise ValueError('Holm families must contain the two pooled comparisons per metric')
        pooled.loc[indices, 'p_value_holm'] = holm_adjust(pooled.loc[indices, 'p_value'])
    pooled['holm_family_size'] = 2
    pooled['holm_reject_0_05'] = pooled.p_value_holm.le(.05)
    coverage = pd.concat(coverage_tables, ignore_index=True)
    if before != inference_input_hashes(root):
        raise RuntimeError('A prediction file or source dataset changed')
    tables = {'statistical_inference_by_league': by_league,
              'statistical_inference_pooled': pooled, 'prediction_coverage': coverage}
    for name, table in tables.items():
        table.to_csv(root / f'results/tables/{name}.csv', index=False, float_format='%.17g')
    manifest = dict(bootstrap_replications=n_bootstrap, seed=seed,
        block_definition='Occupied Monday-Sunday calendar weeks within league and paired sample',
        inference_input_sha256=before, comparison_definitions=COMPARISONS,
        null_centering='Subtract observed match-weighted mean from every match difference',
        e0_overlap='Verified identical in both sources and included once')
    (root / 'data/processed/inference_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return tables


def write_inference_artifacts(root: Path, results: dict) -> None:
    """Aggregate English report and two pointwise confidence-interval figures."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    root = Path(root)
    by_league = results['statistical_inference_by_league']
    pooled = results['statistical_inference_pooled']
    coverage = results['prediction_coverage']
    for metric, label in [('log_loss', 'Log loss'), ('rps', 'RPS')]:
        fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
        for axis, comparison in zip(axes, COMPARISONS):
            subset = by_league[by_league.metric.eq(metric) & by_league.comparison.eq(comparison)]
            subset = subset.set_index('league').reindex(LEAGUES)
            total = pooled[pooled.metric.eq(metric) & pooled.comparison.eq(comparison)]
            display = pd.concat([subset.reset_index(), total.assign(league='Pooled')], ignore_index=True)
            for index, row in enumerate(display.itertuples()):
                color = '#c66b16' if row.league == 'Pooled' else '#226799'
                axis.hlines(index, row.ci_lower, row.ci_upper, color=color, linewidth=2)
                axis.plot(row.mean_loss_difference, index, 'o', color=color)
            axis.axvline(0, color='0.4', linestyle='--', linewidth=1)
            axis.set_yticks(np.arange(6), [*LEAGUES, 'Pooled'])
            baseline, candidate = COMPARISONS[comparison]
            titles = {'A': 'A: Poisson → unweighted DC', 'B': 'B: unweighted → weighted DC'}
            axis.set_title(titles[comparison])
            axis.spines[['top', 'right']].set_visible(False)
        axes[0].invert_yaxis()
        fig.suptitle(f'{label}: paired mean differences and pointwise 95% percentile intervals')
        fig.supxlabel('Baseline loss − candidate loss; positive values favor candidate')
        fig.tight_layout()
        filename = 'log_loss_differences_ci.png' if metric == 'log_loss' else 'rps_differences_ci.png'
        fig.savefig(root / 'results/figures' / filename, dpi=180, metadata={'Software': 'Matplotlib'})
        plt.close(fig)
    printable_league = by_league[['league', 'comparison', 'metric', 'n_paired', 'n_week_blocks',
        'mean_loss_difference', 'ci_lower', 'ci_upper', 'ci_includes_zero', 'p_value']].copy()
    printable_pool = pooled[['comparison', 'metric', 'n_paired', 'n_week_blocks',
        'mean_loss_difference', 'ci_lower', 'ci_upper', 'ci_includes_zero', 'p_value',
        'p_value_holm', 'holm_reject_0_05']].copy()
    for table in (printable_league, printable_pool):
        for column in ('mean_loss_difference', 'ci_lower', 'ci_upper', 'p_value', 'p_value_holm'):
            if column in table:
                table[column] = table[column].round(6)
    printable_coverage = coverage.copy()
    printable_coverage.coverage_pct = printable_coverage.coverage_pct.round(2)
    conclusions = []
    for row in pooled.itertuples():
        if row.holm_reject_0_05:
            direction = 'an improvement' if row.mean_loss_difference > 0 else 'a deterioration'
            conclusions.append(f'- {row.comparison}, {row.metric}: adjusted evidence of {direction} '
                f'by the candidate at the 0.05 threshold, conditional on the observed complete cases and bootstrap assumptions.')
        else:
            conclusions.append(f'- {row.comparison}, {row.metric}: no rejection after the specified Holm adjustment '
                               'at 0.05; this is not evidence of equivalence.')
    text = f'''# Statistical Inference and Model Comparison

## Scope and provenance

This analysis uses only existing frozen 2025/26 test predictions. No models were
refitted, parameters tuned, probabilities regenerated, missing values imputed,
or source datasets modified. The multi-league test file and Task 06 E0 file are
both required. Their E0 observations are checked for exact agreement and included
once, not concatenated twice. Schemas, unique match/model keys, outcomes, fixture
coverage and the final validation-selected configurations are verified against
the saved manifests and tables. Frozen daily decays are E0=0.005, SP1=0.0018,
D1=0.0009, I1=0.0009, F1=0.0018.

The 2025/26 season was excluded from parameter selection, but its results have
already been inspected in Tasks 05–07. It is therefore **not newly untouched or
an independent confirmatory test** for this inference stage. The specified pooled
comparisons are primary within this task; this label does not remove that history.

## Statistical methodology

A compares independent Poisson (baseline) with unweighted Dixon-Coles (candidate).
B compares unweighted Dixon-Coles (baseline) with weighted Dixon-Coles (candidate).
For each metric, difference = baseline loss − candidate loss; positive means the
candidate has lower loss. Natural-log multiclass log loss and RPS preserve the
existing definitions. RPS uses H → D → A and averages the two squared cumulative
probability differences with factor 1/2. No clipping or manual adjustment is used.
Nonfinite loss differences would stop inference, not trigger selective deletion.

Fixtures are joined by league and match identifier, with date/outcome agreement
checks. Each comparison uses its own pairwise valid cases, not the stricter
three-model intersection used in Task 07. Consequently A and B need not have the
same sample size and their estimates concern their respective available cases.
No sample is selected using loss magnitude or observed performance.

The paired block bootstrap uses **{int(pooled.bootstrap_replications.iloc[0]):,} replications**,
base seed **{SEED}**, and deterministic comparison/scope seed offsets recorded in
the CSVs. Blocks are occupied calendar weeks, Monday through Sunday, identified
by full Monday date including year. Empty weeks contain no eligible pairs and
are not sampled. Every sampled week retains all its paired match differences.
Each league draws its original number of occupied weeks with replacement.
Block sums/counts give exactly the same match-weighted mean as copying all
paired observations in the sampled blocks. Match counts can vary per replicate
because week sizes differ. Log loss and RPS use the same draws within a comparison
and scope (same seed), preserving their common pairwise sample.

95% intervals are the 2.5th/97.5th percentiles of the **uncentered** bootstrap mean
distribution, using NumPy's linear quantile interpolation. P-values instead impose
the null of zero mean: subtract the observed mean from **every original paired
difference**, then apply the same block draws. Equivalently, null replicate =
bootstrap mean − observed mean. The two-sided p-value is
`(1 + count(abs(null replicate) >= abs(observed mean))) / (B + 1)`.
A floating-point tie tolerance of 1e-14 × max(1, abs(observed mean)) is used.
This is not an uncentered-bootstrap zero-crossing calculation. The +1 correction
avoids reporting a zero Monte Carlo p-value.

For the five-league pool, each eligible match has equal observed weight:
sum of all paired differences / total paired matches. This is **not an equal-league
average**. Blocks are resampled independently within league, keeping each league's
original number of blocks; pooled replicates use all sampled matches in one
numerator/denominator. Null centering subtracts the global match-weighted mean
from every match, retaining relative league heterogeneity rather than imposing
five separate zero-mean nulls. League weights may vary across replicates as block
sizes vary; the observed estimate is always match-weighted.

## Coverage and missing predictions

{markdown_table(printable_coverage)}

`total_eligible_fixtures` counts all expected test fixtures. Paired availability
requires both model statuses to be successful and both probability vectors to
be valid. The baseline/candidate missing counts can overlap; the combined
exclusion count is their union. No failed prediction is substituted.

Convergence failures in D1 are a material source of selection bias. Pairwise
complete-case inference is conditional on the retained cases and does not recover
full-season performance or missing-at-random behavior. Unknown promoted-team
predictions and any invalid vectors are likewise unavailable. Coverage is reported
separately for each comparison rather than concealed by a single pooled count.

## Per-league exploratory comparisons

{markdown_table(printable_league)}

These p-values are **exploratory and unadjusted**. Confidence intervals explicitly
report whether zero is included. A positive mean alone is not sufficient evidence
of improvement, and no strong confirmatory league-specific claim is made from
these twenty unadjusted tests.

## Match-weighted pooled comparisons and multiplicity

{markdown_table(printable_pool)}

Holm step-down Bonferroni adjusts the two primary pooled comparisons (A and B)
**separately for each metric**: two families of size two, not one family of four.
Both raw and adjusted p-values are reported. Intervals remain pointwise 95%
percentile intervals, not Holm-adjusted simultaneous intervals; CI inclusion and
adjusted test decisions need not coincide. The two metrics are not additionally
corrected across families, and the tests are approximate bootstrap tests.

{chr(10).join(conclusions)}

## Interpretation and limitations

Inference refers to fixed, previously estimated, validation-selected forecasts,
conditional on this one test season and observed prediction availability. Bootstrap
replicates do not repeat training or validation selection, so uncertainty from
those stages is not fully propagated. No causal claim or general model-superiority
claim follows. Failure to reject zero does not prove equivalence or absence of
practically relevant differences.

Calendar-week resampling is an approximation. It treats occupied week blocks as
exchangeable within league, ignores dependence spanning week boundaries, and does
not fully model shared teams, changing seasonal conditions, expanding-window
refitting, international scheduling, or cross-league shocks. Independent bootstrap
draws by league do not assert that real leagues are independent in every respect;
remaining cross-league dependence can make pooled uncertainty inaccurate. Unequal
week sizes, finite numbers of occupied blocks, Monte Carlo error and the percentile
method's finite-sample limitations also constrain precision. No alternative block
lengths or further inference searches were introduced.

The figures show per-league exploratory and pooled pointwise confidence intervals,
with a vertical zero reference. Orange points are match-weighted pooled estimates.
A confidence interval or p-value must be read with coverage, multiplicity and
historical-test-reuse limitations, not as proof of universal predictive advantage.

## Reproduction and references

Run `notebooks/05_statistical_inference.ipynb` with `.venv`; run
`python -m pytest` for all automated tests. The reusable module is
`src/dixon_coles_modern/inference.py`. Missing required prediction artifacts cause
a hard error; no reconstruction is attempted. Input hashes are verified before
and after execution and stored in local Git-ignored
`data/processed/inference_manifest.json`. No match-level differences are exported.
The three output CSVs, report and two figures contain aggregate inference only.

- [SciPy: percentile bootstrap interval definition](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html).
- [Hesterberg: bootstrap hypothesis testing and null centering](https://pmc.ncbi.nlm.nih.gov/articles/PMC4784504/).
- [Holm step-down correction reference implementation](https://www.statsmodels.org/stable/_modules/statsmodels/stats/multitest.html).

The implementation uses existing NumPy/pandas/Matplotlib dependencies only; these
references do not introduce statsmodels or a new project dependency. Manuscript
writing and further modelling remain outside this task.
'''
    (root / 'docs/statistical_inference_results.md').write_text(text)
