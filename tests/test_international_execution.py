"""Study 3 orchestration invariants, without new model fits."""
import json
import numpy as np
import pandas as pd
import pytest
from scripts.international_eval import engine as e, analysis as a, locks


def test_preflight_before_work(monkeypatch):
    def stop():
        raise ValueError("Frozen snapshot changed")
    monkeypatch.setattr(e,"validate",stop)
    with pytest.raises(ValueError,match="snapshot"):
        e.execute("validation")


def test_checkpoint_interruption_recovery(tmp_path):
    path = tmp_path/"day.json"
    info = {"training_sha256":"a","decay_xi":0}
    def interrupt():
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        e.checkpoint(path,info,interrupt)
    assert not path.exists() and path.with_suffix(".running").exists()
    payload = {"info":info,"diagnostics":{"fit_status":"fit_failed"}}
    assert e.checkpoint(path,info,lambda:payload)==(payload,False)
    assert e.checkpoint(path,info,interrupt)==(payload,True)
    with pytest.raises(ValueError,match="Incompatible"):
        e.checkpoint(path,dict(info,training_sha256="changed"))
    obj = json.loads(path.read_bytes())
    obj["payload"]["diagnostics"] = {}
    path.write_text(json.dumps(obj))
    with pytest.raises(ValueError):
        e.checkpoint(path,info)


def test_selections_locked(tmp_path,monkeypatch):
    monkeypatch.setattr(locks,"CACHE",tmp_path/"pins")
    monkeypatch.setattr(locks,"destination",lambda arg:tmp_path)
    with pytest.raises(ValueError):
        locks.authorize("test",False)
    with pytest.raises(ValueError):
        locks.authorize("validation",True)
    a.write(tmp_path,"choice",pd.DataFrame({"x":[1]}))
    locks.seal(tmp_path,"validation_selection",["choice.csv"])
    a.write(tmp_path,"choice",pd.DataFrame({"x":[1]}))
    (tmp_path/"choice.csv").write_text("changed")
    with pytest.raises(ValueError):
        locks.verify(tmp_path,"validation_selection")


@pytest.mark.skipif(not (e.ROOT/e.DATA).exists(),reason="Local snapshot required")
def test_domestic_dates_and_history():
    frame = e.sample()
    assert frame.code.nunique()==19 and "ARG" not in set(frame.code)
    assert set(e.sample(True).code)=={"ARG"}
    g = frame[frame.code.eq("MAR")]
    assert set(g[g.period.eq("test")].competitive_cycle_id)=={"2024/25"}
    for _,info,history,today,_ in e.jobs(g,"test",e.BASE,{}):
        assert history.date.max()<today.date.min()
        assert len(history)==info["n_training"]==(g.date<today.date.iloc[0]).sum()


def panel():
    rows=[]
    for spec in e.VALIDATION_SPECS:
        for i in range(3):
            missing = i==2 and spec.decay_xi==.007
            rows.append(dict(league="X",period="validation",match_id=str(i),model=spec.model,
                configuration=spec.name,decay_xi=spec.decay_xi,status="unseen_team" if missing else "ok",
                p_home=.5,p_draw=.3,p_away=.2,observed_outcome="H",date=str(i),
                competitive_cycle_id="2025",full_time_home_goals=0,full_time_away_goals=0,
                expected_home_goals=1.,expected_away_goals=1.,raw_grid_mass=1.,
                **{c:np.exp(-2) for c in a.SCORE_COLUMNS}))
    return pd.DataFrame(rows)


def test_validation_cohort_and_isolation():
    p=panel()
    fits=pd.DataFrame(dict(period=["validation"]*2,model=["dixon_coles"]*2,date=["a","b"],
                           fit_status=["ok"]*2,rho=[-.1,.1]))
    m,ids,x=a.selection(p,fits)
    assert ids==["0","1"] and m.n_expected.eq(3).all() and m.n_scored.eq(2).all()
    assert x["selected_decay_xi"]==0 and np.isinf(x["half_life_days"])
    assert x["validation_dc_rho_median_abs"]==.1 and x["validation_dc_rho_median"]==0
    with pytest.raises(ValueError):
        a.selection(p.assign(period="test"),fits)
    with pytest.raises(ValueError):
        a.selection(p[p.decay_xi!=.007],fits)
    p.loc[p.model.eq("dixon_coles"),"p_home"]+=1e-6
    with pytest.raises(ValueError,match="Zero decay"):
        a.check_zero(p)


def test_pairs_and_losses():
    g=panel().query("decay_xi == 0").assign(period="test")
    g.loc[g.model.eq("poisson")&g.match_id.eq("2"),"status"]="fit_failed"
    g=a.add_losses(g)
    assert g.log_loss.isna().sum()==1
    assert g.log_loss.dropna().iloc[0]==pytest.approx(-np.log(.5))
    assert g.rps.dropna().iloc[0]==pytest.approx((.25+.04)/2)
    rows,s,ids=a.pair_summary(g)
    assert len(ids)==2 and s["A_n"]==2 and s["B_n"]==3 and s["eligible"]==3
    assert all(r["tied"]==r["n"] for r in rows)
    with pytest.raises(ValueError):
        a.add_losses(g.assign(p_home=0,p_away=.7))

def test_status_preservation(monkeypatch):
    history=pd.DataFrame({"home_team":["A"],"away_team":["B"]})
    today=pd.DataFrame({"home_team":["A","C"],"away_team":["B","B"],
                        "date":["x","x"],"match_id":["1","2"]})
    def failed(*args):
        raise ValueError("Optimization failed with message: Iteration limit reached")
    monkeypatch.setattr(e,"fit_model",failed)
    out=e.compute({},history,today,e.BASE[0])
    assert out["diagnostics"]["fit_status"]=="fit_failed"
    assert [r["status"] for r in out["records"]]==["fit_failed","unseen_team"]
    assert out["records"][1]["error"]=="C"
    assert all("p_home" not in r for r in out["records"])


def test_nonfinite_and_zero_status_review():
    frame=panel()
    frame.loc[frame.model.eq("dixon_coles"),"status"]="unseen_team"
    with pytest.raises(ValueError):
        a.check_zero(frame)
    with pytest.raises(ValueError):
        a.low_scores(panel().assign(p_0_0=.5))


@pytest.mark.skipif(not (e.TABLES/"execution_manifest.csv").exists() or
                    not (e.TABLES/"test_predictions_international.csv").exists(),reason="Local evaluation required")
def test_primary_release():
    for name in ["validation_selection","pretest_feature","execution"]:
        locks.verify(e.TABLES,name)
    v=pd.read_csv(e.TABLES/"validation_common_sample.csv")
    f=pd.read_csv(e.TABLES/"pretest_explanatory_features.csv")
    assert len(f)==19 and "ARG" not in set(f.league)
    assert len(v)==f.validation_common_n.sum()
    p=pd.read_csv(e.TABLES/"test_predictions_international.csv",low_memory=False)
    assert len(p)==15645 and not p.match_id.isin(v.match_id).any()
    assert p.training_last_date.lt(p.date).all()
    assert p.loc[p.status.eq("unseen_team"),"match_id"].nunique()==26
    ok=p.status.eq("ok")
    repeated=a.add_losses(p)
    np.testing.assert_allclose(p.loc[ok,a.METRICS],repeated.loc[ok,a.METRICS],atol=1e-12)
    assert p.loc[~ok,a.METRICS].isna().all().all()
    choices=dict(zip(f.league,f.selected_decay_xi))
    w=p[p.model.eq("dixon_coles_weighted")]
    assert w.decay_xi.eq(w.league.map(choices)).all()
