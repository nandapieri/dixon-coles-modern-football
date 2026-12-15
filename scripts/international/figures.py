"""Audit graphics follow the Study 2 palette and editorial typography."""
import matplotlib.pyplot as plt
import pandas as pd
from dixon_coles_modern.scoring_figures import BLUE, MUTED, OCHRE, STYLE, TEAL
from .sources import FIG


def chart(name, title, subtitle, draw, tall=False):
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(11,10.6 if tall else 6))
        fig.subplots_adjust(left=.24 if not tall else .12, right=.95, top=.85 if tall else .78, bottom=.12 if tall else .2)
        fig.text(.055,.935 if tall else .90,title,fontsize=20,weight="bold")
        fig.text(.055,.896 if tall else .84,subtitle,fontsize=10,color=MUTED)
        fig.text(.055,.032,"International data audit  •  15 December 2026  •  Provisional coverage",color=MUTED,fontsize=9)
        ax.set_axisbelow(True)
        ax.xaxis.grid(color="#DFE6EB")
        draw(ax)
        fig.savefig(FIG/(name+".png"),dpi=300)
        plt.close(fig)


def figures(d,cycles,grades):
    FIG.mkdir(parents=True,exist_ok=True)
    order = grades.sort_values(["grade","code"]).code.tolist()[::-1]
    colors = {"A":TEAL,"B":BLUE,"C":OCHRE,"D":MUTED}
    def timeline(ax):
        for i, code in enumerate(order):
            rows = cycles[cycles.code.eq(code)].dropna(subset=["recorded_start","recorded_end"])
            ax.hlines([i]*len(rows),pd.to_datetime(rows.recorded_start),pd.to_datetime(rows.recorded_end),
                      color=rows.period.map(lambda x: TEAL if x!="archive" else "#B8C6D0"),lw=5)
        ax.set_yticks(range(len(order)),order)
        ax.xaxis_date()
        ax.tick_params(axis="x",labelrotation=25)
    chart("historical_coverage","Recorded match spans by cycle",
          "Teal marks planning windows. Grey marks other history. Spans can contain missing fixtures.",timeline,True)
    def fixtures(ax):
        x = grades.set_index("code").loc[order]
        left = 0
        for p,col in zip(("development","validation","test"),(BLUE,OCHRE,TEAL)):
            ax.barh(order,x[p+"_n"],left=left,color=col,label=p.title())
            left = left+x[p+"_n"]
        ax.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,-.05))
    chart("fixtures","Fixture availability in planning windows",
          "Includes review rows and held competitions. Quarantined rows are excluded.",fixtures,True)
    new = grades[grades.research_status=="new"]
    def geography(ax):
        counts = new.groupby(["region","grade"]).size().unstack(fill_value=0)
        left = 0
        for grade in counts:
            ax.barh(counts.index,counts[grade],left=left,label=grade,color=colors[grade])
            left += counts[grade].copy()
        ax.set_ylabel("")
        ax.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,-.1))
    chart("geography","Regional coverage of new candidates",
          "Competition counts by geographic region and grade. Argentina is excluded.",geography)
    def eligibility(ax):
        counts = new.grade.value_counts().reindex(list(colors),fill_value=0)
        bars = ax.barh(["Further assessment","Conditional","Ineligible","Unverified"],counts,color=list(colors.values()))
        ax.bar_label(bars,padding=5)
        ax.invert_yaxis()
        ax.set_xlim(0,counts.max()*1.14)
    chart("eligibility","Preliminary eligibility","New competitions only. Grades remain provisional.",eligibility)
    def quality(ax):
        counts = d.groupby(["source","quality_status"]).size().unstack(fill_value=0)
        left = 0
        for state,col in [("quarantine",OCHRE),("screened",TEAL),("review",BLUE)]:
            ax.barh(counts.index,counts[state],left=left,label=state,color=col)
            left += counts[state].copy()
        ax.set_ylabel("")
        ax.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,-.1))
    chart("quality","Record disposition by provider",
          "Includes overlapping sources, schedules and records with uncertain competition links.",quality)
