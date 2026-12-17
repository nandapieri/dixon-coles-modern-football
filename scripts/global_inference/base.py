"""Protocol and data guards for Study 3 inference."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
from scripts.continental.inputs import (ROOT,T,OUT as PRE,H,CONF,REG,read,sha,require,guard,
                                        international,europe,EU,METRICS)
from scripts.international_eval.engine import atomic,digest,encode

OUT=T/"international_statistical_inference"
FIG=ROOT/"results/figures/international_statistical_inference"
CACHE=ROOT/"data/processed/study3_inference"
INPUT=PRE/"task19_input_manifest.csv"
SEED=20261210
B=10000
ORIGIN=pd.Timestamp("2024-08-26")
REFITS=[s["id"] for s in CONF["sensitivities"] if s["mode"]=="refit"]


def check():
    guard()
    manifest=read(PRE,"task19_input_manifest")
    require(len(manifest)==109,"Input manifest length")
    for row in manifest.itertuples():
        require(sha(ROOT/row.path)==row.sha256,"Changed "+row.path)
    x,b,v=international()
    require(x.jurisdiction.nunique()==16 and len(europe())==11,"Reference membership")
    require(len(H)==6 and len(CONF["families"])==9 and len(CONF["sensitivities"])==29,"Registry")
    require(CONF["inference"]["anchor"]==str(ORIGIN.date()),"Block anchor")
    for key,file in [("hypotheses","hypothesis_registry"),("families","statistical_test_families"),
                     ("sensitivities","sensitivity_analysis_registry"),("seeds","random_seed_registry")]:
        pd.testing.assert_frame_equal(pd.DataFrame(CONF[key]),read(REG,file),check_dtype=False)
    features=read(PRE,"international_competition_features")
    pd.testing.assert_frame_equal(x,features,check_dtype=False,check_exact=True)
    index=read(PRE,"task19_fixture_index")
    pd.testing.assert_frame_equal(index[b.columns.intersection(index.columns)],
                                  b[b.columns.intersection(index.columns)],check_dtype=False,check_exact=True)
    require(not set(features.league)&{"ARG"} and len(index)==5215,"Scope")
    return features,index


def fixed(path,data):
    if path.exists():
        require(path.read_bytes()==data,"Changed checkpoint "+str(path))
    else:
        atomic(path,data)


def save(path,table):
    fixed(path,table.to_csv(index=False,lineterminator="\n").encode())


def metadata(file):
    return dict(protocol=CONF["version"],inputs=sha(INPUT),source=sha(Path(file)),
                base=sha(Path(__file__)),bootstrap_seed=SEED,permutation_seed=SEED+1)


if __name__=="__main__":
    x,b=check()
    print(len(x),len(b),b.pair_A.sum(),b.pair_B.sum(),x.validation_common_n.sum())
