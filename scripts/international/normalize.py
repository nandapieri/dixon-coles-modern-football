"""Conservative source-level staging. Never coalesce providers into a match result."""
from datetime import datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo
import pandas as pd

from .sources import digest

FD_CODES = {"ARG", "BRA", "CHN", "JPN", "MEX", "USA"}
ROUND_ROBIN = {"BRA", "BRB", "SAU", "THA", "UAE", "ALG", "QAT", "MAR", "JPN", "J2"}
# Inclusive local regular-round cutoffs, subject to roster/pair checks in the audit.
ENDS = {
    "USA": dict(enumerate("1107 1009 1021 1019 1018 1107".split(), 2021)),
    "J2": {2022:"1023", 2023:"1112", 2024:"1110", 2025:"1129"},
    "K1": dict(enumerate("1101 1205 1023 1203 1124 1130".split(), 2020)),
    "K2": dict(enumerate("1121 1031 1015 1126 1109 1123".split(), 2020)),
}
MEX = dict(enumerate("1108 0502 1107 0501 1002 0430 1112 0428 1110 0420 1109 0426".split(), 4041))
AWARDS = {
    "2022-12-23": ("Henan", "Zhejiang"),
    "2022-12-27": ("Beijing", "Cangzhou", "Shandong", "Tianjin"),
    "2022-12-31": ("Shandong", "Wuhan Three"),
    "2022-06-08": ("Dalian",),
}
# Earliest month of the next cycle after unusual late finishes.
BOUNDARIES = {
    "SAU": {2020:10}, "QAT": {2020:9}, "MAR": {2020:12, 2021:9, 2022:9, 2026:9},
    "EGY": {2019:9, 2020:12, 2021:10, 2022:10, 2023:9, 2024:10, 2025:8},
    "RSA": {2020:10}, "ALG": {2021:10, 2023:9}, "TUN": {2020:12},
    "AUS": {2020:12}, "MEX": {2023:6},
}


def cycle(code, day, calendar, label=""):
    """Provider season takes precedence. Unlabelled seasons remain inferred."""
    y, m = day.year, day.month
    if label:
        return int(label[:4])
    if code in {"BRA", "BRB", "ARG", "CHL", "CHN"} and y == (2022 if code == "CHN" else 2021) and m <= (1 if code in ("CHN", "ARG", "BRB") else 2):
        return y-1
    if code == "THA" and y <= 2020:
        return y
    if calendar.endswith("cross"):
        y -= m < BOUNDARIES.get(code, {}).get(y, 7)
    return y


def stage(code, day, y, home, away):
    md = day.strftime("%m%d")
    if code in ("JPN", "J2") and y == 2026:
        return "transition" if day.month < 7 else "ongoing"
    if code == "MEX":
        cutoff = MEX.get(2*day.year + int(day.month >= 6))
        if not cutoff or day.month == 6 and md < "0630":
            return "unknown"
        return "regular" if md <= cutoff else "postseason"
    if code in ENDS and y in ENDS[code]:
        return "regular" if md <= ENDS[code][y] else "postseason"
    if code == "USA":
        return "unknown"
    if code == "JPN" and y == 2022 and ("Kumamoto" in (home, away) or home == "Okayama"):
        return "promotion"
    if code == "QAT" and day.isoformat() in ("2021-05-04","2022-03-19","2026-05-08"):
        return "promotion"
    if code == "CHL" and y >= 2020:
        lower = {"Concepción", "Cobreloa", "Rangers de Talca", "San Marcos de Arica",
                 "Antofagasta", "Santiago Wanderers", "Deportes Copiapo"}
        if str(day) == "2021-02-17" or (y == 2025 and home in lower and away in lower):
            return "promotion"
        return "regular"
    if code == "MAR" and y == 2019:
        return "regular"
    if code == "MAR" and y == 2024 and day.month == 5 and day.day > 15:
        return "review"
    if code == "CHN":
        if y == 2021:
            if day.year == 2022 and day.day > 4:
                return "promotion"
            return "second_phase" if day >= datetime(2021,12,1).date() else "first_phase"
        return "regular" if y >= 2022 else "unknown"
    if code == "ARG" and y in (2025, 2026):
        end = {2025:("0505","1117"), 2026:("0504","1116")}[y][int(day.month >= 7)]
        return "regular_candidate" if md <= end else "knockout_candidate"
    if code == "ARG" and day.isoformat() == "2023-12-01" and home.startswith("Gimnasia"):
        return "relegation"
    if code == "NZ":
        return "national_phase"
    if code in ROUND_ROBIN and y >= 2020:
        return "regular"
    return "unknown"


