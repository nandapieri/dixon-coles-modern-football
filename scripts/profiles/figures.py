"""Publication figures from pre-test summaries only."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dixon_coles_modern.scoring_figures import STYLE, INK, MUTED, BLUE, TEAL, OCHRE
from .rules import OUT, FIG
from .describe import LOW

GOALS, DC = "avg_total_goals", "dc_low_score_pct"
COLORS = {"International": TEAL, "Europe": BLUE}


def canvas(title, note, n=1, tall=False, labels=False):
    fig, axes = plt.subplots(1, n, figsize=(12, 11 if tall else 7), squeeze=False)
    fig.subplots_adjust(left=.30 if labels else .1, right=.95, top=.86 if tall else .80,
                        bottom=.1 if tall else .16, wspace=.26)
    fig.text(.055, .932, title, size=21, weight="bold")
    fig.text(.055, .88 if tall else .845, note, color=MUTED)
    fig.text(.055, .026, "Study 3    /    Development and validation only     •     Domestic cycles vary by competition", color=MUTED, size=9)
    for ax in axes[0]:
        ax.set_axisbelow(True)
        ax.xaxis.grid(color="#DFE6EB")
    return fig, axes[0]


def save(fig, name):
    fig.savefig(FIG / (name+".png"), dpi=300)
    plt.close(fig)


def matrix(ax, data, labels, fmt, left=True):
    ax.grid(False)
    ax.imshow(data, cmap="GnBu", aspect="auto")
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks(range(len(data)), data.index if left else [""]*len(data))
    cutoff = np.quantile([data.values.min(), data.values.max()], .68)
    for (i,j), x in np.ndenumerate(data.values):
        ax.text(j,i,format(x,fmt),ha="center",va="center",color="white" if x>cutoff else INK)


def read(name):
    return pd.read_csv(OUT / (name+".csv"))


@plt.rc_context(STYLE)
def draw():
    FIG.mkdir(parents=True, exist_ok=True)
    a = read("european_international_profile_comparison")
    a.index = a.league+"  ·  "+a.competition
    p = a[a["sample"]=="International"].sort_values(GOALS)
    for key,title,name in [(GOALS,"Goals per match","01_goals"), (DC,"Share of matches in the four low-score cells (%)","02_low_scores")]:
        f,(ax,) = canvas(title,"Teal   International candidates     /     Blue   Frozen European reference",tall=True,labels=True)
        b = a.sort_values(key)
        bars = ax.barh(b.index,b[key],color=b["sample"].map(COLORS),height=.65)
        ax.bar_label(bars,fmt="%.2f",padding=4,size=9)
        ax.set_xlim(0,b[key].max()*1.14)
        save(f,name)
    f,(ax,) = canvas("Scoring environments across leagues","Each point represents one competition. Argentina is shown for context only.")
    for label,g in a.groupby("sample"):
        ax.scatter(g[GOALS],g[DC],label=label,c=COLORS[label],s=64,alpha=.85,marker="o" if label=="Europe" else "s")
    arg = read("argentina_supplementary_profile")
    ax.scatter(arg[GOALS],arg[DC],marker="D",facecolors="none",edgecolors=OCHRE,s=82,label="Argentina · supplementary")
    ax.set(xlabel="Goals per match",ylabel="0–0, 1–0, 0–1 or 1–1 (%)")
    ax.legend()
    save(f,"03_environments")
    f,(ax,) = canvas("Four low-score cells","Percentage of matches in each cell, ordered by average goals",tall=True,labels=True)
    matrix(ax,p[LOW],["0–0","1–0","0–1","1–1"],".1f")
    save(f,"04_cells")
    cycles = read("international_scoring_profiles_by_cycle").sort_values("season")
    cycles["order"] = cycles.groupby("league").cumcount()
    sd = read("international_scoring_stability")
    for evolution in (True,False):
        f,axes = canvas("Five cycles of league results" if evolution else "Variation across five cycles",
                        "D1–D4 denote development. V denotes validation. Each panel has its own scale." if evolution else "Sample standard deviation across cycles, with equal weight per cycle",2,True,True)
        for i,key in enumerate([GOALS,DC]):
            ax=axes[i]
            ax.set_title(["Goals per match","Low-score share (%)" if evolution else "Low-score share (percentage points)"][i],size=11)
            if evolution:
                b=cycles.pivot(index="league",columns="order",values=key).loc[p.league]
                b.index=p.index
                matrix(ax,b,["D1","D2","D3","D4","V"],".1f" if i else ".2f",not i)
            else:
                x=sd[sd.metric==key].set_index("league").loc[p.league,"sd"]
                ax.hlines(p.index,0,x,color="#BAC6CF")
                ax.scatter(x,p.index,color=TEAL,s=55)
                ax.invert_yaxis()
                ax.set_xlim(left=0)
                ax.tick_params(labelleft=not i)
        save(f,"05_evolution" if evolution else "06_variability")
    f,axes=canvas("League distributions by sample","Each dot is a league. Horizontal lines mark the median.    INT   International     /     EUR   Europe",4)
    for ax,key,title in zip(axes,[GOALS,DC,"draw_pct","goal_difference"],["Goals per match","Low scores (%)","Draws (%)","Home goal gap"]):
        for i,(label,color) in enumerate(COLORS.items()):
            x=a.loc[a["sample"]==label,key].sort_values()
            ax.scatter(i+np.resize([0,.12,-.12,.06,-.06],len(x)),x,c=color,alpha=.75)
            ax.hlines(x.median(),i-.28,i+.28,color=INK,lw=2)
        ax.grid(False)
        ax.set_xticks([0,1],["INT","EUR"])
        ax.set_title(title,size=11)
    save(f,"07_samples")
    f,(ax,)=canvas("Geographical coverage","Previously unexamined candidates by league region   •   19 competitions",labels=True)
    counts=p.region.value_counts().sort_values()
    ax.bar_label(ax.barh(counts.index,counts,color=TEAL,height=.6),padding=5)
    ax.set_xlabel("Competitions")
    save(f,"08_regions")


if __name__=="__main__":
    draw()
