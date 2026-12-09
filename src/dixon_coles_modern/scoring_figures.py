"""Editorial figures for the pre-test scoring profiles."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, PercentFormatter

from .scoring_profiles import ORIGINAL, PRETEST, SCORES

INK, MUTED, RULE = '#172A3A', '#45596A', '#BAC6CF'
BLUE, TEAL, OCHRE = '#345A80', '#00786F', '#A15C22'
STYLE = {
    'font.family': 'DejaVu Sans', 'font.size': 11, 'text.color': INK,
    'axes.labelcolor': INK, 'axes.edgecolor': RULE, 'axes.spines.top': False,
    'axes.spines.right': False, 'xtick.color': MUTED, 'ytick.color': MUTED,
    'figure.facecolor': 'white', 'axes.facecolor': 'white', 'legend.frameon': False,
}


def _canvas(title, subtitle, *, bars):
    fig, ax = plt.subplots(figsize=(11, 10.4 if bars else 6.7))
    fig.subplots_adjust(left=.30 if bars else .11, right=.95, top=.86 if bars else .80,
                        bottom=.105 if bars else .17)
    fig.text(.055, .949, title, size=22, weight='bold')
    fig.text(.055, .903 if bars else .882, subtitle, color=MUTED, size=11)
    fig.text(.055, .031, 'Source: Football-Data.co.uk  •  Match coverage varies by competition',
             color=MUTED, size=9)
    ax.set_axisbelow(True)
    ax.xaxis.grid(color='#DFE6EB', linewidth=.8)
    return fig, ax


def _save(fig, folder, name):
    fig.savefig(folder / name, dpi=300, facecolor='white')
    plt.close(fig)


def write_scoring_figures(pretest, folder: Path):
    """Export four pre-test figures at 300 dpi."""
    if not pretest.last_date.lt(PRETEST).all():
        raise ValueError('Figures require pre-test matches')
    folder.mkdir(parents=True, exist_ok=True)
    period = 'Pre-test sample  •  July 2020 through June 2025'
    dc_order = pretest.sort_values(['dc_low_score_pct', 'league'], ascending=[False, True])
    with plt.rc_context(STYLE):
        for rows, column, title, label, name, maximum, fmt in [
            (pretest.sort_values(['avg_total_goals', 'league']), 'avg_total_goals',
             'Average goals per match', 'Goals per match', '01_average_goals.png', 3.6, '.2f'),
            (dc_order, 'dc_low_score_pct', 'Dixon–Coles low-score frequency',
             'Matches ending 0–0, 1–0, 0–1 or 1–1',
             '02_dc_low_score_frequency.png', 65, '.1f'),
        ]:
            fig, ax = _canvas(title, period, bars=True)
            colors = [OCHRE if code == 'ARG' else BLUE for code in rows.league]
            bars = ax.barh(rows.competition, rows[column], color=colors, height=.65)
            pct = column.endswith('_pct')
            labels = [format(value, fmt) + ('%' if pct else '') for value in rows[column]]
            ax.bar_label(bars, labels=labels, padding=5, color=INK, fontsize=9)
            ax.set(xlim=(0, maximum), xlabel=label)
            if pct:
                ax.xaxis.set_major_formatter(PercentFormatter(100))
            ax.invert_yaxis()
            ax.tick_params(axis='y', length=0)
            _save(fig, folder, name)

        fig, ax = _canvas('Composition of the four low scorelines', period, bars=True)
        left = 0
        for score, color in zip(SCORES, (BLUE, TEAL, OCHRE, '#8C6DA4')):
            values = dc_order[f'score_{score}_pct']
            ax.barh(dc_order.competition, values, left=left, color=color, height=.65,
                    label=score.replace('_', '–'))
            left = left + values
        ax.set(xlim=(0, 65), xlabel='Share of all matches')
        ax.xaxis.set_major_formatter(PercentFormatter(100))
        ax.invert_yaxis()
        ax.tick_params(axis='y', length=0)
        ax.legend(ncol=4, loc='lower left', bbox_to_anchor=(0, 1.005), borderaxespad=0)
        _save(fig, folder, '03_low_score_composition.png')

        fig, ax = _canvas('Scoring intensity and low-score frequency', period, bars=False)
        original = pretest.league.isin(ORIGINAL)
        argentina = pretest.league.eq('ARG')
        for mask, label, color, marker in [
            (~original & ~argentina, 'Other European competitions', '#9BAFBF', 'o'),
            (original, 'Original five European leagues', BLUE, 'D'),
            (argentina, 'Argentina', OCHRE, 's'),
        ]:
            data = pretest.loc[mask]
            ax.scatter(data.avg_total_goals, data.dc_low_score_pct, c=color, marker=marker,
                       s=70, edgecolors='white', linewidths=.6, label=label, zorder=3)
        offsets = {'ARG': (8, 8), 'E0': (8, 4), 'SP1': (-11, 12), 'D1': (8, 8),
                   'I1': (8, 8), 'F1': (10, -5)}
        for row in pretest.loc[original | argentina].itertuples():
            ax.annotate('Argentina' if row.league == 'ARG' else row.competition,
                        (row.avg_total_goals, row.dc_low_score_pct),
                        xytext=offsets[row.league], textcoords='offset points', fontsize=9)
        ax.set(xlabel='Average goals per match', ylabel='Dixon–Coles low-score frequency',
               xlim=(2.0, 3.35), ylim=(25, 55))
        ax.xaxis.set_major_locator(MultipleLocator(.2))
        ax.yaxis.set_major_locator(MultipleLocator(5))
        ax.yaxis.set_major_formatter(PercentFormatter(100))
        ax.grid(axis='y', color='#DFE6EB', linewidth=.8)
        ax.legend(loc='upper right', fontsize=9)
        _save(fig, folder, '04_scoring_intensity.png')
