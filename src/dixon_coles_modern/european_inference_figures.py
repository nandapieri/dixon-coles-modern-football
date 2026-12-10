"""Publication figures for Study 2 inference."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .cross_league_figures import SHORT_NAMES, add_labels, annotated_heatmap, save, title
from .european_analysis import EUROPE
from .scoring_figures import BLUE, MUTED, OCHRE, RULE, STYLE, TEAL

COLORS = {'A': TEAL, 'B': OCHRE}
PERIOD = 'July 2025–June 2026'
HYPOTHESES = ('H1', 'H2', 'H3a', 'H3b', 'H4a', 'H4b', 'H5a', 'H5b')
NAMES = (
    'A · Four-scoreline share (primary)', 'A · Average goals (secondary)',
    'A · Signed rho', 'A · Median absolute rho', 'A · Poisson mean absolute residual',
    'A · Absolute aligned contrast', 'B · Average goals', 'B · Four-scoreline share',
)


def canvas(heading, subtitle, *, size=(11, 6.8), left=.15):
    fig, ax = plt.subplots(figsize=size)
    fig.subplots_adjust(left=left, right=.95, top=.80, bottom=.13)
    title(fig, heading, subtitle)
    return fig, ax


def forest(ax, rows, labels, colors, xlabel):
    positions = np.arange(len(rows))
    ax.axvline(0, color=RULE, linewidth=1)
    ax.hlines(positions, rows.ci_lower, rows.ci_upper, colors=colors, linewidth=1.5)
    ax.scatter(rows.effect_estimate, positions, color=colors, zorder=3, s=38)
    ax.set(yticks=positions, yticklabels=labels, xlabel=xlabel)
    ax.invert_yaxis()
    ax.xaxis.grid(alpha=.3, color=RULE)


def competition_forest(league, pooled, sample, comparison, path):
    mask = league.comparison.eq(comparison) & league.metric.eq('log_loss')
    rows = league.loc[mask].set_index('league').loc[list(EUROPE)].reset_index()
    labels = [f'{SHORT_NAMES[row.league]}  ·  {row.observation_count:,}'
              + ('  ·  zero decay' if comparison == 'B' and sample.loc[row.league, 'selected_decay_xi'] == 0 else '')
              for row in rows.itertuples()]
    overall = pooled.loc[pooled.comparison.eq(comparison) & pooled.metric.eq('log_loss')
                         & pooled.weighting.eq('match_weighted')]
    labels.append(f'European pool  ·  {overall.observation_count.iloc[0]:,}')
    rows = pd.concat([rows, overall], ignore_index=True)
    heading = ('Dixon–Coles correction across competitions' if comparison == 'A'
               else 'Temporal weighting across competitions')
    fig, ax = canvas(heading, f'{PERIOD}  •  Pairwise fixtures  •  95% calendar-week bootstrap intervals',
                     size=(11, 7.5), left=.33)
    forest(ax, rows, labels, [COLORS[comparison]] * len(EUROPE) + [BLUE],
           f'Comparison {comparison} log loss gain (baseline minus candidate)')
    ax.axhline(len(EUROPE)-.5, color=RULE, linewidth=1)
    save(fig, path)


def association_scatter(league, main, conditional, features, hypothesis, heading, xlabel, path):
    fit = main.loc[main.hypothesis.eq(hypothesis) & main.metric.eq('log_loss')].set_index('statistic')
    cond = conditional.loc[conditional.hypothesis.eq(hypothesis)
                           & conditional.statistic.eq('pearson') & conditional.metric.eq('log_loss')].iloc[0]
    comparison, predictor = fit.loc['pearson', ['comparison', 'predictor']]
    rows = league.loc[league.comparison.eq(comparison) & league.metric.eq('log_loss')].merge(
        features[['league', predictor, 'group', 'selected_decay_xi']], on='league', validate='one_to_one')
    rows = rows.rename(columns={'effect_estimate': 'A_log_loss_delta'})
    fig, ax = canvas(heading, f'11 competitions  •  Pre-test feature  •  Pairwise test gains, {PERIOD}',
                     size=(11.5, 7.2))
    fig.subplots_adjust(top=.77)
    ax.axhline(0, color=RULE, linewidth=1)
    ax.grid(color=RULE, alpha=.25)
    ax.vlines(rows[predictor], rows.ci_lower, rows.ci_upper, color=MUTED, alpha=.45, linewidth=1.1)
    for group, marker, color in [('original', 'D', BLUE), ('additional', 'o', TEAL)]:
        sub = rows.loc[rows.group.eq(group)]
        ax.scatter(sub[predictor], sub.A_log_loss_delta, marker=marker, c=color, s=43,
                   label='Original five' if group == 'original' else 'New six', zorder=4)
    if comparison == 'B':
        zero = rows.loc[rows.selected_decay_xi.eq(0)]
        ax.scatter(zero[predictor], zero.A_log_loss_delta, marker='o', facecolor='white',
                   edgecolor=OCHRE, s=55, zorder=5, label='Zero decay')
    x = np.array([rows[predictor].min(), rows[predictor].max()])
    ax.plot(x, fit.at['slope', 'intercept'] + fit.at['slope', 'effect_estimate']*x,
            color=MUTED, linestyle='--', linewidth=1)
    ax.margins(x=.19, y=.13)
    add_labels(ax, rows, predictor)
    ax.set(xlabel=xlabel, ylabel=f'Comparison {comparison} log loss gain')
    ax.legend(loc='lower left', bbox_to_anchor=(0, 1.01), ncol=3, fontsize=9)
    pearson, spearman = fit.loc['pearson'], fit.loc['spearman']
    fig.text(.055, .866,
             f'Pearson {pearson.effect_estimate:+.2f}  ·  Spearman {spearman.effect_estimate:+.2f}'
             f'  •  Pearson 95% CI [{pearson.ci_lower:+.2f}, {pearson.ci_upper:+.2f}] across competitions'
             f'  •  Conditional CI [{cond.ci_lower:+.2f}, {cond.ci_upper:+.2f}]', color=MUTED, fontsize=9)
    fig.text(.15, .026, 'Vertical bars show 95% calendar-week bootstrap intervals for individual competition gains.',
             color=MUTED, fontsize=9)
    save(fig, path)


def association_forest(main, path):
    rows = main.loc[main.metric.eq('log_loss') & main.statistic.eq('pearson')].set_index('hypothesis').loc[list(HYPOTHESES)]
    fig, ax = canvas('Cross-competition association uncertainty',
                     'Pearson correlations  •  11 competitions  •  95% intervals from competition-pairs resampling',
                     left=.40)
    forest(ax, rows, NAMES, [BLUE, MUTED, TEAL, TEAL, TEAL, TEAL, OCHRE, OCHRE], 'Pearson correlation')
    ax.set_xlim(-1, 1)
    fig.text(.40, .025, 'A = Dixon–Coles correction. B = temporal weighting. H3–H5 are exploratory.',
             fontsize=9, color=MUTED)
    save(fig, path)


def robustness_heatmap(tables, path):
    wanted = ['all_11', 'without_bundesliga', 'original_five', 'new_six', 'three_model']
    subset = tables['competition_subset_sensitivity']
    mask = (subset.metric.eq('log_loss') & subset.statistic.eq('pearson')
            & subset.inference_method.eq('paired_competition_bootstrap'))
    matrix = subset.loc[mask].pivot(index='hypothesis', columns='sample', values='effect_estimate')
    country = tables['country_level_inference']
    country = country.loc[country.metric.eq('log_loss') & country.statistic.eq('pearson')].set_index('hypothesis')
    matrix['country'] = country.effect_estimate
    matrix = matrix.reindex(index=HYPOTHESES, columns=[*wanted, 'country'])
    fig, (ax, ranges) = plt.subplots(1, 2, figsize=(16, 7.2), gridspec_kw={'width_ratios': [1.7, 1]})
    fig.subplots_adjust(left=.22, right=.96, top=.80, bottom=.16, wspace=.28)
    title(fig, 'Robustness across prespecified samples',
          'Pearson with 2025/26 log loss gain  •  Equal weight per unit shown')
    labels = ['All 11', 'No Bundesliga (10)', 'Original five', 'New six', 'Common three (11)', 'Country means (7)']
    plot = annotated_heatmap(ax, matrix.to_numpy(), NAMES, labels)
    ax.axvline(4.5, color='white', linewidth=4)
    ax.tick_params(axis='x', labelrotation=19)
    fig.colorbar(plot, ax=ax, fraction=.026, pad=.025)
    ranges.axvline(0, color=RULE, linewidth=1)
    positions = np.arange(len(HYPOTHESES))
    for key, label, offset, color in [
        ('leave_one_competition_out_inference', 'Leave one competition out', -.12, TEAL),
        ('leave_one_country_out', 'Leave one country out', .12, BLUE),
    ]:
        rows = tables[key].query("metric == 'log_loss' and statistic == 'pearson'")
        limits = rows.groupby('hypothesis').effect_estimate.agg(['min', 'max']).loc[list(HYPOTHESES)]
        ranges.hlines(positions + offset, limits['min'], limits['max'], color=color, linewidth=2, label=label)
    ranges.scatter(matrix.all_11, positions, color='black', s=12, zorder=3, label='All competitions')
    ranges.set(yticks=positions, yticklabels=[], ylim=(len(positions)-.5, -.5),
               xlim=(-1, 1), xlabel='Range of descriptive omission estimates')
    ranges.legend(fontsize=8, loc='lower right', bbox_to_anchor=(1, 1.01))
    fig.text(.22, .025, 'The country means column uses countries. Omission analyses use the remaining competitions.',
             fontsize=9, color=MUTED)
    save(fig, path)


def pooled_figure(pooled, path):
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.8))
    fig.subplots_adjust(left=.24, right=.96, top=.72, bottom=.20, wspace=.28)
    title(fig, 'Pooled predictive improvements', f'11 fixed competitions  •  {PERIOD}  •  95% calendar-week bootstrap intervals')
    for ax, metric in zip(axes, ('log_loss', 'rps')):
        rows = pooled.loc[pooled.metric.eq(metric)].sort_values(['comparison', 'weighting'], ascending=[True, False])
        labels = [f'{row.comparison}  ·  ' + ('Match-weighted' if row.weighting == 'match_weighted'
                  else 'Equal competition') + f'  ·  {row.observation_count:,}'
                  for row in rows.itertuples()]
        forest(ax, rows, labels if ax is axes[0] else [''] * 4, rows.comparison.map(COLORS),
               'Absolute loss gain')
        ax.set_title('Log loss' if metric == 'log_loss' else 'Ranked Probability Score', loc='left', fontsize=13)
    fig.text(.24, .04, 'A = Dixon–Coles correction. B = temporal weighting. Counts refer to pairwise fixtures.',
             fontsize=9, color=MUTED)
    save(fig, path)


def block_figure(tables, path):
    fig, axes = plt.subplots(1, 2, figsize=(13, 6))
    fig.subplots_adjust(left=.26, right=.95, top=.77, bottom=.18, wspace=.3)
    title(fig, 'Pooled log loss by temporal block design',
          f'{PERIOD}  •  Match-weighted  •  11 fixed competitions  •  95% percentile intervals')
    for ax, comparison in zip(axes, ('A', 'B')):
        rows = pd.concat([
            tables[key].loc[lambda t: t.league.isna() & t.metric.eq('log_loss')
                            & t.weighting.eq('match_weighted') & t.comparison.eq(comparison)]
            for key in ('block_length_sensitivity', 'synchronized_block_sensitivity')
        ])
        labels = [f'{row.block_length_weeks} wk · ' + ('Synchronized' if row.inference_method.startswith('sync')
                  else 'Within competition') for row in rows.itertuples()]
        forest(ax, rows, labels if ax is axes[0] else ['']*6, [COLORS[comparison]]*3 + [BLUE]*3,
               'Absolute log loss gain')
        ax.set_title(f'Comparison {comparison}', loc='left', fontsize=13)
    save(fig, path)


def write_inference_figures(tables, features, directory):
    directory.mkdir(parents=True, exist_ok=True)
    league = tables['competition_level_inference'].query("sample == 'pairwise'")
    pooled = tables['pooled_model_inference'].query("sample == 'pairwise'")
    main = tables['cross_league_association_inference']
    conditional = tables['conditional_association_uncertainty']
    sample = tables['inference_sample_summary'].set_index('league')
    with plt.rc_context(STYLE):
        competition_forest(league, pooled, sample, 'A', directory/'01_dixon_coles_forest.png')
        competition_forest(league, pooled, sample, 'B', directory/'02_temporal_weighting_forest.png')
        for hypothesis, heading, axis, name in [
            ('H1', 'Low-score frequency and Dixon–Coles gains', 'Pre-test four-scoreline frequency (%)',
             '03_primary_hypothesis.png'),
            ('H3a', 'Goal dependence and Dixon–Coles gains', 'Validation median signed rho (exploratory)',
             '04_goal_dependence.png'),
            ('H5b', 'Temporal weighting and scoring environments', 'Pre-test four-scoreline frequency (%)',
             '06_temporal_weighting_scoring.png'),
        ]:
            association_scatter(league, main, conditional, features, hypothesis, heading, axis, directory/name)
        association_forest(main, directory/'05_association_uncertainty.png')
        robustness_heatmap(tables, directory/'07_robustness.png')
        pooled_figure(pooled, directory/'08_pooled_gains.png')
        block_figure(tables, directory/'S01_temporal_blocks.png')
