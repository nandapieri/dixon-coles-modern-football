"""Build a conservative women's domestic results availability audit."""
from __future__ import annotations

import hashlib
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/tables/womens_football_data_audit"
STAGING = ROOT / "data/processed/womens_matches_staging.csv"
AS_OF = "2026-12-22"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def repair_r_unicode(value):
    """Decode R's escaped native-encoding markers in a converted CSV export."""
    import re
    if not isinstance(value, str):
        return value
    value = re.sub(r"<U\+([0-9A-Fa-f]{4,8})>", lambda m: chr(int(m.group(1), 16)), value)
    if "Ã" in value or "Â" in value:
        try:
            value = value.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return value


def audit_frame(df: pd.DataFrame) -> pd.DataFrame:
    """One-row quality summary per source competition and reported cycle."""
    rows = []
    keys = [c for c in ("source", "competition", "cycle", "competition_stage") if c in df]
    for group_key, g in df.groupby(keys, dropna=False, sort=True):
        if not isinstance(group_key, tuple):
            group_key = (group_key,)
        row = dict(zip(keys, group_key))
        d = pd.to_datetime(g["date"], errors="coerce")
        hg, ag = pd.to_numeric(g["home_goals"], errors="coerce"), pd.to_numeric(g["away_goals"], errors="coerce")
        row.update(rows=len(g), valid_dates=int(d.notna().sum()), invalid_dates=int(d.isna().sum()),
                   scored=int((hg.notna() & ag.notna()).sum()), missing_scores=int((hg.isna() | ag.isna()).sum()),
                   invalid_goals=int(((hg.notna() & ((hg < 0) | (hg.mod(1) != 0))) | (ag.notna() & ((ag < 0) | (ag.mod(1) != 0)))).sum()),
                   missing_teams=int((g.home_team.fillna("").str.strip().eq("") | g.away_team.fillna("").str.strip().eq("")).sum()),
                   self_fixtures=int(g.home_team.eq(g.away_team).sum()),
                   exact_duplicate_rows=int(g.duplicated().sum()),
                   fixture_duplicate_excess=int(g.duplicated(["date", "home_team", "away_team"], keep="first").sum()),
                   dates_after_audit_date=int(pd.to_datetime(g["date"], errors="coerce").gt(pd.Timestamp(AS_OF)).sum()),
                   teams=int(pd.concat([g.home_team, g.away_team]).nunique()))
        row["first_date"] = d.min().date().isoformat() if d.notna().any() else ""
        row["last_date"] = d.max().date().isoformat() if d.notna().any() else ""
        rows.append(row)
    return pd.DataFrame(rows)


def spanish_cycle(day: pd.Timestamp) -> str:
    """Liga F historical autumn-to-spring cycle, season named by start year."""
    start = day.year if day.month >= 7 else day.year - 1
    return f"{start}/{str(start + 1)[-2:]}"


def add_hf_cycles(fixtures: pd.DataFrame) -> pd.Series:
    dates = pd.to_datetime(fixtures.date_utc, errors="coerce")
    cycles = dates.dt.year.astype("Int64").astype(str)
    spanish = fixtures.competition.eq("Primera División Femenina")
    cycles.loc[spanish] = dates.loc[spanish].map(lambda x: spanish_cycle(x) if pd.notna(x) else "unknown")
    return cycles


