"""Reproduce the 15 December 2026 audit from the preserved Football-Data snapshot."""
import csv
import hashlib
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
ZONES = dict(ARG="America/Argentina/Buenos_Aires", BRA="America/Sao_Paulo",
             CHN="Asia/Shanghai", JPN="Asia/Tokyo", MEX="America/Mexico_City",
             USA="America/New_York")
# Explicit review list, not a filter based on score or betting fields.
AWARDS = {
    "23/12/2022": {"Henan Songshan Longmen", "Zhejiang Professional"},
    "27/12/2022": {"Beijing Guoan", "Cangzhou", "Shandong Taishan", "Tianjin Jinmen Tiger"},
    "31/12/2022": {"Shandong Taishan", "Wuhan Three Towns"},
    "08/06/2022": {"Dalian Pro"},
}


def in_scope(code, season, row):
    if code == "ARG" and row["Date"] == "01/12/2023" and row["Home"] == "Gimnasia L.P.":
        return False
    if code == "JPN" and season == "2022":
        return "Kumamoto" not in (row["Home"], row["Away"]) and row["Home"] != "Okayama"
    if code == "CHN":
        if season == "2021":
            return not row["Date"].startswith(("08/01/2022", "12/01/2022"))
        return row["Home"] not in AWARDS.get(row["Date"], ())
    if code == "MEX":
        return (row["Date"], row["Home"]) != ("05/03/2022", "Queretaro")
    return True


def audit(code, season, rows):
    year = int(season[:4])
    selected = [r for r in rows if in_scope(code, season, r)]
    pairs = Counter((r["Home"], r["Away"]) for r in rows)
    if code == "BRA" or (code == "CHN" and year >= 2022) or (code == "JPN" and year <= 2025):
        if code == "JPN":
            pairs = Counter((r["Home"], r["Away"]) for r in selected)
        n = 20 if code == "BRA" else (18 if year == 2022 else 16)
        if code == "JPN":
            n = 18 if year in (2020, 2022, 2023) else 20
        teams = {t for pair in pairs for t in pair}
        assert len(teams) == n and len(pairs) == n*(n-1) and max(pairs.values()) == 1
    if code == "MEX":
        selected = []
        for y in range(year, year+2):
            half = [r for r in rows if r["day"].year == y]
            if not half and year == 2026:
                continue
            selected.extend(r for r in half[:153] if in_scope(code, season, r))
            games = {frozenset((r["Home"], r["Away"])) for r in half[:153]}
            assert len(games) == 153 and len(set().union(*games)) == 18
    if code == "USA" and year != 2020:
        n = [19, 20, 20, 22, 23, 24, None, 27, 28, 29, 29, 30, 30][year-2014]
        appearances = Counter(r[k] for r in rows[:17*n] for k in ("Home", "Away"))
        assert len(appearances) == n and set(appearances.values()) == {34}
        selected = rows[:17*n]
    return selected


def main():
    manifest, inventory = [], []
    for code, zone in ZONES.items():
        path = ROOT / "data/raw/study3" / (code + ".csv")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            records = list(csv.DictReader(stream))
        manifest.append([code, "2026-12-15", "https://www.football-data.co.uk/new/"+path.name,
                         records[0]["Season"], len(records), hashlib.sha256(path.read_bytes()).hexdigest()])
        groups = defaultdict(list)
        seen = set()
        for r in records:
            s = r["Season"]
            if int(s[:4]) < {"ARG": 2019, "USA": 2014, "BRA": 2021, "CHN": 2021}.get(code, 2020):
                continue
            dt = datetime.strptime(r["Date"]+" "+r["Time"], "%d/%m/%Y %H:%M")
            r["day"] = dt.replace(tzinfo=ZoneInfo("Europe/London")).astimezone(ZoneInfo(zone)).date()
            key = (dt.date(), r["Home"], r["Away"])
            assert key not in seen and r["Home"] and r["Away"] and r["Home"] != r["Away"]
            seen.add(key)
            h, a = int(r["HG"]), int(r["AG"])
            assert min(h, a) >= 0 and r["Res"] == ("H" if h > a else "A" if h < a else "D")
            groups[s].append(r)
        last = None
        for season, rows in sorted(groups.items()):
            rows.sort(key=lambda r: r["day"])
            assert last is None or last < rows[0]["day"]
            last = rows[-1]["day"]
            keep = audit(code, season, rows)
            inventory.append([code, season, rows[0]["day"], last, len(rows),
                              keep[0]["day"], keep[-1]["day"], len(keep)])
    for name, headers, body in [
        ("sources", "code retrieved url first_label rows sha256", manifest),
        ("cycles", "code provider_label observed_start observed_end rows screened_start screened_end screened", inventory),
    ]:
        with (ROOT / f"docs/study3_{name}.csv").open("w", newline="") as stream:
            csv.writer(stream, lineterminator="\n").writerows([headers.split(), *body])


if __name__ == "__main__":
    main()
