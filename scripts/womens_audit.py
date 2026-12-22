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


def audit_frame(df: pd.DataFrame) -> pd.DataFrame:
    """One-row quality summary per source competition and reported cycle."""
    rows = []
    keys = [c for c in ("source", "competition", "cycle") if c in df]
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
    fixtures["home_goals"] = fixtures.goals_home
    fixtures["away_goals"] = fixtures.goals_away
    fixtures["source"] = "HF"
    fixtures["cycle"] = pd.to_datetime(fixtures.date_utc, errors="coerce").dt.year.astype("Int64").astype(str)
    fixtures["source_match_id"] = fixtures.id.astype(str)
    fixtures["reported_status"] = fixtures.status
    keep = ["source", "competition", "cycle", "source_match_id", "date", "home_team", "away_team", "home_goals", "away_goals", "reported_status", "league_id"]
    staged = fixtures[keep].copy()
    staged["as_of_date"] = AS_OF
    staged["date_after_audit_date"] = pd.to_datetime(staged.date, errors="coerce").gt(pd.Timestamp(AS_OF))
    OUT.mkdir(parents=True, exist_ok=True)
    STAGING.parent.mkdir(parents=True, exist_ok=True)
    staged.to_csv(STAGING, index=False)
    audit_frame(staged).to_csv(OUT / "source_cycle_quality.csv", index=False)
    selected.to_csv(OUT / "provider_league_catalogue.csv", index=False)
    manifest = []
    for path in [raw / "leagues.parquet", raw / "teams.parquet", raw / "fixtures.parquet"]:
        manifest.append(dict(source="HF", path=str(path.relative_to(ROOT)), retrieved="2026-12-15",
                             version="f0cbe86bee3f28cc4b803f735a5287968741c471",
                             sha256=sha256(path), url="https://huggingface.co/datasets/eatpizzanot/soccer-dataset"))
    pd.DataFrame(manifest).to_csv(OUT / "source_manifest.csv", index=False)


if __name__ == "__main__":
    build()
