import csv
import json
import random

import pytest

from evals.common import DATASET, read_jsonl
from evals.judge import calibrate, checks, judge, sheet
from evals.judge.common import CRITERIA, reference_note
from evals.judge.generate import sample

GOOD_BEGINNER = {
    "breakdown": [{"line_or_block": "def gcd(a, b):", "explanation": "starts a recipe"},
                  {"line_or_block": "while b:", "explanation": "keep going while b is not zero"},
                  {"line_or_block": "a, b = b, a % b", "explanation": "swap"},
                  {"line_or_block": "return a", "explanation": "give back a"}],
    "analogy": "like cutting tiles", "bugs": [],
}


def _row(level, gold="clean", expl=None, code="def gcd(a, b):\n    while b:\n        a, b = b, a % b\n    return a\n"):
    return {"expl_id": f"x|{level}", "item_id": "x", "language": "python", "level": level, "gold": gold,
            "bug_line": 2, "bug_description": "loop never ends", "code": code, "explanation": expl or {}}


def test_sample_is_stratified():
    s = sample(read_jsonl(DATASET))
    assert len(s) == 16
    assert {r["language"] for r in s} == {"python", "javascript", "cpp", "java"}
    assert {r["task"] for r in s if r["label"] == "clean"} == {"arrays", "binary_search", "strings", "math"}


def test_level_checks():
    c = checks.run_checks(_row("Beginner", expl=GOOD_BEGINNER))
    assert c["schema_ok"] and c["no_big_o"] and c["has_analogy"] and c["line_coverage"] and c["no_invented_bug"]
    assert c["mentions_big_o"] is None and c["reports_bug"] is None
    bad = dict(GOOD_BEGINNER, analogy="", bugs=[{"description": "off by one", "concrete_fix": "x"}])
    bad["breakdown"] = bad["breakdown"][:1] + [{"line_or_block": "loop", "explanation": "runs in O(n) time"}]
    c = checks.run_checks(_row("Beginner", expl=bad))
    assert c["no_big_o"] is False and c["has_analogy"] is False and c["line_coverage"] is False
    assert c["no_invented_bug"] is False
    assert checks.run_checks(_row("Expert", gold="logic", expl=GOOD_BEGINNER))["reports_bug"] is False
    assert checks.run_checks(_row("Expert", expl={"oops": 1}))["schema_ok"] is False


def test_parse_scores_rejects_bad_judge_output():
    ok = {c: {"score": 4, "reason": "r"} for c in CRITERIA}
    assert judge.parse_scores(json.dumps(ok))["clarity"]["score"] == 4
    assert judge.parse_scores(json.dumps({**ok, "clarity": {"score": 7}})) is None
    assert judge.parse_scores(json.dumps({**ok, "clarity": {"score": "great"}})) is None
    assert judge.parse_scores("not json") is None


def test_judge_prompt_has_reference_and_rubric():
    r = _row("Expert", gold="logic", expl=GOOD_BEGINNER)
    p = judge.build_prompt(r)
    assert reference_note(r) in p and "<program>" in p and "Requested level: Expert" in p
    assert "bug_handling" in judge.SYSTEM


def _write_sheet(path, ids, scores_for, grader):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "expl_id", "level", "grader"] + CRITERIA + ["notes"])
        for k, i in enumerate(ids):
            w.writerow([k, i, "Beginner", grader] + [scores_for(i, c) for c in CRITERIA] + [""])


@pytest.mark.parametrize("agree", [True, False])
def test_calibration_verdicts(tmp_path, agree):
    rng = random.Random(3)
    ids = [f"e{k}" for k in range(40)]
    truth = {i: {c: rng.randint(1, 5) for c in CRITERIA} for i in ids}
    judge_path = tmp_path / "ex.judge-m.jsonl"
    with open(judge_path, "w") as f:
        for i in ids:
            s = truth[i] if agree else {c: rng.randint(1, 5) for c in CRITERIA}
            f.write(json.dumps({"expl_id": i, "repeat": 0, "scores": {c: {"score": s[c]} for c in CRITERIA}}) + "\n")
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    _write_sheet(a, ids, lambda i, c: truth[i][c], "a")
    _write_sheet(b, ids, lambda i, c: truth[i][c], "b")
    calibrate.main([str(judge_path), str(a), str(b)])
    md = (tmp_path / "ex.judge-m.calibration.md").read_text()
    assert ("trust the judge" in md) == agree
    assert "human vs human" in md


def test_sheet_is_blind_and_complete(tmp_path):
    rows = [_row(l, expl=GOOD_BEGINNER) | {"expl_id": f"x|{l}"} for l in ("Beginner", "Intermediate", "Expert")]
    p = tmp_path / "explanations-t.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows))
    sheet.main([str(p), "--grader", "a"])
    text = (tmp_path / "explanations-t.grading-a.csv").read_text()
    assert text.count("x|") == 3 and "score" not in text.lower().split("\n")[0]
