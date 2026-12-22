"""Task 22B revised candidate windows and development-only profiles.

The original Task 22 candidate export and profiles are preserved separately.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import womens_profiles as profiles


def build_task22b():
    profiles.OUT = profiles.ROOT / 'results/tables/womens_football_scoring_profiles/task22b'
    profiles.FIG = profiles.ROOT / 'results/figures/womens_football_scoring_profiles/task22b'
    return profiles.build()


if __name__ == '__main__':
    build_task22b()
