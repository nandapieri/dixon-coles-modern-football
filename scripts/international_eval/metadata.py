"""Joinable calendar and schedule metadata. No changes to the evaluation roster."""
from .engine import sample, destination
from .analysis import write
from .locks import verify


def export(arg=False):
    folder = destination(arg)
    verify(folder,"execution")
    g = sample(arg)
    g["jurisdiction"] = g.country
    g["pandemic_schedule_proxy"] = ((g.cycle_year==2020) |
        ((g.code=="MAR") & (g.cycle_year==2019)) | ((g.code=="CHN") & (g.cycle_year==2021)))
    tags = {("CHN",2021):"groups",("CHN",2022):"disrupted",
            ("USA",2020):"amended_schedule",("K1",2020):"short",("K2",2020):"short",
            ("JPN",2020):"interrupted",("J2",2020):"interrupted",
            ("THA",2020):"extended",("IND",2025):"short",("BRA",2024):"flood_rescheduling",
            ("AUS",2023):"additional_round",("ECU",2025):"integral_groups"}
    g["schedule_context"] = [tags.get((c,y),"") for c,y in zip(g.code,g.cycle_year)]
    write(folder,"fixture_context",g[["league","period","match_id","match_date","competitive_cycle_id",
        "jurisdiction","division_level","region","competition_stage","venue_context","neutral_venue",
        "schedule_context","pandemic_schedule_proxy","home_team","away_team","research_status"]])
