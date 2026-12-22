"""Write the immutable Study 4 v1.0.0 input manifest."""
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "config/study4_protocol.json",
    "data/processed/womens_matches_candidates.csv",
    "data/processed/womens_matches_staging.csv",
    "results/tables/study4_protocol/canonical_team_identity_map.csv",
    "results/tables/womens_football_scoring_profiles/task22b/candidate_cycle_audit.csv",
    "results/tables/womens_football_scoring_profiles/task22b/period_match_counts.csv",
    "results/tables/womens_football_data_audit/source_manifest.csv",
    "docs/study4_research_protocol.md",
    "docs/study4_statistical_analysis_plan.md",
    "docs/study4_comparative_design.md",
    "docs/study4_protocol_freeze.md",
    "scripts/finalize_study4_dataset.py",
    "scripts/validate_study4_protocol.py",
    "scripts/freeze_study4_protocol.py",
    "tests/test_study4_protocol.py",
]


def build():
    manifest = ROOT / "results/tables/study4_protocol/frozen_data_manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["path", "sha256", "bytes"])
        for relative in FILES:
            path = ROOT / relative
            writer.writerow([relative, hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size])
    return manifest


if __name__ == "__main__":
    print(build())
