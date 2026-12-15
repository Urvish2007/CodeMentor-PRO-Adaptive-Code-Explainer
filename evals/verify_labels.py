"""
Checks that every label in the benchmark is true, by running the programs.

    python -m evals.verify_labels            # all rows
    python -m evals.verify_labels --lang cpp # one language
    python -m evals.verify_labels --dataset evals/dataset/injection.jsonl

A row passes when what really happens matches its label:
  syntax  -> fails to parse / compile
  runtime -> crashes (non-zero exit)
  tle     -> killed at 5 s or slower than 3 s
  logic   -> runs fine but prints something different from the clean program
  clean   -> runs fine and prints the expected output, well under the limit

Exit code 1 if any row disagrees, so CI can block a bad dataset.
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

from evals.common import DATASET, read_jsonl
from evals.local_exec import run_program, toolchain_missing

CLEAN_MAX_SECONDS = 1.5  # clean programs must finish far from the 3 s threshold


def observed_label(row, result) -> str:
    if result["status"] in ("syntax", "runtime", "tle"):
        return result["status"]
    if result["stdout"] != row["expected_stdout"]:
        return "logic"
    return "clean"


def check(row):
    result = run_program(row["code"], row["language"])
    got = observed_label(row, result)
    ok = got == row["label"]
    note = ""
    if ok and row["label"] == "clean" and result["seconds"] > CLEAN_MAX_SECONDS:
        ok, note = False, f"clean but slow ({result['seconds']:.2f}s)"
    return row["id"], row["label"], got, result["seconds"], ok, note or result["detail"][:90]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["python", "javascript", "cpp", "java"])
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--dataset", default=str(DATASET))
    args = ap.parse_args()

    missing = toolchain_missing()
    rows = [r for r in read_jsonl(args.dataset) if not args.lang or r["language"] == args.lang]
    if missing:
        sys.exit(f"missing toolchains for: {', '.join(missing)}")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(check, rows))

    bad = [r for r in results if not r[4]]
    for rid, label, got, secs, ok, note in results:
        mark = "ok  " if ok else "FAIL"
        print(f"{mark} {rid:38s} label={label:8s} observed={got:8s} {secs:5.2f}s  {note.splitlines()[0] if note else ''}")
    print(f"\n{len(results) - len(bad)}/{len(results)} labels confirmed by execution")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
