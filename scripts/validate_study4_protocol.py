"""Read-only validation of Study 4 candidate splits and fixture integrity."""
import csv
import hashlib
import json
from datetime import date
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/study4_protocol.json"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def validate(root=ROOT):
    config = json.loads((root / "config/study4_protocol.json").read_text())
    rows = read_csv(root / "data/processed/womens_matches_candidates.csv")
    periods = read_csv(root / "results/tables/womens_football_scoring_profiles/task22b/period_match_counts.csv")
    identity_rows = read_csv(root / "results/tables/study4_protocol/canonical_team_identity_map.csv")
    identities = {(r["competition"], r["source"], r["source_team_name"]): r["canonical_team_id"] for r in identity_rows}
    manifest_path = root / "results/tables/study4_protocol/frozen_data_manifest.csv"
    expected = {x["competition"]: {"matches": x["matches"], "period_cycles": x["cycles"]}
                for x in config["primary_cohort"]}
    assert len(expected) == 8
    keys, counts, cycles, errors = set(), Counter(), defaultdict(Counter), Counter()
    dates, graph = defaultdict(list), defaultdict(dict)
    for row in rows:
        comp = row["candidate_competition"]
        assert comp in expected, f"unexpected competition {comp}"
        key = row["match_key"]
        assert key and key not in keys, f"missing or duplicate fixture key {key}"
        keys.add(key)
        assert row["candidate_period"] in {"development", "validation", "test"}
        assert row["candidate_cycle"]
        assert row["home_team"].strip() and row["away_team"].strip()
        assert row["home_team"].strip() != row["away_team"].strip()
        assert row["date"] and int(row["home_goals"]) >= 0 and int(row["away_goals"]) >= 0
        date.fromisoformat(row["date"])
        assert row["status_basis"]
        for side in ("home", "away"):
            assert row[f"{side}_team_canonical_id"]
            assert identities.get((comp, row["source"], row[f"{side}_team"])) == row[f"{side}_team_canonical_id"]
        counts[comp, row["candidate_period"]] += 1
        cycles[comp, row["candidate_period"]][row["candidate_cycle"]] += 1
        dates[comp, row["candidate_period"], row["candidate_cycle"]].append(row["date"])
        graph[comp, row["candidate_cycle"]].setdefault(row["home_team_canonical_id"], set()).add(row["away_team_canonical_id"])
        graph[comp, row["candidate_cycle"]].setdefault(row["away_team_canonical_id"], set()).add(row["home_team_canonical_id"])
        if not row["home_team_source_id"] or not row["away_team_source_id"]:
            errors["missing_provider_team_ids"] += 1
        if not row["reported_status"]:
            errors["status_unreported"] += 1
    for comp, spec in expected.items():
        previous_last = ""
        for period in ("development", "validation", "test"):
            assert counts[comp, period] == spec["matches"][period], (comp, period, counts[comp, period])
            assert sorted(cycles[comp, period]) == spec["period_cycles"][period], (comp, period, cycles[comp, period])
            for cycle in spec["period_cycles"][period]:
                cycle_dates = dates[comp, period, cycle]
                assert min(cycle_dates) <= max(cycle_dates)
                assert previous_last < min(cycle_dates), f"chronology/leakage {comp} {cycle}"
                previous_last = max(cycle_dates)
                teams = set(graph[comp, cycle])
                assert teams
                reached = {next(iter(teams))}
                while True:
                    expanded = reached | set().union(*(graph[comp, cycle][team] for team in reached))
                    if expanded == reached:
                        break
                    reached = expanded
                assert reached == teams, f"disconnected schedule {comp} {cycle}"
    table = {r["candidate_competition"]: r for r in periods}
    assert set(table) == set(expected)
    for comp, spec in expected.items():
        assert {p: int(table[comp][p]) for p in ("development", "validation", "test")} == spec["matches"]
    dfb = {(r["date"], r["home_team"], r["away_team"], int(r["home_goals"]), int(r["away_goals"]))
           for r in rows if r["competition"] == "Frauen-Bundesliga" and r["away_team"] in {"USV Jena", "Carl-Zeiss Jena"}
           and r["date"] in {"2019-10-20", "2020-06-07"}}
    assert dfb == {("2019-10-20", "Freiburg", "USV Jena", 4, 0), ("2020-06-07", "Freiburg", "USV Jena", 6, 0)}
    manifest_rows = read_csv(manifest_path)
    for item in manifest_rows:
        payload = (root / item["path"]).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == item["sha256"], f"manifest checksum {item['path']}"
        assert len(payload) == int(item["bytes"]), f"manifest size {item['path']}"
    return {"competitions": len(expected), "fixtures": len(rows), "development": sum(v for (c,p),v in counts.items() if p == "development"),
            "validation": sum(v for (c,p),v in counts.items() if p == "validation"), "test": sum(v for (c,p),v in counts.items() if p == "test"),
            "unique_fixture_keys": len(keys), "missing_provider_team_ids": errors["missing_provider_team_ids"],
            "status_unreported": errors["status_unreported"], "canonical_team_entries": len(identities),
            "missing_canonical_ids": sum(not r["home_team_canonical_id"] or not r["away_team_canonical_id"] for r in rows),
            "connectivity_cycles": len(graph), "manifest_files_verified": len(manifest_rows),
            "candidate_sha256": hashlib.sha256((root / "data/processed/womens_matches_candidates.csv").read_bytes()).hexdigest()}


if __name__ == "__main__":
    for name, value in validate().items():
        print(f"PASS {name} = {value}")
