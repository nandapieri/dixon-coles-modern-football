"""Add reviewed competition-specific canonical team IDs to the Task 22B rows."""
import csv
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALIASES = {
    "Australia — A-League Women": {
        "Adelaide Utd": "Adelaide United", "Canberra Utd": "Canberra United",
        "Melb City": "Melbourne City", "Melb Victory": "Melbourne Victory",
        "W Sydney": "Western Sydney Wanderers",
    },
    "Brazil — Brasileirão Feminino A1": {
        "Santos": "Santos FC", "Kindermann/Avaí": "Avaí Kindermann",
        "Avaí": "Avaí Kindermann", "Botafogo FR": "Botafogo",
        "CA Mineiro": "Atlético Mineiro", "Grêmio FBPA": "Grêmio",
        "Real Brasília FC": "Real Brasília", "SE Palmeiras": "Palmeiras",
        "São Paulo FC": "São Paulo", "EC Vitória": "Vitória",
        "AAD Vitória": "Vitória das Tabocas", "Recife": "Sport Recife",
    },
    "England — WSL": {},
    "Germany — Frauen-Bundesliga": {
        "E. Frankfurt": "Eintracht Frankfurt", "FFC Frankfurt": "Eintracht Frankfurt",
        "USV Jena": "Carl-Zeiss Jena", "Carl-Zeiss Jena": "Carl-Zeiss Jena",
    },
    "Norway — Toppserien": {"Trondheims-Ørn": "Rosenborg"},
    "Spain — Liga F": {}, "Sweden — Damallsvenskan": {},
    "USA — NWSL": {"17": "Bay FC"},
}


def slug(value):
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")


def finalize(root=ROOT):
    source = root / "data/processed/womens_matches_candidates.csv"
    staging = root / "data/processed/womens_matches_staging.csv"
    with staging.open(encoding="utf-8-sig", newline="") as stream:
        staging_rows = list(csv.DictReader(stream))
    provider = {}
    for row in staging_rows:
        provider[row["source"], row["source_match_id"]] = (
            row["home_team_source_id"], row["away_team_source_id"],
            row["home_team"], row["away_team"],
        )
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
        fields = list(rows[0]) + ["home_team_canonical_id", "away_team_canonical_id", "status_basis"]
    teams, counts = {}, Counter()
    for row in rows:
        comp, source_name = row["candidate_competition"], row["source"]
        aliases = ALIASES[comp]
        for side in ("home", "away"):
            name = row[f"{side}_team"]
            canonical_name = aliases.get(name, name)
            match = provider.get((source_name, row["source_match_id"]))
            provider_id = ""
            if match:
                provider_id = match[0 if side == "home" else 1]
            # Use provider IDs where present; otherwise the reviewed competition-specific name map.
            team_id = f"{row['competition_code']}:provider:{provider_id}" if provider_id else f"{row['competition_code']}:{slug(canonical_name)}"
            row[f"{side}_team_canonical_id"] = team_id
            teams[comp, source_name, name] = (canonical_name, team_id, provider_id)
            if provider_id:
                counts[source_name + " provider ID"] += 1
            else:
                counts[source_name + " reviewed name ID"] += 1
        row["status_basis"] = {
            "HF": "provider status FT; nonnegative regulation score",
            "EWF": "EWF match-result row and score; source note retained",
            "nwslR": "nwslR match-results table with score; event-status field not in source schema",
            "worldfootballR": "pinned match_results table with score; event-status field not in source schema",
        }.get(source_name, "scored match-result row")
    with source.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    map_path = root / "results/tables/study4_protocol/canonical_team_identity_map.csv"
    map_path.parent.mkdir(parents=True, exist_ok=True)
    with map_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["competition", "source", "source_team_name", "canonical_team_name", "canonical_team_id", "provider_team_id", "resolution"])
        for (comp, source_name, name), (canonical, team_id, provider_id) in sorted(teams.items()):
            writer.writerow([comp, source_name, name, canonical, team_id, provider_id,
                             "provider ID" if provider_id else ("reviewed alias" if canonical != name else "competition-scoped source name; no provider ID")])
    return len(rows), len(teams), dict(counts)


if __name__ == "__main__":
    print(finalize())
