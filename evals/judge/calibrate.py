"""
Step 5: can the LLM judge be trusted? Compare it with human grades.

    python -m evals.judge.calibrate <judge.jsonl> <grading-a.csv> [<grading-b.csv>]

For each rubric criterion it reports, with 95% bootstrap CIs where it matters:
  - judge vs human: exact agreement, within-1 agreement, quadratic weighted
    kappa (main number) and Spearman correlation
  - human vs human (if two sheets are given): the same numbers - this is the
    ceiling; a judge can't be expected to agree with a person more than two
    people agree with each other
  - leniency: mean judge score minus mean human score (positive = judge is softer)
  - length bias: does the judge's score track explanation length more than the
    human's does?
  - judge stability (if the judge ran with --repeats): exact agreement between
    its own repeated scores

Verdict per criterion: "trust" when weighted kappa >= 0.6 with the lower CI
bound >= 0.4, and (if there are two humans) the judge is no more than 0.1 below
the human-human kappa. Otherwise "keep a human in the loop".
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from evals import metrics as M
from evals.common import read_jsonl
from evals.judge.common import CRITERIA, explanation_text

SCALE = [1, 2, 3, 4, 5]


def load_human(path):
    grades, grader = {}, None
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            grader = row.get("grader") or Path(path).stem
            try:
                grades[row["expl_id"]] = {c: int(row[c]) for c in CRITERIA}
            except (ValueError, KeyError):
                continue  # not graded yet
    return grader, grades


def load_judge(path):
    by_rep = defaultdict(dict)
    for r in read_jsonl(path):
        if r.get("scores"):
            by_rep[r["repeat"]][r["expl_id"]] = {c: r["scores"][c]["score"] for c in CRITERIA}
    return by_rep


def pair_stats(a, b):
    """a, b: equal-length lists of 1-5 scores for the same explanations."""
    n = len(a)
    qwk = M.cohen_kappa(a, b, SCALE, weights="quadratic")
    lo, hi = M.bootstrap_ci(n, lambda idx: M.cohen_kappa([a[k] for k in idx], [b[k] for k in idx], SCALE, "quadratic"))
    return {"n": n, "exact": M.exact_agreement(a, b), "within1": M.within_one(a, b),
            "qwk": qwk, "qwk_ci": (lo, hi), "spearman": M.spearman(a, b)}


def fmt(s):
    return (f"n={s['n']}, exact {100 * s['exact']:.0f}%, within-1 {100 * s['within1']:.0f}%, "
            f"weighted kappa {s['qwk']:.2f} [{s['qwk_ci'][0]:.2f}, {s['qwk_ci'][1]:.2f}], "
            f"Spearman {s['spearman']:.2f}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("judge")
    ap.add_argument("humans", nargs="+")
    ap.add_argument("--explanations", help="explanations JSONL, for the length-bias check (auto-detected)")
    args = ap.parse_args(argv)

    judge_reps = load_judge(args.judge)
    judge = judge_reps[0]
    humans = [load_human(p) for p in args.humans]
    expl_path = args.explanations or args.judge.split(".judge-")[0] + ".jsonl"
    lengths = {}
    if Path(expl_path).exists():
        lengths = {r["expl_id"]: len(explanation_text(r.get("explanation") or {}).split()) for r in read_jsonl(expl_path)}

    L = [f"# Judge calibration: `{Path(args.judge).name}`\n"]
    for name, grades in humans:
        L.append(f"- human grader `{name}`: {len(grades)} explanations graded")
    L.append("")

    for c in CRITERIA:
        L.append(f"## {c}\n")
        verdict_qwk, verdict_lo = None, None
        for name, grades in humans:
            ids = sorted(set(grades) & set(judge))
            if len(ids) < 5:
                L.append(f"- judge vs {name}: only {len(ids)} shared grades, need at least 5")
                continue
            j = [judge[i][c] for i in ids]
            h = [grades[i][c] for i in ids]
            s = pair_stats(j, h)
            L.append(f"- judge vs {name}: {fmt(s)}")
            L.append(f"  - leniency (judge minus human mean): {np.mean(j) - np.mean(h):+.2f}")
            if lengths:
                ln = [lengths.get(i, 0) for i in ids]
                L.append(f"  - length bias: Spearman(length, judge) {M.spearman(ln, j):.2f} vs "
                         f"Spearman(length, {name}) {M.spearman(ln, h):.2f}")
            if verdict_qwk is None or s["qwk"] < verdict_qwk:
                verdict_qwk, verdict_lo = s["qwk"], s["qwk_ci"][0]   # judge must pass against every human

        ceiling = None
        if len(humans) >= 2:
            (na, ga), (nb, gb) = humans[0], humans[1]
            ids = sorted(set(ga) & set(gb))
            if len(ids) >= 5:
                s = pair_stats([ga[i][c] for i in ids], [gb[i][c] for i in ids])
                ceiling = s["qwk"]
                L.append(f"- human vs human ({na} vs {nb}): {fmt(s)}")

        if len(judge_reps) > 1:
            reps = [judge_reps[k] for k in sorted(judge_reps)]
            ids = sorted(set.intersection(*[set(r) for r in reps]))
            # each later repeat compared with the first one, then averaged
            agree = np.mean([M.exact_agreement([reps[0][i][c] for i in ids], [r[i][c] for i in ids])
                             for r in reps[1:]]) if ids else 0.0
            L.append(f"- judge stability across {len(reps)} repeats: same score {100 * agree:.0f}% of the time")

        if verdict_qwk is None:
            L.append("- **verdict:** not enough human grades yet\n")
        else:
            ok = verdict_qwk >= 0.6 and verdict_lo >= 0.4 and (ceiling is None or verdict_qwk >= ceiling - 0.1)
            L.append(f"- **verdict:** {'trust the judge for this criterion' if ok else 'keep a human in the loop for this criterion'}\n")

    md = "\n".join(L) + "\n"
    out = Path(args.judge).with_suffix("").as_posix() + ".calibration.md"
    Path(out).write_text(md)
    print(md)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
