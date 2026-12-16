"""Descriptive plots. No associations or uncertainty estimates."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dixon_coles_modern.scoring_figures import STYLE, INK, BLUE, TEAL, OCHRE
from scripts.profiles.figures import canvas
from .engine import ROOT, TABLES, preflight
from .locks import verify

FIG = ROOT / "results/figures/international_model_evaluation"
LABELS = {"poisson":"Poisson","dixon_coles":"DC","dixon_coles_weighted":"Weighted DC"}


def save(f,name):
    f.text(.045,.026,"Study 3    /    19 primary competitions    •    Argentina excluded    •    Descriptive estimates",
           color=INK,size=9,bbox=dict(facecolor="white",edgecolor="white",pad=5))
    f.savefig(FIG/(name+".png"),dpi=300)
    plt.close(f)


def panel(title,note,n=1):
    f,axes = canvas(title,note,n,tall=True)
    f.texts[-1].remove()
    f.subplots_adjust(left=.12,top=.825,right=.94,wspace=.3)
    return f,axes


@plt.rc_context(STYLE)
def draw():
    preflight()
    for name in ["validation_selection","pretest_feature","execution"]:
        verify(TABLES,name)
    FIG.mkdir(parents=True,exist_ok=True)
    def read(name):
        return pd.read_csv(TABLES/(name+".csv"))
    d = read("validation_decay_results")
    s = read("cross_league_model_summary").set_index("league").sort_index()
    y = np.arange(len(s))
    f,(ax,) = panel("Validation log loss by daily decay","Weighted DC   •   Common validation IDs across eight configurations   •   Box marks the minimum")
    grid = d[d.model.eq("dixon_coles_weighted")].pivot(index="league",columns="decay_xi",values="log_loss")
    ax.grid(False)
    ax.imshow(grid,cmap="Blues",aspect="auto",alpha=.32)
    ax.set_xticks(range(6),[f"{v:g}" for v in grid.columns])
    ax.set_yticks(y,s.index)
    for (i,j),x in np.ndenumerate(grid.values):
        ax.text(j,i,f"{x:.6f}",ha="center",va="center",size=10,
                bbox=dict(edgecolor=TEAL,facecolor="none",pad=4) if j==grid.values[i].argmin() else None)
    save(f,"01_validation")
    f,(ax,) = panel("Selected decay and half-life","Daily decay on the horizontal axis   •   Labels give half-life in days")
    bars=ax.barh(s.index,s.selected_decay_xi,color=TEAL)
    ax.bar_label(bars,labels=["Uniform · ∞" if np.isinf(v) else f"{v:.1f} days" for v in s.half_life_days],padding=6)
    ax.set_xlim(0,.0086)
    save(f,"02_decay")
    for i,metric in enumerate(["log_loss","rps"],3):
        f,(ax,) = panel("Test "+("log loss" if i==3 else "RPS"),"Intersection of successful forecasts from all three models per competition   •   Lower is better")
        for j,(model,label) in enumerate(LABELS.items()):
            ax.scatter(s[model+"_"+metric],y+(j-1)*.19,c=[BLUE,TEAL,OCHRE][j],label=label,marker=["o","s","D"][j])
        ax.set_yticks(y,s.index)
        ax.legend(ncol=3,loc="lower center",bbox_to_anchor=(.5,1))
        save(f,f"0{i}_"+metric)
    f,axes = panel("Pairwise test gains","A   Poisson → DC      /      B   DC → weighted DC      •      Positive values favor the candidate",2)
    for ax,metric,title in zip(axes,["log_loss","rps"],["Log loss","RPS"]):
        ax.axvline(0,color=INK,lw=.8)
        for j,color in zip("AB",[TEAL,OCHRE]):
            ax.barh(y+(-.17 if j=="A" else .17),s[j+"_"+metric+"_delta"],height=.3,label=j,color=color)
        ax.set_yticks(y,s.index)
        ax.set_title(title)
        ax.legend(ncol=2,loc="lower left",bbox_to_anchor=(0,1))
        ax.tick_params(axis="x",labelsize=9)
    save(f,"05_gains")
    f,(ax,) = panel("Prediction coverage","Successful forecasts as a percentage of eligible fixtures   •   Common samples")
    for j,(label,values) in enumerate([("Validation · eight",d[d.selected].set_index("league").loc[s.index,"common_pct"]),
            ("Test · A",s.A_coverage_pct),("Test · B",s.B_coverage_pct),("Test · three",s.common_three_pct)]):
        ax.scatter(values,y+(j-1.5)*.18,c=[INK,TEAL,OCHRE,BLUE][j],label=label,s=29)
    ax.set_yticks(y,s.index)
    ax.legend(ncol=4,loc="lower center",bbox_to_anchor=(.5,1))
    save(f,"06_coverage")
    f,axes = panel("Unweighted DC dependence by fit date","One point per successful date   •   Vertical marks show league medians",2)
    rho=read("rho_fit_history")
    for ax,phase,title in zip(axes,["validation","test"],["Validation","Test · retrospective"]):
        for i,league in enumerate(s.index):
            values=rho.loc[rho.league.eq(league)&rho.period.eq(phase)&rho.model.eq("dixon_coles"),"rho"]
            ax.scatter(values,np.full(len(values),i),alpha=.22,s=17,color=BLUE)
            ax.scatter(values.median(),i,marker="|",s=160,c=OCHRE)
        ax.set_yticks(y,s.index)
        ax.set_title(title)
    save(f,"07_rho")
    f,axes=panel("Observed and predicted low scores","Retrospective test frequencies (%)   •   Three-model common sample   •   Diagonal indicates agreement",2)
    low=read("low_score_diagnostics")
    for ax,mask,title in [(axes[0],low.cell.ne("combined"),"Individual cells"),(axes[1],low.cell.eq("combined"),"Combined")]:
        b=low[mask]
        lo,hi=100*b[["observed","predicted"]].min().min(),100*b[["observed","predicted"]].max().max()
        ax.plot([lo,hi],[lo,hi],color=INK,lw=.8)
        for (m,label),c in zip(LABELS.items(),[BLUE,TEAL,OCHRE]):
            g=b[b.configuration.eq(m)]
            ax.scatter(100*g.observed,100*g.predicted,c=c,label=label,alpha=.7)
        ax.set(title=title,xlabel="Observed (%)",ylabel="Predicted (%)")
        ax.set_aspect("equal",adjustable="box")
    axes[0].legend(loc="upper left",fontsize=9)
    save(f,"08_low_scores")
