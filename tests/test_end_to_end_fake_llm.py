"""
Full paths with the LLM replaced by a fake: the parts that only run when there
is an API key (retry loop, logic lines, localisation, generate -> judge ->
calibrate) are exercised here without one.
"""
import csv
import json
import types

from evals.common import DATASET, read_jsonl

IDS = ["python/math/clean", "python/math/logic-1", "python/math/logic-2", "python/arrays/runtime-1"]


def test_detector_run_with_fake_llm_scores_localisation(tmp_path, monkeypatch):
    import config
    import error_detector
    from evals import report, run_detector_eval

    gold = {r["code"]: r for r in read_jsonl(DATASET) if r["id"] in IDS}

    def fake_llm(system, user):
        row = next(r for code, r in gold.items() if code.split("\n")[0] in user and code in user.replace("<\\/", "</"))
        if row["label"] == "logic":
            return {"logical_errors_found": True, "issues": [{"line": row["bug_line"], "description": "d"}]}
        return {"logical_errors_found": False, "issues": []}

    monkeypatch.setattr(config, "GROQ_API_KEY1", "test-key")
    monkeypatch.setattr(error_detector, "call_groq_json", fake_llm)
    monkeypatch.setattr(run_detector_eval, "RESULTS", tmp_path)
    out = run_detector_eval.main(["--ids", *IDS, "--run-id", "fake", "--repeats", "2"])
    recs = [json.loads(l) for l in out.read_text().splitlines()]
    assert len(recs) == 8 and all(r["llm_error"] is None for r in recs)
    assert json.loads((tmp_path / "fake.meta.json").read_text())["model"]

    report.main([str(out)])
    s = json.loads((tmp_path / "fake.summary.json").read_text())
    assert s["recall"]["logic"]["rate"] == 1.0
    assert s["logic_localisation"]["within_1_line"] == 2
    assert s["false_alarm"]["any"]["rate"] == 0.0
    assert s["flip_rate"] == 0.0


class _FakeGroq:
    """Mimics client.chat.completions.create(...) returning fixed rubric scores."""
    def __init__(self, score):
        content = json.dumps({c: {"score": score, "reason": "r"} for c in
                              ["correctness", "bug_handling", "level_fit", "clarity"]})
        msg = types.SimpleNamespace(content=content)
        resp = types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=lambda **k: resp))


def test_explanation_pipeline_with_fake_models(tmp_path, monkeypatch):
    import config
    import llm
    from evals.judge import calibrate, checks, generate, judge, sheet

    monkeypatch.setattr(config, "GROQ_API_KEY1", "test-key")
    monkeypatch.setattr(generate, "RESULTS", tmp_path)

    def fake_breakdown(code, language, level):
        first = code.strip().splitlines()[0]
        return {"breakdown": [{"line_or_block": first, "explanation": "it starts here"}],
                "analogy": "a recipe" if level != "Expert" else "", "bugs": []}

    monkeypatch.setattr(generate, "get_breakdown_fn", lambda: (fake_breakdown, "fake"))
    generate.main(["--per-language", "1", "--run-id", "t"])
    expl = tmp_path / "explanations-t.jsonl"
    rows = read_jsonl(expl)
    assert len(rows) == 4 * 3

    checks.main([str(expl)])
    chk = read_jsonl(tmp_path / "explanations-t.checks.jsonl")
    assert all(c["schema_ok"] for c in chk)

    monkeypatch.setattr(llm, "_get_client", lambda: _FakeGroq(4))
    judge.main([str(expl), "--model", "judge-x"])
    jpath = tmp_path / "explanations-t.judge-judge-x.jsonl"
    assert all(r["scores"]["clarity"]["score"] == 4 for r in read_jsonl(jpath))

    sheet.main([str(expl), "--grader", "a"])
    sheet_path = tmp_path / "explanations-t.grading-a.csv"
    filled = list(csv.DictReader(open(sheet_path)))
    for row in filled:
        for c in ["correctness", "bug_handling", "level_fit", "clarity"]:
            row[c] = "4"
    with open(sheet_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filled[0]))
        w.writeheader()
        w.writerows(filled)
    calibrate.main([str(jpath), str(sheet_path)])
    assert (tmp_path / "explanations-t.judge-judge-x.calibration.md").exists()