def build() -> None:
    """Extract candidate rows from preserved international HF snapshot."""
    raw = ROOT / "data/raw/international/eatpizzanot"
    leagues = pd.read_parquet(raw / "leagues.parquet")
    teams = pd.read_parquet(raw / "teams.parquet").set_index("id").name.to_dict()
    # Confirmed domestic IDs in this snapshot. Generic terms such as "Super
    # League" match many men's competitions, so retain them only after a
    # women-specific catalogue match. IDs 142 and 549 are the two verified
    # candidates found in this particular snapshot.
    selected = leagues[leagues.id.isin([100000142, 100000549])].copy()
    ids = set(selected.id)
    fields = ["id", "date_utc", "league_id", "home_team_id", "away_team_id", "goals_home", "goals_away", "status"]
    fixtures = pd.read_parquet(raw / "fixtures.parquet", columns=fields, filters=[("league_id", "in", list(ids))])
    lookup = selected.set_index("id")["name"].to_dict()
    fixtures["competition"] = fixtures.league_id.map(lookup)
    fixtures["date"] = pd.to_datetime(fixtures.date_utc, errors="coerce").dt.strftime("%Y-%m-%d")
    fixtures["home_team"] = fixtures.home_team_id.map(teams)
    fixtures["away_team"] = fixtures.away_team_id.map(teams)
    fixtures["home_team_source_id"] = fixtures.home_team_id.astype(str)
    fixtures["away_team_source_id"] = fixtures.away_team_id.astype(str)
    fixtures["home_goals"] = fixtures.goals_home
    fixtures["away_goals"] = fixtures.goals_away
    fixtures["source"] = "HF"
    fixtures["cycle"] = add_hf_cycles(fixtures)
    fixtures["source_match_id"] = fixtures.id.astype(str)
    fixtures["reported_status"] = fixtures.status
    fixtures["competition_stage"] = "regular_candidate"
    keep = ["source", "competition", "cycle", "competition_stage", "source_match_id", "date", "home_team", "away_team", "home_team_source_id", "away_team_source_id", "home_goals", "away_goals", "reported_status", "league_id"]
    staged = fixtures[keep].copy()
    staged["date_after_audit_date"] = pd.to_datetime(staged.date, errors="coerce").gt(pd.Timestamp(AS_OF))
    staged.loc[staged.date_after_audit_date, "competition_stage"] = "future_schedule"

    # worldfootballR_data is a pinned, country-level FBref-derived archive.
    # Import only rows explicitly marked Gender=F and Tier=1st; keep provider
    # competition names and season-end years intact as the source cycle IDs.
    wfr_path = ROOT / "data/raw/womens/worldfootballR_women_first_tier.csv"
    if wfr_path.is_file():
        wfr = pd.read_csv(wfr_path, dtype={"Season_End_Year": "string"}, keep_default_na=False)
        for column in wfr.select_dtypes(include=["object", "str"]).columns:
            wfr[column] = wfr[column].map(repair_r_unicode)
        aliases = {
            "ENG": "WSL", "USA": "NWSL", "SWE": "Damallsvenskan",
            "AUS": "A-League Women", "BRA": "Brasileirão Feminino A1",
            "FRA": "Première Ligue", "GER": "Frauen-Bundesliga",
            "ITA": "Serie A Femminile", "JPN": "WE League",
            "NOR": "Toppserien", "POR": "Liga BPI", "NED": "Eredivisie Vrouwen",
            "DEN": "Kvindeligaen", "FIN": "Kansallinen Liiga",
            "ISL": "Besta deild kvenna", "SUI": "Swiss Women's Super League",
            "SCO": "SWPL"
        }
        wfr = wfr[wfr.Gender.eq("F") & wfr.Tier.eq("1st")].copy()
        wfr["competition"] = wfr.Country.map(aliases).fillna(wfr.Competition_Name)
        wfr["cycle"] = wfr.Season_End_Year.astype(str)
        wfr["source_match_id"] = wfr.MatchURL.where(wfr.MatchURL.ne(""),
                                                       wfr.Country + ":" + wfr.Season_End_Year + ":" + wfr.Wk + ":" + wfr.Home + ":" + wfr.Away)
        wfr_rows = pd.DataFrame({
            "source": "worldfootballR", "competition": wfr.competition, "cycle": wfr.cycle,
            "competition_stage": wfr.Round.replace("", "regular_candidate").str.lower().str.replace(" ", "_"),
            "source_match_id": wfr.source_match_id, "date": pd.to_datetime(wfr.Date, errors="coerce").dt.strftime("%Y-%m-%d"),
            "home_team": wfr.Home, "away_team": wfr.Away,
            "home_team_source_id": "", "away_team_source_id": "",
            "home_goals": pd.to_numeric(wfr.HomeGoals, errors="coerce"), "away_goals": pd.to_numeric(wfr.AwayGoals, errors="coerce"),
            "reported_status": wfr.Notes, "league_id": wfr.Country + ":" + wfr.Competition_Name,
            "date_after_audit_date": pd.to_datetime(wfr.Date, errors="coerce").gt(pd.Timestamp(AS_OF))
        })
        # WFR labels schedules as regular season too; make unscored future rows
        # explicit without asserting that any source-count season is complete.
        wfr_rows.loc[wfr_rows.date_after_audit_date, "competition_stage"] = "future_schedule"
        staged = pd.concat([staged, wfr_rows], ignore_index=True)

    # EWF provides explicit English season IDs and stable club IDs.
    ewf_path = ROOT / "data/raw/womens/ewf_matches.csv"
    if ewf_path.is_file():
        ewf = pd.read_csv(ewf_path, dtype={"season": str, "match_id": str})
        ewf = ewf[ewf.tier.eq(1)].copy()
        e = pd.DataFrame({"source":"EWF", "competition":"Women's Super League", "cycle":ewf.season,
                          "competition_stage":"regular_candidate", "source_match_id":ewf.match_id,
                          "date":ewf.date, "home_team":ewf.home_team_name, "away_team":ewf.away_team_name,
                          "home_team_source_id":ewf.home_team_id, "away_team_source_id":ewf.away_team_id,
                          "home_goals":ewf.home_team_score, "away_goals":ewf.away_team_score,
                          "reported_status":ewf.note.fillna("played"), "league_id":ewf.tier,
                          "date_after_audit_date":pd.to_datetime(ewf.date, errors="coerce").gt(pd.Timestamp(AS_OF))})
        e.loc[e.cycle.eq("2017-2017"), "cycle"] = "2017 Spring Series"
        staged = pd.concat([staged, e], ignore_index=True)

    # nwslR release is a versioned historical key table (updated through 2024).
    nwsl_path = ROOT / "data/raw/womens/nwsl_matches.csv"
    if nwsl_path.is_file():
        nwsl = pd.read_csv(nwsl_path)
        n = pd.DataFrame({"source":"nwslR", "competition":"NWSL", "cycle":nwsl.year.astype(str),
                          "competition_stage":nwsl.season.astype(str).map(lambda s: "cup" if "Challenge Cup" in s else "pandemic_fall_series" if "Fall Series" in s else "regular_candidate"),
                          "source_match_id":nwsl.match_id, "date":pd.to_datetime(nwsl.kickoff, errors="coerce").dt.strftime("%Y-%m-%d"),
                          "home_team":nwsl.home_team_id.astype(str), "away_team":nwsl.away_team_id.astype(str),
                          "home_team_source_id":nwsl.home_team_id.astype(str), "away_team_source_id":nwsl.away_team_id.astype(str),
                          "home_goals":nwsl.home_team_score, "away_goals":nwsl.away_team_score,
                          "reported_status":"reported", "league_id":"NWSL", "date_after_audit_date":False})
        expected_regular = {"2016":100,"2017":120,"2018":108,"2019":108,"2021":120,"2022":132,"2023":132,"2024":182}
        for year, expected in expected_regular.items():
            season_rows = n[(n.cycle.eq(year)) & n.competition_stage.eq("regular_candidate")].sort_values("date")
            excess = max(0, len(season_rows) - expected)
            if excess:
                n.loc[season_rows.tail(excess).index, "competition_stage"] = "postseason_candidate"
        staged = pd.concat([staged, n], ignore_index=True)

    # Small StatsBomb open-data match indexes add independent 2023/24 coverage
    # for Spain, Germany and Italy. These rows remain a separate provider.
    stats_specs = [
        ("statsbomb_liga_f_2023_24.json", "Liga F", "2023/24"),
        ("statsbomb_frauen_2023_24.json", "Frauen Bundesliga", "2023/24"),
        ("statsbomb_serie_a_women_2023_24.json", "Serie A Women", "2023/24"),
    ]
    for filename, competition, cycle in stats_specs:
        path = ROOT / "data/raw/womens" / filename
        if not path.is_file():
            continue
        records = []
        for item in __import__("json").loads(path.read_text()):
            records.append({"source":"StatsBomb", "competition":competition, "cycle":cycle,
                            "competition_stage":item.get("competition_stage",{}).get("name","unknown"),
                            "source_match_id":str(item["match_id"]), "date":item["match_date"],
                            "home_team":item["home_team"]["home_team_name"],
                            "away_team":item["away_team"]["away_team_name"],
                            "home_team_source_id":str(item["home_team"]["home_team_id"]),
                            "away_team_source_id":str(item["away_team"]["away_team_id"]),
                            "home_goals":item["home_score"], "away_goals":item["away_score"],
                            "reported_status":item.get("match_status","unknown"), "league_id":str(item["competition"]["competition_id"]),
                            "date_after_audit_date":pd.Timestamp(item["match_date"]) > pd.Timestamp(AS_OF)})
        staged = pd.concat([staged, pd.DataFrame(records)], ignore_index=True)

    # Two-legged Damallsvenskan promotion/relegation ties add two fixtures
    # beyond the 14-team league schedule in these seasons.
    promotion_sides = {"2023":"Alingsås W", "2024":"Umeå W", "2025":"KIF Örebro W"}
    for year, team in promotion_sides.items():
        mask = (staged.source.eq("HF") & staged.competition.eq("Damallsvenskan") & staged.cycle.eq(year)
                & (staged.home_team.eq(team) | staged.away_team.eq(team)))
        staged.loc[mask, "competition_stage"] = "promotion_relegation_playoff_candidate"
    OUT.mkdir(parents=True, exist_ok=True)
    STAGING.parent.mkdir(parents=True, exist_ok=True)
    staged.to_csv(STAGING, index=False)
    audit_frame(staged).to_csv(OUT / "source_cycle_quality.csv", index=False)
    staged["_score_complete"] = (pd.to_numeric(staged.home_goals, errors="coerce").notna()
                                  & pd.to_numeric(staged.away_goals, errors="coerce").notna())
    coverage = (staged.groupby(["source","competition","cycle","competition_stage"], dropna=False)
                .agg(source_rows=("source_match_id","size"), scored_rows=("_score_complete","sum"),
                     first_date=("date","min"), last_date=("date","max"), distinct_home_teams=("home_team","nunique"), distinct_away_teams=("away_team","nunique"))
                .reset_index())
    nwsl_expected = {"2016":100,"2017":120,"2018":108,"2019":108,"2021":120,"2022":132,"2023":132,"2024":182}
    spanish_expected = {"2016/17":240,"2017/18":240,"2018/19":240,"2019/20":240,"2020/21":306,"2021/22":240,"2022/23":240,"2023/24":240,"2024/25":240,"2025/26":240,"2026/27":240}
    dam_expected = {"2020":132,"2021":132,"2022":182,"2023":182,"2024":182,"2025":182,"2026":182}
    def expected_matches(row):
        if row.source == "StatsBomb" and row.competition == "Liga F": return 240
        if row.source == "StatsBomb" and row.competition == "Frauen Bundesliga": return 132
        if row.source == "nwslR" and row.competition_stage == "regular_candidate": return nwsl_expected.get(str(row.cycle), pd.NA)
        if row.source == "HF" and row.competition == "Primera División Femenina" and row.competition_stage == "regular_candidate": return spanish_expected.get(str(row.cycle), pd.NA)
        if row.source == "HF" and row.competition == "Damallsvenskan" and row.competition_stage == "regular_candidate": return dam_expected.get(str(row.cycle), pd.NA)
        if row.source == "EWF" and row.competition_stage == "regular_candidate":
            teams = max(row.distinct_home_teams, row.distinct_away_teams)
            return teams * (teams - 1) if row.cycle != "2017 Spring Series" else teams * (teams - 1) // 2
        if row.source == "worldfootballR":
            # Documented format expectations where stable; other cycles remain
            # unknown and source-row counts are never treated as proof.
            expected_by_country = {"FRA": 132, "GER": 132, "ITA": 132, "NOR": 132,
                                   "AUS": 54, "JPN": 110, "SWE": 182, "NED": 72, "SUI": 90}
            country = str(row.get("league_id", "")).split(":", 1)[0]
            if str(row.competition_stage) != "regular_season": return pd.NA
            return expected_by_country.get(country, pd.NA)
        return pd.NA
    coverage["expected_regular_fixtures"] = coverage.apply(expected_matches, axis=1)
    coverage["score_count_matches_expected"] = (pd.to_numeric(coverage.expected_regular_fixtures, errors="coerce").eq(coverage.scored_rows).astype("boolean"))
    coverage.loc[coverage.expected_regular_fixtures.isna(), "score_count_matches_expected"] = pd.NA
    coverage["independent_fixture_completeness_verified"] = False
    coverage["cycle_calendar_status"] = "not independently determined"
    coverage["interpretation"] = "source-reported rows; fixture completeness and cycle completion are separate and require schedule reconciliation"
    coverage.loc[coverage.source.eq("worldfootballR") & coverage.scored_rows.lt(coverage.source_rows), "cycle_calendar_status"] = "contains unscored/scheduled rows; not confirmed complete"
    coverage.loc[coverage.source.eq("worldfootballR") & coverage.scored_rows.eq(coverage.source_rows), "cycle_calendar_status"] = "all listed rows scored; cycle completion unverified"
    coverage.to_csv(OUT / "cycle_coverage.csv", index=False)
    selected.to_csv(OUT / "provider_league_catalogue.csv", index=False)
    manifest = []
    for path in [raw / "leagues.parquet", raw / "teams.parquet", raw / "fixtures.parquet"]:
        manifest.append(dict(source="HF", path=str(path.relative_to(ROOT)), retrieved="2026-12-15",
                             version="f0cbe86bee3f28cc4b803f735a5287968741c471",
                             sha256=sha256(path), url="https://huggingface.co/datasets/eatpizzanot/soccer-dataset"))
    for source, path, version, url, retrieved in [
        ("EWF", ROOT / "data/raw/womens/ewf_matches.csv", "c46528a681549a877f243801d719b3339463864e", "https://github.com/probjects/ewf-database", AS_OF),
        ("nwslR", ROOT / "data/raw/womens/nwsl_matches.csv", "key_tables (published 2023-02-07)", "https://github.com/nwslR/nwsldata/releases/tag/key_tables", "2026-12-22")]:
        if path.is_file():
            manifest.append(dict(source=source,path=str(path.relative_to(ROOT)),retrieved=retrieved,version=version,sha256=sha256(path),url=url))
    wfr_archive = ROOT / "data/raw/womens/worldfootballR_women_first_tier.csv"
    if wfr_archive.is_file():
        manifest.append(dict(source="worldfootballR", path=str(wfr_archive.relative_to(ROOT)), retrieved=AS_OF,
                             version="JaseZiv/worldfootballR_data 2df143967509ff45584e261a2a033687346d654b; Gender=F,Tier=1st; FBref-derived",
                             sha256=sha256(wfr_archive), url="https://github.com/JaseZiv/worldfootballR_data"))
        for path in sorted((ROOT / "data/raw/womens/worldfootballR").glob("*_match_results.rds")):
            manifest.append(dict(source="worldfootballR", path=str(path.relative_to(ROOT)), retrieved=AS_OF,
                                 version="2df143967509ff45584e261a2a033687346d654b; RDS country archive",
                                 sha256=sha256(path), url="https://github.com/JaseZiv/worldfootballR_data"))
    for source, path, version, url in [
        ("StatsBomb", ROOT / "data/raw/womens/statsbomb_wsl_2023_24.json", "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb; competition 37 season 281", "https://github.com/statsbomb/open-data"),
        ("StatsBomb", ROOT / "data/raw/womens/statsbomb_nwsl_2023.json", "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb; competition 49 season 107", "https://github.com/statsbomb/open-data")]:
        if path.is_file(): manifest.append(dict(source=source,path=str(path.relative_to(ROOT)),retrieved=AS_OF,version=version,sha256=sha256(path),url=url))
    for filename, version in [("statsbomb_liga_f_2023_24.json","competition 182 season 281"),
                              ("statsbomb_frauen_2023_24.json","competition 135 season 281"),
                              ("statsbomb_serie_a_women_2023_24.json","competition 131 season 281")]:
        path = ROOT / "data/raw/womens" / filename
        if path.is_file(): manifest.append(dict(source="StatsBomb",path=str(path.relative_to(ROOT)),retrieved=AS_OF,
                                                  version=f"4b73468fc5b0f1950f9f66fada70ad3a4f9327cb; {version}",
                                                  sha256=sha256(path),url="https://github.com/statsbomb/open-data"))
    pd.DataFrame(manifest).to_csv(OUT / "source_manifest.csv", index=False)
    _write_statsbomb_comparisons(OUT)


