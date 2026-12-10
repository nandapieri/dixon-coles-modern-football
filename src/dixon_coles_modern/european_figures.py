"""Publication figures for the fixed European competition sample."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

from .cross_league_analysis import OUTCOMES, PRIMARY
from .cross_league_figures import (
    FEATURE_LABELS, OUTCOME_LABELS, SHORT_NAMES, add_labels, annotated_heatmap, save, title,
)
from .scoring_figures import BLUE, MUTED, RULE, STYLE, TEAL

PERIOD = 'Pre-test through June 2025  •  Test July 2025–June 2026'


def scatter(frame, fit, feature, heading, xlabel, path):
    fig, ax = plt.subplots(figsize=(11, 6.6))
    fig.subplots_adjust(left=.125, right=.95, top=.81, bottom=.15)
    title(fig, heading, f'11 European competitions  •  {PERIOD}')
    ax.axhline(0, color=RULE, linewidth=1)
    ax.grid(color=RULE, alpha=.27)
    for group, label, color, marker in [
        ('original', 'Original five', BLUE, 'D'), ('additional', 'New six', TEAL, 'o'),
    ]:
        rows = frame.loc[frame.group.eq(group)]
        ax.scatter(rows[feature], rows.A_log_loss_delta, label=label, c=color, marker=marker, s=52, zorder=4)
    x = np.array([frame[feature].min(), frame[feature].max()])
    ax.plot(x, fit.intercept + fit.slope * x, color=MUTED, linestyle='--', linewidth=1)
    ax.margins(x=.20, y=.21)
    ax.set(xlabel=xlabel, ylabel='Test log loss gain (Poisson minus Dixon–Coles)')
    ax.legend(ncol=2, loc='lower left', bbox_to_anchor=(0, 1.01), fontsize=9)
    add_labels(ax, frame, feature)
    save(fig, path)


def heatmaps(matrix, columns, labels, heading, subtitle, path):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.75))
    fig.subplots_adjust(left=.23, right=.91, top=.78, bottom=.13, wspace=.16)
    title(fig, heading, subtitle)
    for ax, method in zip(axes, ('pearson', 'spearman')):
        values = matrix.pivot(index='predictor', columns=columns.name, values=method)
        values = values.reindex(index=PRIMARY, columns=columns).to_numpy()
        plot = annotated_heatmap(ax, values, FEATURE_LABELS if ax is axes[0] else [''] * 6, labels)
        ax.set_title(method.title(), loc='left', size=12)
        ax.tick_params(axis='x', labelrotation=15)
    fig.colorbar(plot, cax=fig.add_axes([.93, .13, .013, .64]))
    save(fig, path)


def case_figure(frame, path):
    panels = [
        ('avg_total_goals', 'Goals per match'),
        ('dc_low_score_pct', 'Four-scoreline share (%)'),
        ('validation_dc_rho_median', 'Validation median rho'),
        ('test_dc_rho_median', 'Test median rho'),
        ('validation_poisson_mae', 'Validation Poisson MAE'),
        ('A_log_loss_delta', 'Test log loss gain (A)'),
        ('B_log_loss_delta', 'Test log loss gain (B)'),
        ('A_pair_coverage_pct', 'Test pairwise coverage (A, %)'),
    ]
    fig, axes = plt.subplots(2, 4, figsize=(16, 7.3), sharey=True)
    fig.subplots_adjust(left=.14, right=.98, top=.78, bottom=.09, wspace=.30, hspace=.45)
    title(fig, 'Four European scoring environments', PERIOD)
    colors = frame.group.map({'original': BLUE, 'additional': TEAL})
    labels = frame.league.map(SHORT_NAMES)
    for ax, (feature, label) in zip(axes.flat, panels):
        ax.barh(labels, frame[feature], color=colors, height=.57)
        ax.axvline(0, color=RULE, linewidth=1)
        ax.set_title(label, fontsize=9, loc='left')
        ax.set_axisbelow(True)
        ax.xaxis.grid(alpha=.3, color=RULE)
    axes[0, 0].invert_yaxis()
    fig.legend(handles=[Patch(color=BLUE, label='Original competition'),
                        Patch(color=TEAL, label='Newly evaluated competition')],
               loc='upper left', bbox_to_anchor=(.05, .88), ncol=2, fontsize=9)
    save(fig, path)


def write_european_figures(tables, directory):
    directory.mkdir(parents=True, exist_ok=True)
    frame = tables['european_competition_features']
    fits = tables['european_descriptive_regressions'].set_index('predictor')
    with plt.rc_context(STYLE):
        for i, feature, heading, xlabel, name in [
            (1, PRIMARY[0], 'Scoring intensity and Dixon–Coles gains', 'Pre-test goals per match', 'scoring_intensity'),
            (2, PRIMARY[1], 'Low-score frequency and Dixon–Coles gains', 'Pre-test four-scoreline frequency (%)', 'low_score_frequency'),
            (3, PRIMARY[3], 'Goal dependence and Dixon–Coles gains', 'Validation median absolute rho', 'goal_dependence'),
            (4, PRIMARY[4], 'Poisson discrepancies and Dixon–Coles gains', 'Validation mean absolute Poisson residual', 'poisson_discrepancies'),
        ]:
            scatter(frame, fits.loc[feature], feature, heading, xlabel, directory / f'{i:02}_{name}.png')

        assoc = tables['european_cross_league_associations']
        primary = assoc.loc[assoc['sample'].eq('all_11') & assoc.period.eq('pretest')
                            & assoc.predictor.isin(PRIMARY)]
        heatmaps(primary, pd.Index(OUTCOMES, name='outcome'), OUTCOME_LABELS,
                 'European cross-league associations', f'11 competitions  •  {PERIOD}',
                 directory / '05_cross_league_associations.png')
        sensitivity = tables['european_sensitivity_analysis']
        sensitivity = sensitivity.loc[sensitivity.outcome.eq(OUTCOMES[0])].copy()
        sensitivity.loc[sensitivity.comparison_sample.eq('three_model'), 'sample'] = 'three_model'
        heatmaps(sensitivity, pd.Index(['all_11', 'without_bundesliga', 'original_only',
                 'additional_only', 'three_model'], name='sample'),
                 ['All 11', 'No Bundesliga', 'Original five', 'New six', 'Common three'],
                 'Sensitivity of European associations', f'Comparison A log loss  •  {PERIOD}',
                 directory / '06_sensitivity.png')
        case_figure(tables['european_comparative_case_study'], directory / '07_european_case_study.png')
        comparison = tables['geographical_scope_comparison']
        comparison = comparison.loc[comparison.record_type.eq('association')
                                    & comparison.outcome.eq(OUTCOMES[0])]
        matrix = pd.concat([
            comparison[['predictor', f'pearson_{scope}', f'spearman_{scope}']].rename(
                columns={f'pearson_{scope}': 'pearson', f'spearman_{scope}': 'spearman'}).assign(scope=scope)
            for scope in ('all_12', 'european_11')
        ])
        heatmaps(matrix, pd.Index(['all_12', 'european_11'], name='scope'), ['Task 12 · 12', 'Europe · 11'],
                 'Geographical scope comparison', f'Supplement  •  Comparison A log loss  •  {PERIOD}',
                 directory / 'S01_geographical_scope_comparison.png')
