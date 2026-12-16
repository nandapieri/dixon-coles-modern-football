"""Study 3 pre-test boundary and candidate construction."""
import hashlib
import pandas as pd
import pytest
from scripts.profiles import describe as stats, rules, selection, prepare


def fixture():
    return pd.DataFrame([dict(match_id="xyz",code="K1",cycle_year=2020,source="HF",api_id="91",
        match_date="2020-05-10",flags="",competition_stage="regular",match_status="FT",
        quality_status="screened",home_team="a",away_team="b",raw_hg=0,raw_ag=1)])


def test_one_source_per_fixture():
    a=fixture()
    assert rules.admissible(a).all()
    assert not rules.admissible(pd.concat([a,a.assign(match_id="abc")],ignore_index=True)).any()
    for change in (dict(api_id=""),dict(quality_status="quarantine"),dict(match_status="AET"),
                   dict(match_status="PEN"),dict(competition_stage="postseason"),dict(flags="administrative")):
        assert not rules.admissible(a.assign(**change)).any()
    assert rules.valid_goals(pd.Series([None,"1",0,-1,.3,"-"])).tolist()==[False,True,True,False,False,False]


def test_stage_and_calendar():
    a=fixture().assign(code="USA")
    assert rules.phase_labels(a.assign(match_date="2020-07-26"),"USA",2020).item()=="postseason"
    assert rules.phase_labels(a.assign(match_date="2020-07-15"),"USA",2020).item()=="regular"
    assert rules.cycle_label("MAR",rules.END["MAR"])=="2024/25"
    assert rules.period(2026,rules.END["JPN"])=="archive"
    assert rules.period(2024,rules.END["BRA"])=="development"
    assert rules.period(2025,rules.END["BRA"])=="validation"


def test_boundary_and_cells():
    a=pd.concat([fixture().assign(match_id=str(i),cycle_year=y,competitive_cycle_id=str(y),
        match_date=f"{y}-05-10",period=rules.period(y,2025),research_status="new",
        country="South Korea",competition="K League 1",region="Asia",neutral_venue="unknown",
        venue_context="unknown",regulation_home_goals=h,regulation_away_goals=b)
        for i,(y,h,b) in enumerate([(2020,0,0),(2021,0,1),(2022,1,1),(2023,1,0),(2024,2,2),(2025,9,9)])],
        ignore_index=True)
    p=stats.pretest_only(a)
    a.loc[5,"regulation_home_goals"]=99
    pd.testing.assert_frame_equal(p,stats.pretest_only(a))
    assert stats.profile(p).dc_low_score_pct.item()==80
    assert (stats.profile(p)[stats.LOW]==20).all().all()
    assert stats.scorelines(p).frequency.sum()==5
    with pytest.raises(ValueError):
        stats.profile(a)
    with pytest.raises(ValueError):
        stats.pretest_only(a.assign(period="development"))
    with pytest.raises(ValueError):
        stats.pretest_only(a.assign(code="ARG"))


def test_stability_and_reference():
    rows=pd.DataFrame({k:[1,2,3,4,5] for k in stats.STABILITY}).assign(league="L",period=["development"]*4+["validation"])
    result=stats.stability(rows,rows.iloc[[0]])
    assert result.sd.iloc[0]==pytest.approx(2.5**.5)
    assert result.span.eq(4).all() and result.validation_minus_development.eq(4).all()
    ref=stats.reference()
    assert set(ref.league)==set(stats.EUROPE)
    assert (ref[stats.LOW].sum(axis=1)-ref.dc_low_score_pct).abs().max()<1e-8


@pytest.mark.skipif(not rules.STAGE.exists() or not (rules.ROOT/"data/raw/task15/rsssfbrasil/2025.htm").exists(),
                    reason="Local non-redistributed snapshots required")
def test_rebuild_snapshots(tmp_path,monkeypatch):
    for module in (selection,prepare,stats):
        monkeypatch.setattr(module,"OUT",tmp_path)
        monkeypatch.setattr(module,"CANDIDATES",tmp_path/rules.CANDIDATES.name)
    g=selection.prepare()
    stats.describe()
    assert g.match_id.is_unique and g.loc[g.code=="ARG","research_status"].eq("previously_examined").all()
    assert g.loc[g.code!="ARG","research_status"].eq("new").all()
    src=pd.read_csv(rules.STAGE,usecols=["match_id","source","locator"],keep_default_na=False)
    assert len(g.merge(src,on=["match_id","source","locator"],validate="one_to_one"))==len(g)
    for f in rules.OUT.glob("*.csv"):
        assert hashlib.sha256(f.read_bytes()).digest()==hashlib.sha256((tmp_path/f.name).read_bytes()).digest(),f.name