def _write_statsbomb_comparisons(out: Path) -> None:
    """Compare only the small StatsBomb match indexes with source result rows."""
    import json
    import unicodedata

    def key(value):
        result = "".join(c for c in unicodedata.normalize("NFKD", str(value)).casefold()
                         if c.isalnum() and not unicodedata.combining(c))
        for token in ("women", "wfc", "lfc", "fc", "futbolclub", "footballclub"):
            result = result.replace(token, "")
        if result.endswith("w"):
            result = result[:-1]
        return {"olreign":"seattlereign", "kccurrent":"kansascitycurrent",
                "njnygotham":"gotham", "nynygotham":"gotham",
                "brightonhovealbion":"brightonandhovealbion",
                "realmadridcf":"realmadrid", "costaadejetenerife":"granadtenerife",
                "sevillefc":"sevilla", "sdeibar":"eibar", "barcelonawfc":"barcelona",
                "athleticclubbilbao":"athleticclub", "cdsportingdehuelva":"sportinghuelva",
                "granadaw":"granada", "levanteudfemenino":"levante",
                "realbetisbalompie":"realbetis", "realsociedaddefutbol":"realsociedad",
                "valenciacf":"valencia"}.get(result, result)

    specs = [
        ("WSL 2023/24", "statsbomb_wsl_2023_24.json", "ewf_matches.csv", "EWF"),
        ("NWSL 2023", "statsbomb_nwsl_2023.json", "nwsl_matches.csv", "nwslR"),
        ("Liga F 2023/24", "statsbomb_liga_f_2023_24.json", "", "HF"),
    ]
    rows = []
    base = ROOT / "data/raw/womens"
    for label, stats_file, source_file, source in specs:
        stats = json.loads((base / stats_file).read_text())
        sb_keys = {(m["match_date"], key(m["home_team"]["home_team_name"]), key(m["away_team"]["away_team_name"]),
                    int(m["home_score"]), int(m["away_score"])) for m in stats}
        if source == "EWF":
            d = pd.read_csv(base / source_file)
            d = d[(d.tier.eq(1)) & d.season.eq("2023-2024")]
            source_rows = [(str(r.date), key(r.home_team_name), key(r.away_team_name), int(r.home_team_score), int(r.away_team_score)) for r in d.itertuples()]
            offsets = [0]
        elif source == "nwslR":
            d = pd.read_csv(base / source_file)
            d = d[(d.year.eq(2023)) & d.season.astype(str).eq("2023")]
            teams = pd.read_csv(base / "nwsl_teams.csv").set_index("external_team_id").team_name.to_dict()
            source_rows = [(pd.to_datetime(r.kickoff).strftime("%Y-%m-%d"), key(teams.get(r.home_team_id, "")),
                            key(teams.get(r.away_team_id, "")), int(r.home_team_score), int(r.away_team_score)) for r in d.itertuples()]
            offsets = [0, 1]
        else:
            staged = pd.read_csv(STAGING)
            d = staged[(staged.source.eq("HF")) & staged.competition.eq("Primera División Femenina") & staged.cycle.eq("2023/24")]
            source_rows = [(str(r.date), key(r.home_team), key(r.away_team), int(r.home_goals), int(r.away_goals)) for r in d.itertuples()]
            offsets = [0, 1]
        matched, equal = 0, 0
        for day, home, away, hg, ag in source_rows:
            found = False
            for offset in offsets:
                candidate = ((pd.Timestamp(day) + pd.Timedelta(days=offset)).strftime("%Y-%m-%d"), home, away, hg, ag)
                if candidate in sb_keys:
                    matched += 1
                    equal += 1
                    found = True
                    break
            if not found:
                # Count a fixture match without score agreement separately.
                for offset in offsets:
                    fixture = ((pd.Timestamp(day) + pd.Timedelta(days=offset)).strftime("%Y-%m-%d"), home, away)
                    if any(k[:3] == fixture for k in sb_keys):
                        matched += 1
                        break
        rows.append(dict(comparison=label, source=source, source_rows=len(source_rows), statsbomb_rows=len(stats),
                         matched_fixtures=matched, score_agreements=equal,
                         source_date_offsets_days="0" if source == "EWF" else "0,+1 (local date vs StatsBomb date)",
                         team_name_matching="conservative suffix cleanup plus documented aliases"))
    pd.DataFrame(rows).to_csv(out / "source_comparisons.csv", index=False)


if __name__ == "__main__":
    build()
