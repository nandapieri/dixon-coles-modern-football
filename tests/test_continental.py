"""Descriptive-only checks using frozen archives where available."""
import numpy as np
import pandas as pd
import pytest
from scripts.continental import inputs as src
from scripts.continental.build import build
from scripts.continental.describe import aggregate, relation, pooled, hypotheses, FEATURES, OUTCOMES


def test_descriptive_regression_and_missing():
    g=pd.DataFrame(dict(league=list("ABCDE"),a=[1,2,3,np.inf,np.nan],b=[1,3,5,7,9]))
    r=relation(g,"a","b")
    assert r["missing_units"]=="D E" and r["n"]==3
    assert [r[k] for k in ("slope","intercept","r_squared","pearson","spearman")]==pytest.approx([2,-1,1,1,1])
    assert np.isnan(relation(g.assign(b=3),"a","b")["pearson"])
    assert relation(g.iloc[:2],"a","b")["status"]=="insufficient observations"


def test_scope_and_reference():
    e=src.europe()
    assert set(e.league)==set(src.CONF["european_reference"])
    with pytest.raises(ValueError):
        hypotheses(e.assign(league="ARG"),"invalid")
    with pytest.raises(ValueError):
        src.combine(e,e)


def test_weighted_gain_and_denominators():
    g=pd.DataFrame(dict(test_n=[3,2],A_paired_matches=[3,1],A_log_loss_delta=[.2,-.1],
                        A_log_loss_base=[1.,2.]))
    r=pooled(g,"A","log_loss")
    assert r["match_gain"]==pytest.approx(.125)
    assert r["equal_gain"]==pytest.approx(.05)
    assert r["coverage_pct"]==80 and r["improved_pct"]==50


def test_jurisdictions_average_before_pooling():
    cols=FEATURES+OUTCOMES+[f"{k}_{m}_base" for k in "AB" for m in src.METRICS]
    g=pd.DataFrame({c:[1,3,6] for c in cols})
    g=g.assign(league=["K1","K2","USA"],jurisdiction=["Korea","Korea","USA and Canada"],
               region=["Asia","Asia","North and Central America"])
    a=aggregate(g)
    assert len(a)==2 and a.A_log_loss_delta.tolist()==[2,6]


@pytest.mark.skipif(not (src.destination(False)/"fixture_level_losses.csv").exists(),
                    reason="Local forecast archives required")
def test_independent_rebuild(tmp_path):
    tables=build(tmp_path)
    for name in [*tables,"task19_input_manifest"]:
        assert (tmp_path/(name+".csv")).read_bytes()==(src.OUT/(name+".csv")).read_bytes(),name
    x=tables["international_competition_features"]
    frozen=src.read(src.destination(False),"pretest_explanatory_features").sort_values("league")
    pd.testing.assert_frame_equal(x[frozen.columns],frozen.reset_index(drop=True))
    assert set(x.league)==set(src.CONF["primary"]) and len(x)==19
    assert x.jurisdiction.nunique()==16 and x.region.nunique()==5
    assert x.set_index("league").loc["AUS","region"]=="Oceania"
    c=tables["combined_competition_features"]
    assert c.league.nunique()==30 and "ARG" not in set(c.league)
    assert set(tables["argentina_supplementary_comparison"].research_status)=={"previously_examined"}
    b=tables["task19_fixture_index"]
    assert [len(b),b.pair_A.sum(),b.pair_B.sum(),b.common_three.sum()]==[5215,5127,5124,5124]
    assert b.common_three.equals(b.pair_A & b.pair_B)
    assert b.week_start.dt.day_of_week.eq(0).all()
    for k in "AB":
        for m in src.METRICS:
            delta=b.groupby("league")[k+m+"_gain"].mean()
            np.testing.assert_allclose(delta,x[k+"_"+m+"_delta"],atol=1e-14)
    s=tables["international_sensitivity_analysis"]
    assert set(s[s.variant=="volume"].excluded)=={"AUS IND K2 QAT UAE"}
    assert set(s[s.variant=="coverage"].excluded)=={"IND K2"}
    assert set(s[s.variant=="positive"].id)=={"H5","H6"}
    assert s[s.variant=="context_test"].change_pearson.eq(0).all()
    assert s[s.variant=="groups_test"].eligible.eq(5114).all()
    assert set(s[s.variant=="three"].paired)=={5124}
    assert [s[s.variant==k].omitted.nunique() for k in ["league","jurisdiction","region"]]==[19,16,5]
    assert not set(s.variant).intersection({"cluster","calendar","synchronized","long_blocks"})
    assert x.validation_common_n.sum()==4921
    assert x.set_index("league").loc["K2","validation_common_pct"]==pytest.approx(12700/234)
    assert tables["international_low_score_redistribution"].max_raw_mass_error.max()<=1e-12
