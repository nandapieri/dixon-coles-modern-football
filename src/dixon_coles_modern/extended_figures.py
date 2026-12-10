"""Publication figures for Task 11's within-competition descriptive results."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

from .extended_results import MODELS
from .scoring_figures import BLUE, MUTED, OCHRE, RULE, STYLE, TEAL
from .scoring_profiles import LEAGUES

LABELS = ('Independent Poisson', 'Dixon–Coles', 'Time-weighted Dixon–Coles')
COLORS = (BLUE, TEAL, OCHRE)


def _save(fig, path):
    fig.savefig(path, dpi=300, facecolor='white')
    plt.close(fig)


def write_extended_figures(tables, directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    performance = tables['model_performance_extended']
    leagues = performance.league.unique()
    names = [LEAGUES[league][1] for league in leagues]
    positions = np.arange(len(leagues))
    subtitle = 'Test fixtures  •  July 2025 through June 2026'
    with plt.rc_context(STYLE):
        for metric, title, filename in [
            ('log_loss', 'Test log loss across 12 competitions', '01_test_log_loss.png'),
            ('rps', 'Ranked Probability Score across 12 competitions', '02_test_rps.png'),
            ('coverage_pct', 'Test prediction coverage', '05_prediction_coverage.png'),
        ]:
            fig, ax = plt.subplots(figsize=(11, 8))
            fig.subplots_adjust(left=.26, right=.95, top=.82, bottom=.10)
            fig.text(.055, .947, title, weight='bold', size=21)
            note = 'three-model common sample' if metric != 'coverage_pct' else 'all eligible fixtures'
            fig.text(.055, .898, f'{subtitle}  •  {note}', color=MUTED)
            for i, (model, label, color) in enumerate(zip(MODELS, LABELS, COLORS)):
                data = performance.loc[performance.model.eq(model)].set_index('league').reindex(leagues)
                ax.barh(positions + (i-1)*.23, data[metric], color=color, height=.205, label=label)
            ax.set(yticks=positions, yticklabels=names, xlim=(0, None))
            ax.invert_yaxis()
            ax.set_axisbelow(True)
            ax.xaxis.grid(color=RULE, alpha=.35)
            ax.legend(loc='lower left', bbox_to_anchor=(0, 1.01), ncol=3, fontsize=9)
            if metric == 'coverage_pct':
                ax.set_xlim(0, 102)
                ax.xaxis.set_major_formatter(PercentFormatter(100))
            _save(fig, directory / filename)

        fits = tables['rho_fit_history']
        fits = fits.loc[fits.phase.eq('test') & fits.fit_status.eq('ok') & fits.archive_verified]
        fig, ax = plt.subplots(figsize=(11, 8))
        fig.subplots_adjust(left=.26, right=.95, top=.82, bottom=.10)
        fig.text(.055, .947, 'Fitted Dixon–Coles dependence by competition', weight='bold', size=21)
        fig.text(.055, .898, f'{subtitle}  •  one estimate per successful date-wise fit', color=MUTED)
        for offset, model, label, color in zip((-.17, .17), MODELS[1:], LABELS[1:], COLORS[1:]):
            values = [fits.loc[fits.league.eq(league) & fits.model.eq(model), 'rho'] for league in leagues]
            boxes = ax.boxplot(values, positions=positions+offset, widths=.27, orientation='horizontal',
                               patch_artist=True, manage_ticks=False, medianprops={'color': 'white'},
                               flierprops={'markersize': 3})
            for box in boxes['boxes']:
                box.set(facecolor=color, edgecolor=color)
            ax.plot([], [], color=color, linewidth=7, label=label)
        ax.axvline(0, color=RULE, linewidth=1)
        ax.set(yticks=positions, yticklabels=names, xlabel='Fitted rho')
        ax.invert_yaxis()
        ax.legend(loc='lower left', bbox_to_anchor=(0, 1.01), ncol=2, fontsize=9)
        _save(fig, directory / '03_rho_distributions.png')

        data = tables['low_score_diagnostics']
        data = data.loc[data.variant.eq('fitted_model')]
        fig, axes = plt.subplots(1, 4, figsize=(15, 8), sharex=True, sharey=True)
        fig.subplots_adjust(left=.18, right=.97, top=.81, bottom=.11, wspace=.23)
        fig.text(.055, .95, 'Observed and predicted low-score frequencies', weight='bold', size=21)
        fig.text(.055, .90, f'{subtitle}  •  three-model common exact-score sample', color=MUTED)
        for ax, score in zip(axes, ('0-0', '1-0', '0-1', '1-1')):
            subset = data.loc[data.scoreline.eq(score)]
            observed = subset.loc[subset.model.eq(MODELS[0])].set_index('league').reindex(leagues)
            ax.scatter(observed.observed_frequency, positions-.22, color='#172A3A', marker='|',
                       s=70, label='Observed', zorder=4)
            for i, (model, label, color) in enumerate(zip(MODELS, LABELS, COLORS)):
                predicted = subset.loc[subset.model.eq(model)].set_index('league').reindex(leagues)
                ax.scatter(predicted.mean_predicted_probability, positions+(i-1)*.15+.09,
                           color=color, s=22, label=label, zorder=3)
            ax.set(title=score.replace('-', '–'), yticks=positions, yticklabels=names,
                   xlim=(0, None), xlabel='Share of matches')
            ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            ax.grid(color=RULE, alpha=.3)
        axes[0].invert_yaxis()
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc='upper left', bbox_to_anchor=(.05, .885), ncol=4, fontsize=10)
        _save(fig, directory / '04_low_score_frequencies.png')
