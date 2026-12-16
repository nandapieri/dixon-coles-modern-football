"""Descriptive displays of fixed cohorts, without uncertainty bands."""
import matplotlib.pyplot as plt
import numpy as np
from dixon_coles_modern.scoring_figures import STYLE, INK, BLUE, TEAL, OCHRE, MUTED
from .inputs import read, OUT, FIG, H, LOW, GOALS, V, SIGNED

COLORS = {"Europe":BLUE,"International":TEAL}
NAMES = ["Four cells (%)","Signed ρ","Median |ρ|","Absolute contrast","Goals per match","Four cells (%)"]


def page(title,note,n=1,rows=1,width=12):
    fig,ax=plt.subplots(rows,n,figsize=(width,6.6 if rows==1 else 9.5),squeeze=False)
    fig.subplots_adjust(left=.095,bottom=.16 if rows==1 else .105,right=.965,
                        top=.78 if rows==1 else .83,hspace=.48,wspace=.31)
    fig.text(.055,.923,title,weight="bold",size=20)
    fig.text(.055,.866,note,color=MUTED,size=10)
    fig.text(.055,.025,"Study 3   /   Descriptive estimates     •     A   Poisson → DC      B   DC → weighted DC     •     Positive gains favor the candidate",size=9,color=MUTED)
    for a in ax.flat:
        a.set_axisbelow(True)
        a.grid(axis="y",color="#E0E7EA")
        a.tick_params(labelsize=9)
    return fig,ax.ravel()


def save(fig,name):
    fig.savefig(FIG/(name+".png"),dpi=300)
    plt.close(fig)


def scatter(ax,g,i,combined=False):
    h=H[i]
    x,y=h["feature"],h["outcome"]
    for label,b in g.groupby("sample"):
        ax.scatter(b[x],b[y]*1000,c=COLORS[label],marker="o" if label=="International" else "s",s=32)
    line=np.polyfit(g[x],g[y]*1000,1)
    ends=np.array([g[x].min(),g[x].max()])
    ax.plot(ends,np.polyval(line,ends),c=INK if combined else TEAL,lw=1.5)
    ax.axhline(0,color=MUTED,lw=.7)
    ax.set_xlabel(NAMES[i])
    ax.set_ylabel(y[0]+" gain × 1,000",size=10)
    ax.set_title(f"H{i+1}     r = {g[x].corr(g[y]):+.3f}",size=12)


