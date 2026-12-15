"""Task 14B tests use synthetic records without downloading any data."""
from datetime import date
from zipfile import ZipFile

import pandas as pd
import pytest

from scripts.international.normalize import cycle, goals, normalize, parse_time, stable_id, stage, staging
from scripts.international.report import chronology, structural
from scripts.international.sources import acquire, config, digest, football_data, kaggle, openfootball


def fixture(**changes):
    return dict(dict(code="BRA",source="FD",locator="BRA.csv:2",home="Club A",away="Club B",
                     date="02/01/2025",time="01:00",hg="1",ag="0",result="H",status="reported",
                     label="2025",tournament="Serie A"),**changes)


def test_date_and_clock():
    d, utc, basis = parse_time("02/01/2025","01:00","FD","America/Sao_Paulo")
    assert str(d)=="2025-01-01" and basis=="London_assumed"
    assert utc.endswith("+00:00")
    assert parse_time("02/01/2025","","FD","America/Sao_Paulo")[1]==""
    assert cycle("BRB",date(2021,1,29),"annual")==2020
    assert cycle("MEX",date(2023,6,30),"split-cross")==2023
    assert cycle("THA",date(2020,2,14),"cross")==2020
    assert cycle("SAU",date(2020,9,9),"cross")==2019


@pytest.mark.parametrize("code,y,day,expected",[
    ("J2",2026,"2026-03-01","transition"), ("J2",2025,"2025-12-07","postseason"),
    ("MEX",2025,"2026-04-26","regular"), ("MEX",2025,"2025-11-23","postseason"),
    ("USA",2025,"2025-10-18","regular"), ("USA",2025,"2025-10-22","postseason"),
    ("CHN",2021,"2022-01-03","second_phase"), ("CHN",2021,"2022-01-12","promotion"),
])
def test_stage_without_row_position(code,y,day,expected):
    assert stage(code,date.fromisoformat(day),y,"A","B")==expected


def test_preserve_missing_conflicts_and_provenance():
    rows = [fixture(),fixture(hg="2",locator="BRA.csv:3"),
            fixture(home="C",date="bad",hg="",locator="BRA.csv:4")]
    d = staging(pd.DataFrame(rows),config())
    assert d.match_id.nunique()==2
    assert d["flags"].str.contains("conflict").sum()==2
    assert d["flags"].str.contains("invalid_date_or_label").sum()==1
    assert d.regulation_home_goals.isna().all()
    assert set(d.locator)=={r["locator"] for r in rows}
    assert d.neutral_venue.eq("unknown").all()
    assert not d.screened.any()


def test_unknown_hf_link_and_extra_time():
    r = normalize(fixture(source="HF",status="AET",sid="42"),config().loc["BRA"])
    assert "untrusted_league_link" in r["flags"] and "status_AET" in r["flags"]
    assert stable_id("HF","BRA","42","today","A","B")==r["match_id"]
    assert stable_id("KG","BRA","42","today","A","B")!=r["match_id"]
    assert goals(-1,1) is None and goals(1.5,0) is None


def test_chronological_checks():
    r = chronology(pd.DataFrame({"kickoff_utc":["11","10","10",""],"clock_basis":["UTC"]*4}))
    assert r["out_of_order"]==1 and r["simultaneous_rows"]==2 and r["missing_clock"]==1


def test_double_booked():
    d = staging(pd.DataFrame([fixture(),fixture(away="C")]),config())
    assert d["flags"].str.contains("team_double_booked").all()


def test_slots_not_counts():
    d = staging(pd.DataFrame([fixture(),fixture(home="Club B",away="Club A",date="04/02/2025")]),config())
    assert structural("BRA",2025,d)=="structural"
    assert structural("BRA",2025,d.iloc[:1])=="incomplete"


def test_acquisition_hash_guard(tmp_path):
    p = tmp_path/"keep"
    p.write_bytes(b"prior")
    acquire("",p,digest(b"prior"))
    with pytest.raises(ValueError):
        acquire("",p,digest(b"new"))
    assert p.read_bytes()==b"prior"


def test_readers(tmp_path):
    p = tmp_path/"BRA.csv"
    p.write_text("Season,League,Date,Time,Home,Away,HG,AG,Res\n2025,A,12/02/2025,19:00,A,B,1,0,H\n")
    assert next(football_data(p,"BRA"))["locator"]=="BRA.csv:2"
    z = tmp_path/"a.zip"
    with ZipFile(z,"w") as archive:
        archive.writestr("a/brazil/2020_br2.txt","▪ Matchday 1\nFri Jan 29\n19:00  Club A  v Club B  1-0 (0-0)\nC v D\n")
        archive.writestr("campeonato-brasileiro-full.csv","ID,rodata,data,hora,mandante,visitante,mandante_Placar,visitante_Placar\n1,2,12/02/2025,19:00,A,B,1,0\n")
    a,b = list(openfootball(z))
    assert a["date"]=="29/01/2021" and a["code"]=="BRB" and b["status"]=="unscored"
    assert next(kaggle(z))["round"]=="2"


def test_registry():
    c = config()
    assert len(c)==30 and c.league_id.is_unique
    assert c.loc["ARG","research_status"]=="previously_examined"
    assert c.loc["J2","end_year"]==2025 and c.loc["USA","grade"]!="A"
