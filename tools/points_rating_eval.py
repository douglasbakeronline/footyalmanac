"""Attack and defence in points beside the Elo (26 Dec 2026): the sports in
sports.POINTS, as live now against the same Elo without the points rating and
with the curve that was live before. Paired and bootstrapped on the check
season (rule 3's gates and the 65%+ honesty guard) and on this season's games,
which nothing was fitted on. The published record is not read. Writes nothing.

    python3 tools/points_rating_eval.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import elo_extras_eval as X  # noqa: E402
import sports  # noqa: E402

BEFORE = {
    "cfb": {"params": {"k": 32, "hfa": 50, "regress": 0.5, "mov": 1, "earlyK": 1.5, "earlyN": 4,
                       "oppMix": 1.0}, "cal": {"a": 0.031, "b": 1.0649}},
}


def main():
    X.BEFORE = BEFORE
    return {s: X.report(s) for s in BEFORE}


if __name__ == "__main__":
    main()
