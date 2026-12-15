"""
Regression gate for CI: fails the build when a run gets worse than the agreed floor.

    python -m evals.gate evals/results/<run>.summary.json --profile offline-python

Profiles live in evals/baseline.json. A metric path like "recall.syntax.rate"
is read from the summary; "min" means it must not drop below, "max" means it
must not rise above. A null limit is skipped - set it after your first real
run so the gate protects numbers you've actually measured.
"""
import argparse
import json
import sys

from evals.common import EVALS


def lookup(summary, path):
    """Returns (value, n). n is the sample size when the metric carries one, else None."""
    cur, parent = summary, None
    for part in path.split("."):
        parent, cur = cur, cur[part]
    n = parent.get("n") if isinstance(parent, dict) else None
    return cur, n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("summary")
    ap.add_argument("--profile", required=True)
    ap.add_argument("--baseline", default=str(EVALS / "baseline.json"))
    args = ap.parse_args(argv)

    summary = json.load(open(args.summary))
    rules = json.load(open(args.baseline))["profiles"][args.profile]
    failed = []
    for path, limits in rules.items():
        value, n = lookup(summary, path)
        lo, hi = limits.get("min"), limits.get("max")
        if n == 0:
            print(f"skip {path:34s}   (no items of this kind in the run)")
            continue
        bad = (lo is not None and value < lo) or (hi is not None and value > hi)
        print(f"{'FAIL' if bad else 'ok  '} {path:34s} = {value:.4f}   (min {lo}, max {hi})")
        if bad:
            failed.append(path)
    if failed:
        sys.exit(f"\nregression gate failed on: {', '.join(failed)}")
    print("\nregression gate passed")


if __name__ == "__main__":
    main()
