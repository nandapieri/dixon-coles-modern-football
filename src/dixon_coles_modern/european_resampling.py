"""Resampling for Study 2, conditional on frozen paired loss and feature inputs."""
from functools import lru_cache
from itertools import permutations
from math import factorial

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from .inference import centered_p_value

BOOTSTRAP = 10_000
PERMUTATIONS = 100_000
SEED = 20261210
METRICS = ('log_loss', 'rps')
GAIN_COLUMNS = [f'{metric}_difference' for metric in METRICS]
ANCHOR = pd.Timestamp('2025-06-30')


def interval(samples):
    samples = np.asarray(samples, dtype=float)
    valid = samples[np.isfinite(samples)]
    lower, upper = np.quantile(valid, [.025, .975]) if len(valid) else (np.nan, np.nan)
    return dict(ci_lower=lower, ci_upper=upper, invalid_replications=len(samples) - len(valid),
                valid_replications=len(valid))


def summarize_means(observed, draws):
    draws = draws[np.isfinite(draws)]
    if len(draws) < 2:
        return dict(standard_error=np.nan, p_value=np.nan)
    return dict(standard_error=draws.std(ddof=1), p_value=centered_p_value(observed, draws))


def temporal_draws(pairs, weeks=1, synchronized=False, replications=BOOTSTRAP, seed=SEED):
    """Return replicate sums and counts by league, with one common draw per metric."""
    if weeks not in (1, 2, 4) or replications < 2 or pairs.empty:
        raise ValueError('Expected paired data and a supported temporal block specification')
    if not np.isfinite(pairs[GAIN_COLUMNS]).all().all() or pairs.week_start.isna().any():
        raise ValueError('Invalid temporal inputs')
    frame = pairs.assign(block=(pairs.week_start - ANCHOR).dt.days // (7 * weeks))
    groups = list(frame.groupby('league', sort=True))
    calendar = np.sort(frame.block.unique())
    rng = np.random.default_rng(seed)
    shared = rng.integers(len(calendar), size=(replications, len(calendar))) if synchronized else None
    sums, counts, occupied = [], [], []
    for _, league in groups:
        grouped = league.groupby('block', sort=True)
        losses, sizes = grouped[GAIN_COLUMNS].sum(), grouped.size()
        occupied.append(len(sizes))
        if synchronized:
            losses = losses.reindex(calendar, fill_value=0)
            sizes = sizes.reindex(calendar, fill_value=0)
            indices = shared
        else:
            indices = rng.integers(len(sizes), size=(replications, len(sizes)))
        sums.append(losses.to_numpy()[indices].sum(axis=1))
        counts.append(sizes.to_numpy()[indices].sum(axis=1))
    return dict(leagues=[league for league, _ in groups], sums=np.stack(sums, axis=1),
                counts=np.stack(counts, axis=1), occupied=np.array(occupied),
                calendar_blocks=len(calendar), synchronized=synchronized)


def pooled_draws(draws, weighting):
    """Invalidate replicates that omit any competition from the fixed pool."""
    sums, counts = draws['sums'], draws['counts']
    valid = (counts > 0).all(axis=1)
    result = np.full((len(counts), sums.shape[-1]), np.nan)
    if weighting == 'match_weighted':
        result[valid] = sums[valid].sum(axis=1) / counts[valid].sum(axis=1)[:, None]
    elif weighting == 'equal_competition':
        result[valid] = (sums[valid] / counts[valid, :, None]).mean(axis=1)
    else:
        raise ValueError(f'Unsupported weighting: {weighting}')
    return result


def association_statistics(x, y):
    """Vectorized paired Pearson, midrank Spearman and least-squares slope."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    dx = x - x.mean(axis=-1, keepdims=True)
    dy = y - y.mean(axis=-1, keepdims=True)
    ssx = (dx * dx).sum(axis=-1)
    ssy = (dy * dy).sum(axis=-1)
    cross = (dx * dy).sum(axis=-1)
    rx, ry = rankdata(x, axis=-1), rankdata(y, axis=-1)
    rx -= rx.mean(axis=-1, keepdims=True)
    ry -= ry.mean(axis=-1, keepdims=True)
    constant_x = np.ptp(x, axis=-1) == 0
    constant_y = np.ptp(y, axis=-1) == 0
    with np.errstate(divide='ignore', invalid='ignore'):
        pearson = np.where(constant_x | constant_y, np.nan, np.clip(cross / np.sqrt(ssx * ssy), -1, 1))
        spearman = (rx * ry).sum(axis=-1) / np.sqrt((rx * rx).sum(axis=-1) * (ry * ry).sum(axis=-1))
        slope = np.where(constant_x, np.nan, cross / ssx)
    return dict(pearson=pearson, spearman=np.clip(spearman, -1, 1), slope=slope)


@lru_cache(maxsize=12)
def permutation_indices(n, draws=PERMUTATIONS, seed=SEED + 1):
    if n <= 8:
        return np.fromiter((i for order in permutations(range(n)) for i in order),
                           dtype=np.int16, count=n * factorial(n)).reshape(-1, n)
    return np.random.default_rng(seed).permuted(np.tile(np.arange(n), (draws, 1)), axis=1)


def permutation_test(x, y, draws=PERMUTATIONS, seed=SEED + 1):
    observed = association_statistics(x, y)
    if not np.isfinite(observed['pearson']):
        return dict(pearson=np.nan, spearman=np.nan, permutation_replications=0,
                    permutation_method='undefined', permutation_seed=None)
    indices = permutation_indices(len(x), draws, seed)
    exact = len(x) <= 8
    null = association_statistics(x, np.asarray(y)[indices])
    result = {}
    for stat in ('pearson', 'spearman'):
        count = np.count_nonzero(np.abs(null[stat]) >= abs(observed[stat]) - 1e-14)
        correction = int(not exact)
        result[stat] = (count + correction) / (len(indices) + correction)
    return dict(**result, permutation_replications=len(indices),
                permutation_method='exact' if exact else 'monte_carlo',
                permutation_seed=None if exact else seed)


def association_bootstrap(x, y, clusters=None, replications=BOOTSTRAP, seed=SEED):
    rng = np.random.default_rng(seed)
    x, y = np.asarray(x), np.asarray(y)
    if clusters is None:
        draws = rng.integers(len(x), size=(replications, len(x)))
        return association_statistics(x[draws], y[draws])
    groups = [np.flatnonzero(clusters == key) for key in np.unique(clusters)]
    picks = rng.integers(len(groups), size=(replications, len(groups)))
    lengths = np.array([len(group) for group in groups])[picks].sum(axis=1)
    result = {name: np.full(replications, np.nan) for name in ('pearson', 'spearman', 'slope')}
    for n in np.unique(lengths):
        mask = lengths == n
        indices = np.stack([np.concatenate([groups[group] for group in row]) for row in picks[mask]])
        for name, stats in association_statistics(x[indices], y[indices]).items():
            result[name][mask] = stats
    return result
