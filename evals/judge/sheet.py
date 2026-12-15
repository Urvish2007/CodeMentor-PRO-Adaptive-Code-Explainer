"""
Step 4: a blind grading sheet for humans.

    python -m evals.judge.sheet evals/results/explanations-<run>.jsonl --grader urvish

Writes two files next to the explanations:
  ...grading-<grader>.md   everything to read: program, level, reference note, explanation
  ...grading-<grader>.csv  one row per explanation, empty score columns to fill in (1-5)

Order is shuffled (seeded per grader) and judge scores are not shown, so the
human grade isn't anchored on the model's. For inter-rater agreement, give a
second person their own sheet with a different --grader name and don't compare
notes until both are done.
"""
import argparse
import csv
import random
from pathlib import Path

from evals.common import read_jsonl
from evals.judge.common import CRITERIA, explanation_text, reference_note


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("explanations")
    ap.add_argument("--grader", required=True)
    ap.add_argument("--limit", type=int, default=0, help="grade only a random subset of this size")
    args = ap.parse_args(argv)

    rows = [r for r in read_jsonl(args.explanations) if not r.get("error")]
    rng = random.Random(f"sheet-{args.grader}")
    rng.shuffle(rows)
    if args.limit:
        rows = rows[: args.limit]

    base = Path(args.explanations).with_suffix("").as_posix() + f".grading-{args.grader}"
    md = [f"# Grading packet for {args.grader}\n",
          "Score each criterion 1-5 with evals/judge/rubric.md open. Fill the CSV, not this file.\n"]
    for k, r in enumerate(rows, 1):
        fence = {"python": "python", "javascript": "javascript", "cpp": "cpp", "java": "java"}[r["language"]]
        md += [f"\n---\n\n## {k}. `{r['expl_id']}`\n",
               f"**Level asked:** {r['level']}  \n**Reference note:** {reference_note(r)}\n",
               f"```{fence}\n{r['code']}\n```\n", "**Explanation:**\n",
               explanation_text(r["explanation"]) or "(empty)", ""]
    Path(base + ".md").write_text("\n".join(md) + "\n")

    with open(base + ".csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "expl_id", "level", "grader"] + CRITERIA + ["notes"])
        for k, r in enumerate(rows, 1):
            w.writerow([k, r["expl_id"], r["level"], args.grader] + [""] * len(CRITERIA) + [""])
    print(f"wrote {base}.md and {base}.csv ({len(rows)} explanations)")


if __name__ == "__main__":
    main()
