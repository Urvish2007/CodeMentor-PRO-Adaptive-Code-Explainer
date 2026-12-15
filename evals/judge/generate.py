"""
Step 1 of the explanation eval: get the app to explain benchmark programs.

    python -m evals.judge.generate                    # 16 programs x 3 levels = 48 explanations
    python -m evals.judge.generate --per-language 2   # smaller sample

Picks a stratified sample - every language, every task, a mix of correct code,
logic bugs and crashes - then calls the app's own generate_breakdown() for each
level. Output: evals/results/explanations-<run>.jsonl
"""
import argparse
import os
import sys
import time

from evals.common import DATASET, RESULTS, git_commit, now_utc, read_jsonl, write_jsonl
from evals.judge.common import LEVELS

# each language explains 4 programs: 1 correct, 2 logic bugs, 1 crash. The label
# rotates across languages so every task gets every kind of program somewhere,
# and the task doesn't secretly stand in for the label.
SLOT_LABELS = ["clean", "logic-1", "runtime-1", "logic-2"]
TASK_ORDER = ["arrays", "binary_search", "strings", "math"]
LANG_ORDER = ["python", "javascript", "cpp", "java"]


def sample(rows, per_language=4):
    by_id = {r["id"]: r for r in rows}
    picked = []
    for li, lang in enumerate(LANG_ORDER):
        for slot, task in enumerate(TASK_ORDER):
            if len([p for p in picked if p["language"] == lang]) >= per_language:
                break
            label = SLOT_LABELS[(slot + li) % 4]
            picked.append(by_id[f"{lang}/{task}/{label}"])
    return picked


def get_breakdown_fn():
    try:
        from agent import generate_breakdown  # the exact function the app calls
        return generate_breakdown, "agent.generate_breakdown"
    except ImportError as e:
        # agent.py pulls in langgraph + search tools; if those aren't installed, use the
        # same prompt construction directly so the eval still measures the same thing
        from llm import call_groq_json
        from prompts import JSON_OUTPUT_INSTRUCTIONS, LEVEL_PROMPTS
        print(f"note: agent.py not importable ({e}); using the identical prompt from prompts.py", file=sys.stderr)

        def generate_breakdown(code, language, level):
            return call_groq_json(LEVEL_PROMPTS[level] + "\n\n" + JSON_OUTPUT_INSTRUCTIONS,
                                  f"Language: {language}\n\nCode:\n{code}")
        return generate_breakdown, "prompts replica"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-language", type=int, default=4, choices=[1, 2, 3, 4])
    ap.add_argument("--model")
    ap.add_argument("--run-id", default="")
    args = ap.parse_args(argv)
    if args.model:
        os.environ["GROQ_MODEL"] = args.model

    import config
    if not config.GROQ_API_KEY1:
        sys.exit("GROQ_API_KEY1 is not set.")
    breakdown, source = get_breakdown_fn()

    items = sample(read_jsonl(DATASET), args.per_language)
    run_id = args.run_id or time.strftime("%Y%m%d-%H%M%S")
    out = []
    for item in items:
        for level in LEVELS:
            start = time.monotonic()
            try:
                expl, err = breakdown(item["code"], item["language"], level), None
            except Exception as e:  # keep going; a failed generation is itself a result
                expl, err = {}, str(e)
            out.append({
                "expl_id": f"{item['id']}|{level}",
                "item_id": item["id"], "language": item["language"], "level": level,
                "gold": item["label"], "bug_line": item["bug_line"], "bug_description": item["description"],
                "code": item["code"], "explanation": expl, "error": err,
                "model": config.GROQ_MODEL, "source": source,
                "latency_s": round(time.monotonic() - start, 2),
            })
            print(f"{item['id']:32s} {level:12s} {'ERROR ' + err[:60] if err else 'ok'}", flush=True)

    path = RESULTS / f"explanations-{run_id}.jsonl"
    write_jsonl(path, out)
    (RESULTS / f"explanations-{run_id}.meta.json").write_text(
        __import__("json").dumps({"run_id": run_id, "model": config.GROQ_MODEL, "source": source,
                                  "git_commit": git_commit(), "created": now_utc(), "n": len(out)}, indent=2))
    print(f"\nwrote {path}\nnext: python -m evals.judge.checks {path}")


if __name__ == "__main__":
    main()
