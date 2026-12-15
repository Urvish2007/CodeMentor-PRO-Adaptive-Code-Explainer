"""
Builds evals/dataset/bugs.jsonl from the clean programs + mutations.py.

    python -m evals.dataset.build_dataset

Each row:
  id              e.g. "python/strings/logic-2"
  language, task, domain
  label           clean | syntax | runtime | tle | logic   (the gold answer)
  bug_line        1-based line of the first changed line (None for clean)
  description     what the bug is, in plain words
  code            the full program
  expected_stdout output of the clean program (a logic bug must print something else)

Only needs to be re-run when a program or mutation changes. Run
evals/verify_labels.py afterwards - it executes every row and checks the label.
"""
import difflib
import json
from collections import Counter
from pathlib import Path

from evals.common import DATASET, file_sha256, write_jsonl
from evals.dataset.mutations import MUTATIONS, TASKS
from evals.local_exec import EXT, run_program

PROGRAMS = Path(__file__).resolve().parent / "programs"


def first_changed_line(before: str, after: str):
    a, b = before.splitlines(), after.splitlines()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag != "equal":
            return j1 + 1
    return None


def build():
    rows = []
    for (language, task), muts in MUTATIONS.items():
        src_path = PROGRAMS / language / f"{task}.{EXT[language]}"
        clean = src_path.read_text()
        result = run_program(clean, language)
        if result["status"] != "ok":
            raise SystemExit(f"clean program {src_path} did not run cleanly: {result}")
        expected = result["stdout"]

        rows.append({
            "id": f"{language}/{task}/clean", "language": language, "task": task, "domain": TASKS[task],
            "label": "clean", "bug_line": None, "description": "correct program",
            "code": clean, "expected_stdout": expected,
        })
        seen = Counter()
        for label, desc, old, new in muts:
            if clean.count(old) != 1:
                raise SystemExit(f"{language}/{task}: mutation text must appear exactly once: {old!r}")
            code = clean.replace(old, new)
            seen[label] += 1
            rows.append({
                "id": f"{language}/{task}/{label}-{seen[label]}", "language": language, "task": task,
                "domain": TASKS[task], "label": label, "bug_line": first_changed_line(clean, code),
                "description": desc, "code": code, "expected_stdout": expected,
            })

    rows.sort(key=lambda r: r["id"])
    write_jsonl(DATASET, rows)
    manifest = {
        "rows": len(rows),
        "by_label": dict(Counter(r["label"] for r in rows)),
        "by_language": dict(Counter(r["language"] for r in rows)),
        "sha256": file_sha256(DATASET),
    }
    (DATASET.parent / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    build()