def stable_id(source, code, sid, date, home, away):
    key = [source, code, sid] if sid else [source, code, date, home, away]
    return digest("\x1f".join(key).encode())[:32]


@lru_cache(maxsize=250000)
def parse_time(date, time, source, zone):
    dt = datetime.strptime(date, "%d/%m/%Y")
    if not time:
        return dt.date(), "", "unknown_time"
    try:
        dt = datetime.combine(dt.date(), datetime.fromisoformat("2000-01-01T"+time).time())
    except ValueError:
        return dt.date(), "", "invalid_time"
    if source in ("OF","KG"):
        return dt.date(), "", "local_clock_unverified"
    tz = timezone.utc if source == "HF" else ZoneInfo("Europe/London")
    utc = dt.replace(tzinfo=tz).astimezone(timezone.utc)
    return utc.astimezone(ZoneInfo(zone)).date(), utc.isoformat(), "UTC" if source == "HF" else "London_assumed"


def goals(h, a):
    try:
        scores = float(h), float(a)
        if all(v >= 0 and v.is_integer() for v in scores):
            return tuple(map(int, scores))
    except (TypeError, ValueError):
        pass
    return None


def normalize(row, info):
    c, s = row["code"], row["source"]
    flags = []
    home, away = str(row.get("home","")).strip(), str(row.get("away","")).strip()
    if not home or not away or home.casefold() == away.casefold():
        flags.append("invalid_teams")
    date, time = row.get("date",""), row.get("time","")
    y, day, utc, clock, phase = 0, None, "", "unknown", "unknown"
    try:
        day, utc, clock = parse_time(date, time, s, info["timezone"])
        y = cycle(c, day, info["calendar"], row.get("label",""))
        phase = stage(c, day, y, home, away)
        if c == "ARG" and s == "FD" and 2021 <= y <= 2024 and phase == "unknown":
            cutoff = {2021:"0510", 2022:"0509", 2023:"1128", 2024:"0417"}[y]
            phase = "regular" if row["tournament"].startswith("Liga") else (
                "regular_candidate" if day.strftime("%m%d") <= cutoff else "knockout_candidate")
    except (ValueError, TypeError):
        flags.append("invalid_date_or_label")
    if clock == "invalid_time":
        flags.append(clock)
    if s == "HF" and c == "BRA" and y == 2023:
        flags.append("identity_conflict_season")
    if s == "HF" and not row.get("api_id"):
        flags.append("untrusted_league_link")
    score = goals(row.get("hg"), row.get("ag"))
    if not score:
        flags.append("missing_or_invalid_goals")
    elif s == "FD":
        h, a = score
        if row.get("result") != ("H" if h>a else "A" if h<a else "D"):
            flags.append("inconsistent_result")
    status = row.get("status","unknown")
    if status not in ("FT","reported"):
        flags.append("status_"+status)
    if c == "CHN" and home.startswith(AWARDS.get(str(day), ())):
        flags.append("played_reversed" if str(day) == "2022-06-08" else "administrative")
    if c == "MEX" and str(day) == "2022-03-05" and home.startswith("Queretaro"):
        flags.append("abandoned_awarded")
    if phase in ("promotion","postseason","relegation","transition","ongoing","review","knockout_candidate"):
        flags.append("stage_"+phase)
    if s == "FD" and phase not in ("regular","first_phase","second_phase","regular_candidate"):
        flags.append("regulation_unknown")
    if c in ("JPN","J2") and y == 2026 and day and day.month < 7:
        label = "2026 bridge"
    elif y and (info["calendar"].endswith("cross") or c in ("JPN","J2") and y >= 2026):
        label = f"{y}/{str(y+1)[-2:]}"
    else:
        label = str(y) if y else "unknown"
    tournament = row.get("tournament") or info["competition"]
    if day and (c in ("MEX","CRC") or c == "ARG" and y >= 2025):
        suffix = day.year
        first = day.month >= 6 if c != "ARG" else day.month < 7
        tournament = ("Apertura" if first else "Clausura")+f" {suffix}"
        if c == "MEX" and y == 2020:
            tournament = f"Guardianes {suffix}"
    if c in ("JPN","J2") and phase == "transition":
        tournament = ("J1" if c == "JPN" else "J2/J3")+" 100 Year Vision League"
    sid = row.get("sid","")
    return dict(code=c, source=s, source_match_id=sid, locator=row["locator"],
                match_id=stable_id(s,c,sid,date,home,away), cycle_year=y, competitive_cycle_id=label,
                official_season_id=row.get("label") or "unknown", tournament=tournament,
                competition_stage=phase, match_date=str(day) if day else "", kickoff_utc=utc,
                clock_basis=clock, home_team=home, away_team=away, match_status=status,
                neutral_venue="unknown", flags="|".join(flags), raw_date=date, raw_time=time,
                raw_home=row.get("home"), raw_away=row.get("away"), raw_hg=row.get("hg"),
                raw_ag=row.get("ag"), raw_tournament=row.get("tournament"), raw_result=row.get("result"),
                source_round=row.get("round",""), home_id=row.get("hid",""), away_id=row.get("aid",""),
                api_id=row.get("api_id",""), merged_football_data=row.get("merged",""),
                primary_source=s == ("FD" if c in FD_CODES else "HF"))


