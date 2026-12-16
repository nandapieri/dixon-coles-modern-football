"""Fixture eligibility for Task 15. No profile statistics enter these rules."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "results/tables/international_data_audit"
OUT = ROOT / "results/tables/international_scoring_profiles"
FIG = ROOT / "results/figures/international_scoring_profiles"
STAGE = ROOT / "data/processed/international_matches_staging.csv"
CANDIDATES = STAGE.with_name("international_matches_candidates.csv")
RULES = ROOT / "docs/study3_data_eligibility_assessment.md"
INITIAL = "BRA BRB CHL JPN J2 MEX SAU THA ALG MAR QAT UAE".split()
ADDITIONAL = "USA K1 K2 AUS CHN ECU IND".split()
POOL = INITIAL + ADDITIONAL + ["ARG"]
END = {code:2025 for code in POOL} | dict(BRA=2026, CHN=2026, ARG=2026, MAR=2024)
CROSS = set("MEX SAU THA ALG MAR QAT UAE AUS IND".split())
# Workloads before removing disciplinary results. Years denote cycle opening labels.
SLOTS = {
    "BRA":[380]*6,"BRB":[380]*6,"CHL":[306,272,240,240,240,240],
    "JPN":[306,380,306,306,380,380],"J2":[462]*4+[380]*2,"MEX":[306]*6,
    "SAU":[240]*3+[306]*3,"THA":[240]*6,"ALG":[380,306]+[240]*4,
    "MAR":[240]*6,"QAT":[132]*6,"UAE":[182]*6,"USA":[292,459,476,493,493,510],
    "K1":[162]+[228]*5,"K2":[135,180,220,234,234,273],
    "AUS":[156,156,156,162,169,156],"CHN":[176,306]+[240]*4,
    "IND":[110,110,110,132,156,91],"ECU":[240]*5+[312],"ARG":[494,574,574,574,480,480],
}
REGULAR_END = {
    "AUS":"2021-06-10 2022-05-10 2023-04-29 2024-05-01 2025-05-04 2026-04-26".split(),
    "IND":"2021-02-28 2022-03-07 2023-02-26 2024-04-15 2025-03-12 2026-05-21".split(),
    "ECU":"2020-12-20 2021-11-28 2022-10-23 2023-12-03 2024-12-01 2025-09-28".split(),
    "K1":"2020-09-20 2021-10-24 2022-09-18 2023-10-08 2024-10-06 2025-10-18".split(),
}
# Calendar and home-side anchors refer to staging, before corrections.
ADMIN = {
    "ALG": [("2021-03-17","Paradou AC"),("2021-05-16","RC Relizane"),
            ("2021-05-30","AS AIN Mlila"),("2024-03-02","US Souf")],
    "AUS":[("2022-02-23","Western United"),("2022-02-26","Sydney")],
    "CHL":[("2022-10-15","Antofagasta"),("2023-03-13","Coquimbo Unido")],
    "ECU":[("2020-10-02","Deportivo Cuenca"),("2020-11-28","El Nacional"),
           ("2021-02-19","Universidad Catolica"),("2021-04-12","Barcelona SC"),
           ("2022-02-20","Guayaquil City FC"),("2025-12-19","El Nacional")],
    "IND":[("2024-03-08","Jamshedpur")],"JPN":[("2021-06-20","Urawa Reds")],
    "K1":[("2021-09-18","Gwangju FC")],
    "MEX":[("2021-02-20","Atlas"),("2022-03-05","Queretaro")],
    "SAU":[("2025-02-28","Al Orubah")],"THA":[("2020-09-13","Port FC")],
    "UAE":[("2020-11-26","Al-Jazira"),("2021-09-10","Emirates Club"),
           ("2023-02-17","Al-Wasl FC"),("2024-04-27","Ajman")],
}
ALIASES = {
    "BRB":{"Palmeiras":"América MG","remo":"Remo","Atletico Paranaense":"Athletico-PR",
           "Atletico Goianiense":"Atletico GO","Chapecoense-sc":"Chapecoense-SC"},
    "J2":{"Jubilo Iwata":"Iwata","Fagiano Okayama":"Okayama","Machida Zelvia":"Machida",
          "Tokyo Verdy":"Verdy","Tokushima Vortis":"Tokushima","Shimizu S-pulse":"Shimizu S-Pulse"},
    "THA":{"Pattaya United":"Samut Prakan City"},
    "K1":{"Ulsan Hyundai FC":"Ulsan HD","Jeju United FC":"Jeju SK"},
    "K2":{"Asan Mugunghwa":"Chungnam Asan","Jeju United FC":"Jeju SK"},
    "IND":{"East Bengal II":"East Bengal","Minerva Punjab":"Punjab FC","ATK Mohun Bagan":"Mohun Bagan"},
    "ECU":{"Cuniburo":"Vinotinto Ecuador"},"ARG":{"Colon Santa FE":"Colon Santa Fe"},
}
HELD = {
    "COL":"Resolve semifinal groups, awarded outcomes and interrupted 2020 calendar",
    "CRC":"Reconcile split tournament boundaries, uneven groups and grand finals",
    "USL":"Obtain the 2020 regional cancellation ledger and regular round identifiers",
    "PER":"Reconcile withdrawals, postponed fixtures and changing playoff access",
    "RSA":"Reconcile Royal AM voids and promotion groups with the PSL register",
    "EGY":"Resolve simultaneous El Geish identities and the 2023/24 deficit",
    "TUN":"Reconstruct phase rosters and three administrative results",
    "NZ":"Missing regional stages and early cycles",
    "URU":"Missing Clausura and championship coverage",
    "PAR":"Missing Clausura coverage",
}


def cycle_label(code, year):
    return f"{year}/{str(year+1)[-2:]}" if code in CROSS else str(year)


def period(year,end):
    return {5:"development",4:"development",3:"development",2:"development",
            1:"validation",0:"test"}.get(end-year,"archive")


def valid_goals(s):
    v = pd.to_numeric(s,errors="coerce")
    return v.notna() & v.ge(0) & v.mod(1).eq(0)


def duplicate_mask(d):
    return d.match_id.duplicated(False) | d.duplicated(
        ["code","match_date","home_team","away_team"],keep=False)


def admissible(d):
    # The 2020 MLS override requires both an explicit phase and the sole FD flag.
    special = (d.code.eq("USA") & d.cycle_year.eq(2020) & d.source.eq("FD") &
               d["flags"].eq("regulation_unknown") & d.competition_stage.eq("regular"))
    linked = d.source.eq("FD") | (d.source.eq("HF") & d.api_id.ne(""))
    status = (d.source.eq("FD") & d.match_status.eq("reported")) | (d.source.eq("HF") & d.match_status.eq("FT"))
    clean = d["flags"].eq("") & d.quality_status.isin(["screened","review"])
    phase = d.competition_stage.isin(["regular","championship","relegation_group","qualification_group","group"])
    return ((clean | special) & linked & status & phase & d.home_team.ne(d.away_team)
            & valid_goals(d.raw_hg) & valid_goals(d.raw_ag) & ~duplicate_mask(d))


def phase_labels(g,code,year):
    stage = g.competition_stage.copy()
    if code == "USA" and year == 2020:
        stage[:] = "regular"
        stage.loc[g.match_date.between("2020-07-25","2020-08-11") | g.match_date.gt("2020-11-08")] = "postseason"
    if code == "ARG":
        stage.loc[stage.eq("regular_candidate")] = "group"
    if code in REGULAR_END:
        late = g.match_date.gt(REGULAR_END[code][year-2020])
        if code != "K1":
            stage[:] = "regular"
            stage.loc[late] = "postseason"
        if code == "K1":
            late &= stage.eq("regular")
            split = g[late]
            anchor = "Jeonbuk Motors" if year in (2020,2021,2022,2023,2025) else "Ulsan Hyundai FC"
            top = {anchor} | set(split.loc[split.home_team.eq(anchor),"away_team"]) | set(split.loc[split.away_team.eq(anchor),"home_team"])
            if len(top)!=6 or (split.home_team.isin(top)!=split.away_team.isin(top)).any():
                raise ValueError(f"K1 split mismatch {year}")
            stage.loc[late] = "relegation_group"
            stage.loc[late & g.home_team.isin(top)] = "championship"
        if code=="ECU" and year==2025:
            stage.loc[late] = "qualification_group"
            stage.loc[late & g.home_team.isin(["Independiente del Valle","Universidad Catolica","Orense SC",
                                                  "Libertad","LDU de Quito","Barcelona SC"])] = "championship"
            stage.loc[late & g.home_team.isin(["Manta FC","Cuniburo","Mushuc Runa SC","Tecnico Universitario"])] = "relegation_group"
    if code=="CHN" and year==2021:
        top = ["Shandong Taishan","Shanghai Port","Guangzhou FC","Changchun Yatai",
               "Beijing Guoan","Shenzhen","Guangzhou City","Hebei"]
        stage.loc[g.competition_stage.eq("first_phase")] = "group"
        stage.loc[g.competition_stage.eq("second_phase")] = "relegation_group"
        stage.loc[g.competition_stage.eq("second_phase") & g.home_team.isin(top)] = "championship"
    return stage