@plt.rc_context(STYLE)
def draw():
    FIG.mkdir(parents=True,exist_ok=True)
    def table(name):
        return read(OUT,name)
    x=table("international_competition_features")
    c=table("combined_competition_features")
    p=table("european_international_performance_comparison")
    f,axes=page("Pooled test gains","Primary comparison   /   Teal   International     •     Blue   Europe     •     Gains multiplied by 1,000",2)
    for ax,metric in zip(axes,["log_loss","rps"]):
        for j,(label,color) in enumerate(COLORS.items()):
            g=p[(p.metric==metric)&p["sample"].eq(label)].sort_values("comparison")
            vals=g[["match_gain","equal_gain"]].values.flatten()*1000
            bars=ax.bar(np.arange(4)+.35*(j-.5),vals,width=.34,color=color)
            ax.bar_label(bars,fmt="%.2f",size=9,padding=3)
        ax.set_xticks(range(4),["A · match","A · league","B · match","B · league"])
        ax.margins(y=.16)
        ax.set_title("Log loss" if metric=="log_loss" else "RPS")
    save(f,"01_pooled")
    for name,title,indices in [
        ("02_h1","H1   Low-score frequency and correction gain",[0]),
        ("03_h2_h3","H2 and H3   Validation dependence and correction gain",[1,2]),
        ("04_h4","H4   Validation residual contrast and correction gain",[3]),
        ("05_h5_h6","H5 and H6   Scoring environment and weighting gain",[4,5])]:
        level="Primary" if indices==[0] else "Secondary"
        f,axes=page(title,level+"   /   19 international leagues     •     Pairwise log loss     •     Straight lines show descriptive fits",len(indices))
        for ax,i in zip(axes,indices):
            scatter(ax,x,i)
        save(f,name)
    f,(ax,)=page("Association estimates across samples","Primary H1 and secondary H2–H6   /   Teal circles   International     •     Blue squares   Europe     •     Pairwise log loss")
    a=table("international_hypothesis_associations").query("metric=='log_loss'")
    for i,r in enumerate(a.itertuples()):
        ax.plot([r.europe_pearson,r.pearson],[i,i],color="#ABC2C8",lw=2)
    ax.scatter(a.europe_pearson,a.id,color=BLUE,s=70,marker="s")
    ax.scatter(a.pearson,a.id,color=TEAL,s=70)
    ax.set(xlabel="Pearson correlation",xlim=(-1,1))
    ax.axvline(0,c=MUTED,lw=.8)
    ax.invert_yaxis()
    save(f,"06_correlations")
    f,axes=page("Thirty-league supplementary analysis","Supplementary   /   International circles and European squares     •     Combined lines and Pearson estimates     •     Pairwise log loss",3,2,14)
    for i,ax in enumerate(axes):
        scatter(ax,c,i,True)
    save(f,"07_combined")
    f,axes=page("Regional samples differ in size and composition","Exploratory   /   Pairwise log-loss gain × 1,000     •     Circles   Match weights     •     Crosses   Equal leagues     •     Counts in parentheses",2,width=14)
    f.subplots_adjust(left=.21)
    region=table("regional_descriptive_summary")
    for i,(ax,k) in enumerate(zip(axes,"AB")):
        b=region[(region.metric=="log_loss") & region.comparison.eq(k)]
        for j,r in enumerate(b.itertuples()):
            color=BLUE if r.sample=="Europe" else TEAL
            ax.scatter(r.match_gain*1000,j,c=color,s=55)
            ax.scatter(r.equal_gain*1000,j+.14,c=color,marker="x",s=55)
        ax.set_yticks(range(len(b)),[f"{u} ({v})" for u,v in zip(b["sample"],b.competitions)] if not i else [""]*len(b))
        ax.invert_yaxis()
        ax.axvline(0,color=INK,lw=.7)
        ax.set_title("Comparison "+k)
    save(f,"08_regions")
    f,axes=page("Validation coverage and decay selection","Exploratory   /   International leagues ordered by eight-configuration coverage     •     Orange highlights K2, Qatar and UAE",2)
    b=x.sort_values(V)
    for ax,k,label in zip(axes,[V,"selected_decay_xi"],["Common validation fixtures (%)","Selected daily decay"]):
        ax.scatter(b[k],b.league,c=[OCHRE if l in ["K2","QAT","UAE"] else TEAL for l in b.league])
        ax.set_xlabel(label)
    save(f,"09_coverage")
    f,axes=page("How individual omissions move the estimates","Prespecified sensitivity   /   International log-loss gains     •     Lines show full estimates     •     Orange marks the largest absolute shift",3,2,14)
    omit=table("leave_one_competition_out").query("metric=='log_loss'")
    for ax,(h,b) in zip(axes,omit.groupby("id")):
        j=b.change_pearson.abs().idxmax()
        ax.axhline(a.loc[a.id.eq(h),"pearson"].item(),c=INK,lw=1)
        ax.scatter(b.omitted,b.pearson,c=[OCHRE if k==j else TEAL for k in b.index],s=22)
        ax.tick_params(axis="x",rotation=90,labelsize=7)
        ax.set_title(h+"   ·   Pearson after omission",size=11)
    save(f,"10_omissions")
    f,axes=page("Contrasting leagues selected after evaluation","Exploratory cases   /   Teal   International     •     Blue   Europe     •     A and B show pairwise log-loss gains × 1,000",3,width=13)
    b=table("international_comparative_case_studies")
    for ax,k,label in zip(axes,[LOW,"A_log_loss_delta","B_log_loss_delta"],["Four cells (%)","A gain","B gain"]):
        if k!=LOW:
            ax.axvline(0,c=MUTED,lw=.8)
        ax.scatter(b[k]*(1 if k==LOW else 1000),b.league,c=b["sample"].map(COLORS))
        ax.set_xlabel(label)
    save(f,"11_cases")
    f,axes=page("Where the low-score mass moves","Exploratory   /   5,124 international test fixtures     •     Unweighted DC compared with Poisson     •     Percentage points",2)
    f.subplots_adjust(top=.72)
    b=table("pooled_scoreline_diagnostics")
    y=np.arange(len(b))
    for j,(k,color,label) in enumerate([("A_direct",TEAL,"Fixed-rate correction"),("A_rates",OCHRE,"Rate change")]):
        axes[0].bar(y+(j-.5)*.35,100*b[k],.33,color=color,label=label)
    for k,color,label in [("P",INK,"Poisson"),("DC",TEAL,"DC"),("W",OCHRE,"Weighted DC")]:
        axes[1].scatter(y,100*b[k+"_residual"],color=color,label=label,s=55)
    for ax,title in zip(axes,["Change in predicted share","Observed minus predicted share"]):
        ax.set_title(title,pad=28,size=13)
        ax.axhline(0,c=INK,lw=.7)
        ax.set_xticks(y,["0–0","0–1","1–0","1–1","All four"])
        ax.legend(ncol=3,loc="lower center",bbox_to_anchor=(.5,1),fontsize=9)
    save(f,"12_redistribution")


if __name__=="__main__":
    draw()
