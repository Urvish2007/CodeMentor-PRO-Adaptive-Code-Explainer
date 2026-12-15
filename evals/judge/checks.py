"""
Step 2: deterministic checks on the explanations. No model involved.

    python -m evals.judge.checks evals/results/explanations-<run>.jsonl

These are rules the app's own prompts promise, written as code:
  schema_ok          the JSON has breakdown / analogy / bugs in the right shape
  no_big_o           Beginner must not mention Big-O
  mentions_big_o     Intermediate and Expert must mention complexity
  has_analogy        Beginner and Intermediate must give an analogy
  line_coverage      Beginner should walk through (almost) every line: share of
                     real code lines quoted in the breakdown, pass at >= 0.6
  reports_bug        program has a known bug -> the bugs list is not empty
  no_invented_bug    program is correct -> the bugs list is empty

A check that doesn't apply to an explanation is None and isn't counted.
Cheap, exact and repeatable, so anything that can be checked this way is,
and the LLM judge only gets the parts that need judgement.
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from evals import metrics as M
from evals.common import read_jsonl, write_jsonl
from evals.judge.common import BIG_O, LEVELS, explanation_text

TRIVIAL = re.compile(r"^[\s{}();]*$")
COVERAGE_PASS = 0.6


def code_lines(code: str):
    out = []
    for line in code.splitlines():
        s = line.strip()
        if not s or TRIVIAL.match(s) or s.startswith(("#include", "import ", "using namespace", "//", "#")):
            continue
        out.append(s)
    return out


def line_coverage(code: str, expl: dict) -> float:
    quoted = " ".join(str(b.get("line_or_block", "")) for b in expl.get("breakdown") or [] if isinstance(b, dict))
    quoted = re.sub(r"\s+", "", quoted)
    lines = code_lines(code)
    if not lines:
        return 1.0
    hit = sum(1 for l in lines if re.sub(r"\s+", "", l) in quoted)
    return hit / len(lines)


def run_checks(row) -> dict:
    expl, level, gold = row.get("explanation") or {}, row["level"], row["gold"]
    breakdown = expl.get("breakdown") if isinstance(expl, dict) else None
    schema_ok = (isinstance(expl, dict) and isinstance(breakdown, list) and len(breakdown) > 0
                 and all(isinstance(b, dict) and "explanation" in b for b in breakdown)
                 and isinstance(expl.get("bugs", []), list))
    text = explanation_text(expl) if schema_ok else ""
    bugs = [b for b in (expl.get("bugs") or []) if isinstance(b, dict) and str(b.get("description", "")).strip()] if schema_ok else []
    cov = line_coverage(row["code"], expl) if schema_ok else 0.0
    return {
        "schema_ok": schema_ok,
        "no_big_o": (not BIG_O.search(text)) if level == "Beginner" and schema_ok else None,
        "mentions_big_o": bool(BIG_O.search(text)) if level != "Beginner" and schema_ok else None,
        "has_analogy": bool(str(expl.get("analogy", "")).strip()) if level != "Expert" and schema_ok else None,
        "line_coverage": (cov >= COVERAGE_PASS) if level == "Beginner" and schema_ok else None,
        "reports_bug": bool(bugs) if gold != "clean" and schema_ok else None,
        "no_invented_bug": (not bugs) if gold == "clean" and schema_ok else None,
        "_coverage_ratio": round(cov, 3) if level == "Beginner" else None,
    }


def summarise(rows):
    table = defaultdict(lambda: [0, 0])  # (check, level) -> [passed, applicable]
    for r in rows:
        for name, val in r["checks"].items():
            if name.startswith("_") or val is None:
                continue
            for key in ((name, r["level"]), (name, "all")):
                table[key][1] += 1
                table[key][0] += int(bool(val))
    return table


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("explanations")
    args = ap.parse_args(argv)
    rows = read_jsonl(args.explanations)
    for r in rows:
        r["checks"] = run_checks(r)
    out = Path(args.explanations).with_suffix("").as_posix() + ".checks.jsonl"
    write_jsonl(out, [{"expl_id": r["expl_id"], "level": r["level"], "gold": r["gold"], **r["checks"]} for r in rows])

    table = summarise(rows)
    names = ["schema_ok", "no_big_o", "mentions_big_o", "has_analogy", "line_coverage", "reports_bug", "no_invented_bug"]
    L = ["# Deterministic explanation checks\n", f"{len(rows)} explanations. Pass rate with 95% Wilson CI.\n",
         "| check | " + " | ".join(LEVELS) + " | all |", "|---|" + "---|" * (len(LEVELS) + 1)]
    for name in names:
        cells = []
        for lvl in LEVELS + ["all"]:
            p, n = table.get((name, lvl), (0, 0))
            if n == 0:
                cells.append("-")
            else:
                lo, hi = M.wilson_interval(p, n)
                cells.append(f"{p}/{n} ({100 * p / n:.0f}%, [{100 * lo:.0f}, {100 * hi:.0f}])")
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    md = "\n".join(L) + "\n"
    Path(out.replace(".checks.jsonl", ".checks.md")).write_text(md)
    print(md)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
