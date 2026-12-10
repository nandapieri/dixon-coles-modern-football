"""Editorial figures for Task 12's exploratory relationships."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.transforms import Bbox
import numpy as np

from .cross_league_analysis import OUTCOMES, PRIMARY, REGRESSIONS, descriptive_regressions
from .scoring_figures import BLUE, INK, MUTED, OCHRE, RULE, STYLE, TEAL

FEATURE_LABELS = (
    'Average goals', 'Four-scoreline frequency', 'Signed rho', 'Median absolute rho',
    'Poisson mean absolute residual', 'Absolute residual contrast',
)
OUTCOME_LABELS = ('A · Log loss', 'A · RPS', 'B · Log loss', 'B · RPS')
SHORT_NAMES = {'ARG':'Argentina','SP2':'Segunda División','I2':'Serie B','SP1':'La Liga','P1':'Primeira Liga',
               'E2':'League One','I1':'Serie A','F1':'Ligue 1','E0':'Premier League',
               'N1':'Eredivisie','D2':'2. Bundesliga','D1':'Bundesliga'}


def title(fig, heading, subtitle):
    fig.text(.055,.949,heading,weight='bold',size=21)
    fig.text(.055,.902,subtitle,color=MUTED,size=10)


def save(fig, path):
    fig.savefig(path,dpi=300,facecolor='white')
    plt.close(fig)


def add_labels(ax, frame, feature):
    """Place labels in display coordinates while avoiding points and other labels."""
    fig = ax.figure
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    points = ax.transData.transform(frame[[feature,'A_log_loss_delta']].to_numpy())
    occupied = [Bbox.from_bounds(x-4,y-4,8,8) for x,y in points]
    inward = ax.bbox.expanded(.98,.96)
    offsets = [(9,7), (9,-12),(-9,7),(-9,-12), (0,12),(0,-18),
               (16,19),(-16,19),(16,-26),(-16,-26),(29,27),(-29,27),
               (38,-32),(-38,-32)]
    for row in frame.itertuples():
        x,y = getattr(row,feature), row.A_log_loss_delta
        label = ax.annotate(SHORT_NAMES[row.league],(x,y),xytext=(0,0),
                            textcoords='offset points',size=8,va='center',color=INK)
        for dx,dy in offsets:
            label.set_position((dx,dy))
            label.set_ha('right' if dx<0 else 'center' if dx==0 else 'left')
            bbox = label.get_window_extent(renderer).expanded(1.05,1.3)
            if (inward.contains(bbox.x0,bbox.y0) and inward.contains(bbox.x1,bbox.y1)
                    and not any(bbox.overlaps(item) for item in occupied)):
                break
        else:
            raise ValueError(f'Could not place label for {row.league} on {feature}')
        occupied.append(bbox)


def scatter(frame, regressions, feature, heading, axis, folder, filename):
    fig, ax = plt.subplots(figsize=(11,6.6))
    fig.subplots_adjust(left=.125,right=.95,top=.81,bottom=.15)
    title(fig,heading,'12 competitions  •  Pre-test features through June 2025  •  Test gains July 2025–June 2026')
    ax.axhline(0,color=RULE,linewidth=1,zorder=1)
    ax.grid(color=RULE,alpha=.27)
    for mask, label, color, marker in [
        (frame.group.eq('original'),'Original five',BLUE,'D'),
        (frame.group.eq('additional') & frame.league.ne('ARG'),'Other additions',TEAL,'o'),
        (frame.league.eq('ARG'),'Argentina',OCHRE,'s'),
    ]:
        rows=frame.loc[mask]
        ax.scatter(rows[feature],rows.A_log_loss_delta,label=label,c=color,marker=marker,s=52,zorder=4)
    line=regressions.loc[regressions.predictor.eq(feature)].iloc[0]
    x=np.array([frame[feature].min(), frame[feature].max()])
    ax.plot(x,line.intercept+line.slope*x,color=MUTED,linestyle='--',linewidth=1,zorder=2)
    ax.margins(x=.20,y=.21)
    if feature == 'validation_dc_abs_median_rho':
        ax.set_xlim(left=0)
    ax.set(xlabel=axis,ylabel='Test log loss gain (Poisson minus Dixon–Coles)')
    ax.legend(ncol=3,loc='lower left',bbox_to_anchor=(0,1.01),fontsize=9)
    add_labels(ax,frame,feature)
    save(fig,folder/filename)


def annotated_heatmap(ax, values, ylabels, xlabels):
    plot=ax.imshow(values,cmap='RdBu',vmin=-1,vmax=1,aspect='auto')
    ax.set_xticks(range(len(xlabels)),xlabels,fontsize=9)
    ax.set_yticks(range(len(ylabels)),ylabels,fontsize=9)
    for (i,j),value in np.ndenumerate(values):
        ax.text(j,i,f'{value:+.2f}' if np.isfinite(value) else '—',ha='center',va='center',
                fontsize=10,color='white' if abs(value)>.55 else INK)
    for spine in ax.spines.values():
        spine.set_visible(False)
    return plot


def association_heatmap(tables, directory):
    matrix=tables['cross_league_associations']
    matrix=matrix.loc[matrix.period.eq('pretest') & matrix['sample'].eq('all_12')]
    fig, axes=plt.subplots(1,2,figsize=(13,5.75))
    fig.subplots_adjust(left=.23,right=.905,top=.78,bottom=.12,wspace=.16)
    title(fig,'Cross-league associations','Pre-test features and pairwise test gains  •  12 competitions')
    for ax,method in zip(axes,('pearson','spearman')):
        values=matrix.pivot(index='predictor',columns='outcome',values=method).reindex(
            index=PRIMARY,columns=OUTCOMES).to_numpy()
        plot=annotated_heatmap(ax,values,FEATURE_LABELS if ax is axes[0] else ['']*6,OUTCOME_LABELS)
        ax.set_title(method.title(),loc='left',size=12)
    fig.colorbar(plot,cax=fig.add_axes([.925,.13,.013,.64]))
    save(fig,directory/'05_cross_league_associations.png')


def exclusion_heatmap(tables,directory):
    matrix=tables['sensitivity_analysis']
    matrix=matrix.loc[matrix.outcome.eq(OUTCOMES[0]) & matrix.comparison_sample.eq('pairwise')]
    labels=['All 12','No Argentina','No Bundesliga','Neither','New seven']
    samples=['all_12','without_argentina','without_bundesliga','without_both','additional_only']
    fig,axes=plt.subplots(1,2,figsize=(14,5.75))
    fig.subplots_adjust(left=.22,right=.915,top=.78,bottom=.13,wspace=.16)
    title(fig,'Sensitivity to competition exclusions','Pre-test features and pairwise test log loss gain  •  Comparison A')
    for ax,method in zip(axes,('pearson','spearman')):
        values=matrix.pivot(index='predictor',columns='sample',values=method).reindex(
            index=PRIMARY,columns=samples).to_numpy()
        plot=annotated_heatmap(ax,values,FEATURE_LABELS if ax is axes[0] else ['']*6,labels)
        ax.set_title(method.title(),loc='left',size=12)
        ax.tick_params(axis='x',labelrotation=15)
    fig.colorbar(plot,cax=fig.add_axes([.934,.13,.013,.64]))
    save(fig,directory/'06_exclusion_sensitivity.png')


def case_figure(frame,directory):
    fig,axes=plt.subplots(1,4,figsize=(14,5.0),sharey=True)
    fig.subplots_adjust(left=.16,right=.97,top=.76,bottom=.13,wspace=.23)
    title(fig,'Argentina in context','Validation diagnostics and scoring through June 2025  •  Test loss gains July 2025–June 2026')
    for ax,feature,label in zip(axes,('dc_low_score_pct','validation_dc_rho_median',
                                    'validation_poisson_mae','A_log_loss_delta'),
                               ('Four-scoreline share (%)','Validation median rho',
                                'Poisson mean absolute residual','Test log loss gain')):
        colors=[OCHRE if code=='ARG' else BLUE if group=='original' else TEAL
                for code,group in zip(frame.league,frame.group)]
        ax.barh([SHORT_NAMES[code] for code in frame.league],frame[feature],color=colors,height=.58)
        ax.axvline(0,color=RULE,linewidth=1)
        ax.set_title(label,fontsize=10,loc='left')
        ax.set_axisbelow(True)
        ax.xaxis.grid(alpha=.3,color=RULE)
    axes[0].invert_yaxis()
    save(fig,directory/'07_argentina_case_study.png')


def write_cross_league_figures(tables,directory: Path):
    directory.mkdir(parents=True,exist_ok=True)
    frame=tables['competition_explanatory_features']
    rho_feature = 'validation_dc_abs_median_rho'
    features = (*REGRESSIONS[:2], rho_feature, REGRESSIONS[-1])
    with plt.rc_context(STYLE):
        for feature,heading,axis,filename in zip(features,
            ('Scoring intensity and Dixon–Coles gains','Low-score frequency and Dixon–Coles gains',
             'Goal dependence and Dixon–Coles gains','Poisson probability discrepancies and Dixon–Coles gains'),
            ('Pre-test goals per match','Pre-test four-scoreline frequency (%)',
             'Absolute validation median rho','Validation mean absolute Poisson residual'),
            ('01_scoring_intensity.png','02_low_score_frequency.png','03_goal_dependence.png','04_poisson_discrepancies.png')):
            lines = (descriptive_regressions(frame, (rho_feature,)) if feature == rho_feature
                     else tables['descriptive_regression_results'])
            scatter(frame,lines,feature,heading,axis,directory,filename)
        association_heatmap(tables,directory)
        exclusion_heatmap(tables,directory)
        case_figure(tables['argentina_case_study'],directory)
