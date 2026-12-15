"""Read the preserved snapshots. Network access is opt-in and never replaces an archive."""
import csv
import hashlib
import io
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw"
TABLE = ROOT / "results/tables/international_data_audit"
FIG = ROOT / "results/figures/international_data_audit"
STAGING = ROOT / "data/processed/international_matches_staging.csv"
AS_OF = "2026-12-15"
HF = "https://huggingface.co/datasets/eatpizzanot/soccer-dataset"
OF = "https://github.com/openfootball/south-america"
KG = "https://www.kaggle.com/datasets/adaoduque/campeonato-brasileiro-de-futebol"
LICENSES = {
    "FD": ("https://football-data.co.uk/all_new_data.php", "No redistribution grant established. Local only", "No stage or authoritative timezone"),
    "HF": (HF, "Publisher declares CC BY 4.0. Attribute upstream providers. Review upstream rights before sharing", "July snapshot. Mixed league IDs. No stage"),
    "OF": (OF, "CC0 1.0", "Fixtures include unscored schedules. Brazil league members only"),
    "KG": (KG, "Kaggle lists GPL 2. Retain license and check upstream rights", "Google-derived. Brazil A only"),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def acquire(url, path, sha256):
    """Restore a missing archive only when the bytes match the recorded snapshot."""
    data = path.read_bytes() if path.exists() else urllib.request.urlopen(url, timeout=90).read()
    if digest(data) != sha256:
        raise ValueError(f"Different snapshot at {url}. Keep separately for review.")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(data)


def restore():
    for row in pd.read_csv(TABLE / "download_manifest.csv").itertuples():
        acquire(row.pinned_url, RAW / row.path, row.sha256)


def config():
    frame = pd.read_csv(Path(__file__).with_name("competitions.psv"), sep="|")
    frame["research_status"] = frame.code.map(lambda c: "previously_examined" if c == "ARG" else "new")
    frame["division_level"] = frame.code.map(lambda c: 2 if c in ("BRB", "USL", "J2", "K2") else 1)
    for region, confed, codes in [
        ("South America", "CONMEBOL", "ARG BRA BRB CHL COL URU ECU PAR PER"),
        ("North and Central America", "CONCACAF", "USA MEX USL CRC"),
        ("Asia", "AFC", "CHN JPN J2 K1 K2 SAU QAT UAE THA IND"),
        ("Africa", "CAF", "RSA EGY MAR TUN ALG"),
        ("Oceania", "AFC", "AUS"), ("Oceania", "OFC", "NZ"),
    ]:
        frame.loc[frame.code.isin(codes.split()), ["region", "confederation"]] = [region, confed]
    return frame.set_index("code")


def football_data(path, code):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for i, r in enumerate(csv.DictReader(stream), 2):
            yield dict(code=code, source="FD", locator=f"{path.name}:{i}", label=r["Season"],
                       tournament=r["League"], date=r["Date"], time=r["Time"],
                       home=r["Home"], away=r["Away"], hg=r["HG"], ag=r["AG"],
                       result=r["Res"], status="reported")


def openfootball(path):
    with ZipFile(path) as archive:
        for member in sorted(archive.namelist()):
            match = re.search(r"/brazil/(\d{4})_br([12])\.txt$", member)
            if not match:
                continue
            year, level = match.groups()
            date = time = stage = ""
            for i, line in enumerate(archive.read(member).decode().splitlines(), 1):
                line = line.strip()
                if line.startswith("▪"):
                    stage = line[1:].strip()
                day = re.fullmatch(r"\w{3} (\w{3} +\d+)(?: (\d{4}))?", line)
                if day:
                    y = day[2] or str(int(year) + int(year == "2020" and day[1][:3] in ("Jan", "Feb")))
                    date = datetime.strptime(day[1] + " " + y, "%b %d %Y").strftime("%d/%m/%Y")
                    time = ""
                if " v " not in line:
                    continue
                home, away = line.split(" v ", 1)
                if re.match(r"\d\d:\d\d", home):
                    time, home = home[:5], home[5:]
                score = re.search(r"\s+(\d+)-(\d+)", away)
                yield dict(code="BRA" if level == "1" else "BRB", source="OF",
                           locator=f"{Path(member).name}:{i}", date=date, time=time,
                           label=year, round=stage, home=home.strip(), away=away[:score.start() if score else None].strip(),
                           hg=score[1] if score else "", ag=score[2] if score else "",
                           status="reported" if score else "unscored")


def kaggle(path):
    with ZipFile(path) as archive:
        with archive.open("campeonato-brasileiro-full.csv") as data:
            for i, r in enumerate(csv.DictReader(io.TextIOWrapper(data, encoding="utf-8-sig")), 2):
                yield dict(code="BRA", source="KG", locator=f"campeonato-brasileiro-full.csv:{i}",
                           sid=r["ID"], date=r["data"], time=r["hora"], round=r["rodata"],
                           home=r["mandante"], away=r["visitante"], hg=r["mandante_Placar"],
                           ag=r["visitante_Placar"], status="reported")


def global_results(path, cfg):
    names = pd.read_parquet(path.parent / "teams.parquet", columns=["id", "name"]).set_index("id").name.to_dict()
    leagues = pd.read_parquet(path.parent / "leagues.parquet").set_index("id").name.to_dict()
    ids = cfg.reset_index().set_index("league_id").code.to_dict()
    fields = ["id", "api_football_id", "date_utc", "league_id", "home_team_id", "away_team_id",
              "goals_home", "goals_away", "status", "merged_football_data"]
    data = pd.read_parquet(path, columns=fields, filters=[("league_id", "in", list(ids))])
    for r in data.itertuples():
        yield dict(code=ids[r.league_id], source="HF", locator=f"fixtures.parquet:{r.id}",
                   sid=str(r.id), api_id="" if pd.isna(r.api_football_id) else str(int(r.api_football_id)),
                   merged=r.merged_football_data, tournament=leagues[r.league_id],
                   home=names.get(r.home_team_id, ""), away=names.get(r.away_team_id, ""),
                   hid=r.home_team_id, aid=r.away_team_id, date=r.date_utc.strftime("%d/%m/%Y"),
                   time=r.date_utc.strftime("%H:%M:%S"), status=r.status, hg=r.goals_home, ag=r.goals_away)


def inputs(cfg):
    for r in pd.read_csv(ROOT / "docs/study3_sources.csv").itertuples():
        yield "FD", "study3/"+r.code+".csv", r.url, r.url, r.code, r.sha256, football_data, (r.code,)
    base = "international/eatpizzanot/"
    rev = "f0cbe86bee3f28cc4b803f735a5287968741c471"
    for name in ("teams.parquet", "leagues.parquet", "fixtures.parquet"):
        url = f"{HF}/resolve/main/{name}"
        yield "HF", base+name, url, url.replace("/main/", f"/{rev}/"), "all", "", global_results if name.startswith("fixtures") else None, (cfg,)
    url = "https://codeload.github.com/openfootball/south-america/zip/f51b2dcf5e0fab9f0abd5206ab8c24a413e67277"
    yield "OF", "international/openfootball/south-america.zip", url, url, "BRA BRB", "", openfootball, ()
    url = "https://www.kaggle.com/api/v1/datasets/download/adaoduque/campeonato-brasileiro-de-futebol"
    yield "KG", "international/kaggle/brasileirao.zip", url, url+"?datasetVersionNumber=18", "BRA", "", kaggle, ()


def load(cfg):
    import pyarrow.parquet as pq
    batches, manifest, errors = [], [], []
    previous = TABLE / "download_manifest.csv"
    checks = pd.read_csv(previous).set_index("path").sha256.to_dict() if previous.exists() else {}
    for src, name, url, pinned, codes, expected, reader, args in inputs(cfg):
        path = RAW / name
        try:
            sha = digest(path.read_bytes())
            if sha != (expected or checks.get(name, sha)):
                raise ValueError("Snapshot checksum changed")
            if src == "HF" and reader and any(x["source"] == "HF" for x in errors):
                raise ValueError("Missing or invalid lookup")
            batch = pd.DataFrame(reader(path, *args)) if reader else pd.DataFrame()
            if reader:
                batches.append(batch)
            manifest.append(dict(source=src, path=name, original_url=LICENSES[src][0], direct_url=url,
                                 pinned_url=pinned, codes=codes, retrieved=AS_OF, sha256=sha,
                                 format=path.suffix[1:], rows=pq.ParquetFile(path).metadata.num_rows
                                 if src == "HF" else len(batch), staged=len(batch),
                                 rights=LICENSES[src][1], limitations=LICENSES[src][2]))
        except Exception as exc:
            errors.append(dict(source=src, path=name, error=str(exc)))
    return pd.concat(batches, ignore_index=True) if batches else pd.DataFrame(), pd.DataFrame(manifest), errors
