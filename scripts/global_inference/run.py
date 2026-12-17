"""CLI for prespecified inference. No automatic refitting."""
import argparse
from time import monotonic
from .base import (check,CACHE,metadata,read,PRE,require,sha,ROOT,pd,np,CONF,save)
from .stats import Store,compute


def designs(x,b):
    registry=read(PRE,"international_sensitivity_analysis",keep_default_na=False)
    for (name,omit,k),g in registry.groupby(["variant","omitted","comparison"]):
        if name=="primary":
            continue
        roster=x[x.league.isin(g.included.iloc[0].split())]
        rows=b
        if name=="groups_test":
            rows=b[~b.competition_stage.isin(["championship","qualification_group","relegation_group"])]
        if name=="context_test":
            rows=b[b.venue_context.eq("unknown")]
        yield roster,rows,name,k,dict(omitted=omit,three=name=="three")
    for k in "AB":
        for sync in (False,True):
            for weeks in (1,2,4):
                if not sync and weeks==1:
                    continue
                yield x,b,"synchronized" if sync else "long_blocks",k,dict(weeks=weeks,sync=sync)
        yield x,b,"cluster",k,dict(cluster=True)


def infer(section,cache=CACHE/"statistics"):
    x,b=check()
    store=Store(cache,dict(driver=metadata(__file__)["source"]))
    output=[[],[],[],[]]
    start=monotonic()
    if section in ("all","pooled","h1","secondary"):
        for k in "AB":
            if section=="h1" and k=="B":
                continue
            result=compute(store,x,b,"primary",k,section=section)
            for dst,src in zip(output,result):
                dst.extend(src)
            print(section,k,store.hits,store.new,round(monotonic()-start,1),flush=True)
    if section in ("all","reuse"):
        for i,(g,f,name,k,options) in enumerate(designs(x,b)):
            result=compute(store,g,f,name,k,**options)
            for dst,src in zip(output,result):
                dst.extend(src)
            print(i,name,k,store.hits,store.new,round(monotonic()-start,1),flush=True)
    return tuple(pd.DataFrame(rows) for rows in output),store


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("step",choices=["pooled","h1","secondary","reuse","all"])
    args=parser.parse_args()
    outputs,store=infer(args.step)
    for name,table in zip(("performance","league","associations","blocks"),outputs):
        if len(table):
            save(store.path/"summaries"/args.step/(name+".csv"),table)
    print("cache hits",store.hits,"new",store.new)
