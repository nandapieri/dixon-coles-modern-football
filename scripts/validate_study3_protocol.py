"""Read-only Study 3 preflight. No fitting, forecasts, scoring or inference."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path("results/tables/study3_protocol")
OLD = OUT.parent / "international_scoring_profiles"
CONFIG = Path("config/study3_protocol.json")
DATA = Path("data/processed/international_matches_candidates.csv")
MANIFEST = OUT / "frozen_data_manifest.csv"
PIN = "b1cd66e4c0cdebfe986a1776e798f2d4476da328e41d4a6d6694093168d0781d"
PERIODS = ["development"] * 4 + ["validation", "test"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def verify(path, expected):
    require(path.is_file(), f"Missing frozen input {path}")
    require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, f"SHA-256 mismatch {path}")


def check_inputs(root):
    verify(root / MANIFEST, PIN)
    hashes = {}
    for item in rows(root / MANIFEST):
        path = Path(item["path"])
        verify(root / path, item["sha256"])
        hashes[path.name] = item["sha256"]
    for item in rows(root / OLD / "selection_inputs.csv"):
        if item["file"] != "international_matches_staging.csv":
            require(hashes[item["file"]] == item["sha256"], "Task 15 selection mismatch")
    return len(list(rows(root / MANIFEST)))


def unseen_by_day(fixtures):
    days = defaultdict(list)
    for row in fixtures:
        days[row["match_date"]].append((row["home_team"], row["away_team"]))
    seen = set()
    counts = Counter()
    for day, pairs in sorted(days.items()):
        counts[day] = sum(h not in seen or a not in seen for h, a in pairs)
        seen.update(team for pair in pairs for team in pair)
    return counts


def audit(config, fixtures):
    sample = {x["code"]: x for x in config["sample"]}
    primary = set(config["primary"])
    require(len(primary) == 19 and "ARG" not in primary and config["supplementary"] == ["ARG"]
            and set(sample) == primary | {"ARG"}, "Sample membership")
    grouped = defaultdict(list)
    ids = set()
    for row in fixtures:
        code = row["code"]
        key = row["match_id"]
        require(key and key not in ids and code in sample, f"Duplicate or unknown fixture {key}")
        ids.add(key)
        require(row["research_status"] == ("new" if code in primary else "previously_examined")
                and row["competition_stage"] in config["eligibility"]["include"]
                and row["match_status"] == "regulation_result"
                and row["source"] and row["locator"], f"Eligibility {key}")
        grouped[code].append(row)
    require(set(grouped) == set(sample), "Missing competition")
    cycles = {(r["code"], r["cycle"]): r for r in config["cycles"]}
    require(len(cycles) == 120, "Missing cycle")
    totals, unseen = Counter(), Counter()
    for code, spec in sample.items():
        data = grouped[code]
        counts = unseen_by_day(data)
        labels = spec["development"].split() + [spec["validation"], spec["test"]]
        last = ""
        for label, period in zip(labels, PERIODS, strict=True):
            expected = cycles[code, label]
            batch = [r for r in data if r["competitive_cycle_id"] == label]
            context = f"{code} {label}"
            require(len(batch) == int(expected["usable"]) ==
                    int(expected["slots"]) - int(expected["excluded_slots"]), "Count " + context)
            require(period == expected["period"] and all(r["period"] == period for r in batch),
                    "Assignment " + context)
            days = {date.fromisoformat(r["match_date"]).isoformat() for r in batch}
            require(last < min(days) == expected["first"] and max(days) == expected["last"],
                    "Chronology " + context)
            last = max(days)
            n = sum(counts[day] for day in days)
            require(n == int(expected["unseen_matches"]), "Unseen teams " + context)
            if code in primary:
                totals[period] += len(batch)
                unseen[period] += n
        for period in set(PERIODS):
            require(sum(r["period"] == period for r in data) == spec[period + "_n"],
                    f"Period count {code} {period}")
    require(totals == config["totals"] == dict(development=20153, validation=5165, test=5215)
            and len(grouped["ARG"]) == config["supplementary_total"] == 3176, "Frozen counts")
    require((unseen["validation"], unseen["test"]) == (19, 26), "Primary unseen counts")
    return totals, unseen


def validate(root=ROOT):
    files = check_inputs(root)
    config = json.loads((root / CONFIG).read_text())
    require(version("penaltyblog") == "1.13.1", "Restore penaltyblog 1.13.1")
    totals, unseen = audit(config, rows(root / DATA))
    profiles = list(rows(root / OLD / "international_scoring_profiles_pretest.csv"))
    require({x["league"] for x in profiles} == set(config["primary"]) and
            sum(int(x["n_matches"]) for x in profiles) == 25318, "Pre-test profile sample")
    ref = rows(root / "results/tables/european_cross_league_analysis/european_competition_features.csv")
    require({x["league"] for x in ref} == set(config["european_reference"]), "European reference")
    return dict(version=config["version"], verified_files=files, primary=19, **totals,
                primary_total=sum(totals.values()), supplementary_ARG=3176,
                unseen_validation=unseen["validation"], unseen_test=unseen["test"],
                cycles=len(config["cycles"]), reference=11)


if __name__ == "__main__":
    try:
        for name, value in validate().items():
            print(f"PASS {name} = {value}")
    except (ValueError, OSError, KeyError) as error:
        raise SystemExit(f"STOP Study 3 protocol check failed — {error}") from error