def duplicates(d):
    keys = ["source","code","match_date","home_team","away_team"]
    repeated = d.duplicated(keys, keep=False)
    conflict = d.groupby(keys)[["raw_hg","raw_ag"]].transform("nunique").gt(1).any(axis=1)
    for mask, flag in [(repeated, "duplicate"),(conflict, "conflict"),
                       (d.match_id.duplicated(False), "repeated_identifier")]:
        d.loc[mask, "flags"] = (d.loc[mask, "flags"]+"|"+flag).str.strip("|")
    return d


def staging(raw, cfg):
    info = cfg.to_dict("index")
    clean = raw.astype(object).where(raw.notna(), "")
    records = [normalize(r, info[r["code"]]) for r in clean.to_dict("records")]
    d = duplicates(pd.DataFrame(records))
    # An unlinked shadow row cannot be used to overturn a linked fixture.
    linked = d[~d["flags"].str.contains("untrusted_league_link") &
               d.match_status.isin(["reported","FT","PEN","AET"]) & d.kickoff_utc.ne("")]
    keys = ["source","code","kickoff_utc"]
    appearances = linked.melt(id_vars=keys, value_vars=["home_team","away_team"], ignore_index=False)
    clash = appearances.index[appearances.duplicated(keys+["value"],False)].unique()
    d.loc[clash,"flags"] = (d.loc[clash,"flags"]+"|team_double_booked").str.strip("|")
    d["quality_status"] = "screened"
    d.loc[d.competition_stage.isin(["unknown","regular_candidate","national_phase"]), "quality_status"] = "review"
    d.loc[d["flags"].ne(""), "quality_status"] = "quarantine"
    d["screened"] = d.quality_status.ne("quarantine")
    for side, field in [("home","raw_hg"),("away","raw_ag")]:
        d["regulation_"+side+"_goals"] = pd.to_numeric(d[field].where(d.screened), errors="coerce").astype("Int64")
    for col in ("country","competition","region","confederation","division_level","research_status"):
        d[col] = d.code.map(cfg[col])
    d["source_identifier"] = d.source
    d["competition_id"] = d.code
    d["season_basis"] = d.source.map({"FD":"provider","OF":"file","HF":"inferred","KG":"inferred"})
    d["source_season"] = d.official_season_id
    d["official_season_id"] = "unknown"
    supported = d.cycle_year.between(2020,2025) & d.code.isin(
        ["BRA","BRB","CHL","JPN","J2","USA","CHN","SAU","QAT","UAE","THA","ALG","MAR",
         "AUS","EGY","TUN","RSA","K1","K2","USL","NZ","ECU"])
    supported |= (d.cycle_year.eq(2026) & d.code.isin(["BRA","BRB","CHL","USA","CHN","K1","K2","USL","ECU"]))
    supported |= (d.code.eq("MAR") & d.cycle_year.eq(2019))
    d.loc[supported,"official_season_id"] = d.loc[supported,"competitive_cycle_id"]
    split = (d.code.isin(["MEX","CRC"]) & d.cycle_year.ge(2020)) | (d.code.eq("ARG") & d.cycle_year.ge(2025))
    d.loc[split,"official_season_id"] = d.loc[split,"tournament"]
    d.loc[d["flags"].str.contains("untrusted_league_link"),"official_season_id"] = "unknown"
    return d.sort_values(["code","source","match_date","kickoff_utc","match_id"])
