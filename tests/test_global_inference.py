"""Protocol guards and deterministic resampling for the international evaluation."""
import pytest
import pandas as pd
import numpy as np
from scripts.global_inference import base, stats as s, histories as h
from scripts.global_inference.alternatives import matched_rows, load_variant
from scripts.global_inference.run import designs


def test_locked_cohorts():
    x,b=base.check()
    assert set(x.league)==set(base.CONF["primary"]) and "ARG" not in set(b.league)
    assert len(x)==19 and (b.pair_A.sum(),b.pair_B.sum())==(5127,5124)
    for k in "AB":
        p=s.compare_data(x,b,k)
        np.testing.assert_allclose(p.groupby("league").log_loss_difference.mean(),
                                   x.set_index("league")[k+"_log_loss_delta"].sort_index())
    assert len(list(designs(x,b)))==111


def test_calendar_origin_and_synchronization():
    assert s.ORIGIN==pd.Timestamp("2024-08-26")
    data=pd.DataFrame(dict(league=list("AAABBB"),date=["2024-08-26","2024-09-01","2024-09-09"]*2,
                           log_loss_difference=[0.,0.,1.]*2,rps_difference=[0.,0.,2.]*2))
    t=s.calendar(data,2,True,100)
    assert t["calendar_blocks"]==2
    np.testing.assert_array_equal(t["counts"][:,0],t["counts"][:,1])
    assert s.calendar(data,4,False,10)["calendar_blocks"]==1
    assert np.array_equal(t["sums"],s.calendar(data,2,True,100)["sums"])


def test_weights_and_centering():
    draws=dict(counts=np.array([[1,3],[0,2]]),sums=np.array([[[1.],[0.]],[[0.],[1.]]]))
    for w,expected in [("match_weighted",.25),("equal_competition",.5)]:
        a=s.er.pooled_draws(draws,w)
        assert a[0,0]==expected and np.isnan(a[1,0])
    assert s.centered_p_value(1.,np.array([0.,1.,1.,2.]))==pytest.approx(.6)
    assert s.ci(np.zeros(50))["degenerate"]
    assert s.ci([np.nan])["invalid_replications"]==1


def test_associations():
    x=np.arange(4.)
    assert s.er.permutation_test(x,-x)["pearson"]==pytest.approx(2/24)
    assert np.isnan(s.er.permutation_test(x,x*0)["pearson"])
    result=s.association_result(x,x,np.tile(x,(100,1)),None,False)[0]
    assert result["conditional_ci_lower"]==pytest.approx(1)
    assert result["pairs_invalid_replications"]>0
    units=np.array(["a","a","b","c"])
    counts=s.cluster_weights(units,100)
    assert (counts[:,0]==counts[:,1]).all() and (counts[:,1:].sum(1)==3).all()
    assert s.association_result(x,x,None,units,False)[0]["cluster_ci_upper"]==pytest.approx(1)


def test_families():
    rows=[dict(family=f["family"],member=m,p_value=.01 if i==0 else np.nan)
          for f in base.CONF["families"] for i,m in enumerate(f["tests"].split())]
    t=s.adjust(rows)
    assert sorted(t.groupby("family").size())==[1,2,2,2,2,5,6,6,6]
    np.testing.assert_allclose(t.adjusted_p.dropna(),.01*t[t.p_value.notna()].family_size)
    assert t.adjusted_p.isna().sum()==23


def test_cache(tmp_path):
    store=s.Store(tmp_path,{"analysis":"a"})
    with pytest.raises(ZeroDivisionError):
        store.get("key",lambda:1/0)
    assert store.get("key",lambda:3)==store.get("key",lambda:1/0)==3
    assert store.hits==store.new==1
    with pytest.raises((ValueError,RuntimeError,AssertionError)):
        s.Store(tmp_path,{"analysis":"b"}).get("key",lambda:1)
    for path in ["one","two"]:
        base.save(tmp_path/path,pd.DataFrame({"n":[1,2]}))
    assert base.sha(tmp_path/"one")==base.sha(tmp_path/"two")


def test_scope_and_ordering():
    g=h.eng.sample()
    china=h.alter(g,"regular").query("code=='CHN'")
    assert "disconnected" in h.assess(china)
    assert set(h.alter(g,"china").query("code=='CHN'").cycle_year).isdisjoint({2021,2022})
    assert h.assess(h.alter(g,"mls").query("code=='USA'"))==""
    f=h.ALT/"mls"/"USA"
    if (f/"test.lock").exists():
        b,_,choice=load_variant(f)
        grid=base.read(f,"grid")
        assert choice.decay_xi==grid[grid.model==choice.model].sort_values(["log_loss","decay_xi"]).decay_xi.iloc[0]
        v=base.read(f,"validation_predictions")
        assert v.period.eq("validation").all() and v.training_last_date.lt(v.date).all()
        left,right=matched_rows(b,b.iloc[1:],"A")
        assert left.index.equals(right.index) and b.match_id.iloc[0] not in left.index
