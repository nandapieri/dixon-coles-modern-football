"""Pointwise intervals and descriptive coverage, Study 3."""
from io import BytesIO
from scripts.continental.figures import page, plt, STYLE, BLUE, TEAL, OCHRE, MUTED
from .base import FIG, OUT, PRE, read, fixed, np


def chart(title,note,n=2):
    fig,axes=page(title,note,n)
    fig.texts[-1].set_text("Study 3     •     A   Poisson → DC       B   DC → weighted DC      /      Positive gain means lower loss. Intervals are pointwise.")
    fig.subplots_adjust(left=.14,wspace=.52)
    return fig,axes


def emit(fig,name):
    buf=BytesIO()
    fig.savefig(buf,dpi=300,format="png")
    fixed(FIG/(name+".png"),buf.getvalue())
    plt.close(fig)


def forest(ax,t,labels,col="gain",prefix="",color=TEAL,offset=0):
    y=-np.arange(len(t))+offset
    ax.axvline(0,color=MUTED,lw=.8)
    ax.hlines(y,t[prefix+"ci_lower"],t[prefix+"ci_upper"],color=color,lw=2)
    ax.scatter(t[col],y,color=color,s=32,zorder=4)
    ax.set_yticks(-np.arange(len(t)),labels)
    ax.margins(y=.12)


def draw():
    plt.rcParams.update(STYLE)
    p=read(OUT,"european_pooled_comparison").query("weighting=='match_weighted'")
    a=read(OUT,"external_validation_assessment")
    x=read(PRE,"international_competition_features")
    s=read(OUT,"prediction_reuse_sensitivity").query("metric=='log_loss'")
    fig,axes=chart("Predictive gains across two studies","Primary weighting by match   /   International in teal, Europe in blue   •   95% weekly block intervals")
    for ax,(m,t) in zip(axes,p.groupby("metric")):
        forest(ax,t,t.comparison,offset=.13)
        forest(ax,t,t.comparison,"eu_effect_estimate","eu_",BLUE,-.13)
        ax.set_title(m.replace("_"," ").upper())
    emit(fig,"01_pooled")
    fig,(ax,b)=chart("H1    •    Low scores and correction gain","Primary association   /   19 competitions   •   Pearson r and 95% bootstrap intervals   /   Dashed line marks +0.30")
    ax.scatter(x.dc_low_score_pct,x.A_log_loss_delta,color=TEAL)
    ax.set(xlabel="Four scorelines (%)",ylabel="A log-loss gain")
    for j,key in enumerate(["pairs","conditional"]):
        b.hlines(j,a[key+"_ci_lower"].iloc[0],a[key+"_ci_upper"].iloc[0],color=TEAL)
        b.scatter(a.estimate.iloc[0],j,color=TEAL)
    b.set_yticks([0,1],["Pairs","Conditional"])
    b.set(xlim=(-.75,.75),ylim=(-.6,1.6),xlabel="Pearson correlation")
    b.axvline(.3,ls="--",color=OCHRE)
    emit(fig,"02_primary")
    for name,title,ids,mode in [
        ("03_secondary","Secondary associations",list(range(1,6)),"conditional"),
        ("04_reference","European reference and international estimates",range(6),"Europe"),
        ("05_dependence","Signed and absolute validation ρ",[1,2],"Europe"),
        ("06_scoring","Scoring environment and weighting gain",[4,5],"Europe"),
        ("12_summary","External validation   /   H1 primary, H2–H6 secondary",range(6),"cluster")]:
        t=a.iloc[list(ids)]
        fig,(ax,)=chart(title,"Log-loss gain   •   Pearson r   /   95% competition-pairs intervals in teal   •   Blue shows "+mode+" bootstrap intervals",1)
        forest(ax,t,t.hypothesis,"estimate","pairs_",offset=.12)
        if mode=="cluster":
            t=s.query("variant=='cluster' and statistic=='pearson'").sort_values("hypothesis")
        forest(ax,t,t.hypothesis,"eu_effect_estimate" if mode=="Europe" else "estimate",
               "eu_" if mode=="Europe" else mode+"_",BLUE,-.12)
        ax.set_xlim(-1,1)
        emit(fig,name)
    fig,(ax,)=chart("Omission sensitivity   /   Pearson correlations","Secondary robustness   •   Each dot omits one competition. Gold diamonds show the full sample.",1)
    for i,h in enumerate(a.hypothesis):
        t=s.query("variant=='league' and hypothesis==@h and statistic=='pearson'")
        ax.scatter(t.estimate,np.full(len(t),-i),alpha=.5,color=TEAL)
    ax.scatter(a.estimate,-np.arange(6),marker="D",color=OCHRE)
    ax.set_yticks(-np.arange(6),a.hypothesis)
    emit(fig,"07_omission")
    for name,title,note,t,key in [
        ("08_dependence","Calendar and jurisdiction dependence","Weekly blocks, synchronized blocks or whole jurisdictions",s.query(
            "variant in ['primary','long_blocks','synchronized','cluster'] and weighting=='match_weighted'"),"method"),
        ("09_leagues","Competition estimates","Independent weekly blocks in each competition",read(OUT,"competition_performance_inference").query("metric=='log_loss'"),"league"),
        ("10_history","Alternative histories","Weekly blocks within variant   /   Regular excludes China",read(OUT,"alternative_history_sensitivity_summary").query(
            "metric=='log_loss' and weighting=='match_weighted' and cohort=='variant'"),"variant")]:
        fig,axes=chart(title,"Sensitivity   •   Log-loss gain and 95% bootstrap intervals   /   "+note)
        for ax,(k,g) in zip(axes,t.groupby("comparison")):
            forest(ax,g,g[key])
            ax.set_title("Comparison "+k)
        emit(fig,name)
    fig,(ax,)=chart("Availability by competition","Exploratory   /   Teal shows eight-way validation coverage. Blue and gold show test pairs A and B.",1)
    x=x.sort_values("validation_common_pct")
    for col,c in zip(["validation_common_pct","A_pair_coverage_pct","B_pair_coverage_pct"],[TEAL,BLUE,OCHRE]):
        ax.scatter(x.league,x[col],color=c)
    ax.set_ylabel("Eligible fixtures covered (%)")
    emit(fig,"11_coverage")


if __name__=="__main__":
    draw()
