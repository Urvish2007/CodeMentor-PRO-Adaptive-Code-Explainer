"""
Runs CodeMentor's real error detector over the benchmark and logs every prediction.

    python -m evals.run_detector_eval                        # full run, current model
    python -m evals.run_detector_eval --model openai/gpt-oss-20b --tag gpt-oss-20b
    python -m evals.run_detector_eval --repeats 3 --temperature 0
    python -m evals.run_detector_eval --offline --languages python   # no API key needed
    python -m evals.run_detector_eval --dataset evals/results/injection.jsonl --hardening off

It calls the same detect_errors() the app uses (with record=False so nothing
lands in the progress store). One JSON line per item per repeat goes to
evals/results/<run_id>.jsonl, plus <run_id>.meta.json with everything needed
to reproduce the run: model, temperature, prompt hash, dataset hash, git commit.

--offline swaps the LLM call for one that always fails. The execution layer
(sandbox / Judge0) still runs for real, so this measures exactly the part of
the tool that doesn't depend on a model - handy for CI without secrets.
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from evals.common import (DATASET, RESULTS, append_jsonl, environment_info, file_sha256,
                          git_commit, now_utc, read_jsonl, text_sha256)

PRIORITY = ["syntax", "runtime", "tle", "logic"]


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default=str(DATASET))
    ap.add_argument("--languages", nargs="*", help="e.g. python cpp")
    ap.add_argument("--labels", nargs="*", help="e.g. logic clean")
    ap.add_argument("--ids", nargs="*", help="run only these item ids")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--repeats", type=int, default=1, help="run each item N times to measure flip rate")
    ap.add_argument("--model", help="override GROQ_MODEL for this run")
    ap.add_argument("--temperature", help="override every LLM temperature, e.g. 0")
    ap.add_argument("--hardening", choices=["on", "off"], default="on",
                    help="prompt-injection hardening (off = old prompt format)")
    ap.add_argument("--offline", action="store_true", help="no LLM calls; execution layer only")
    ap.add_argument("--workers", type=int, default=1, help="parallel items (watch Groq rate limits)")
    ap.add_argument("--retries", type=int, default=3, help="retries when the LLM call errors (rate limits)")
    ap.add_argument("--tag", default="", help="free label for the run, e.g. a release name")
    ap.add_argument("--run-id", default="")
    return ap.parse_args(argv)


def configure_env(args):
    # config.py reads these at import time, so they must be set before importing the app
    if args.model:
        os.environ["GROQ_MODEL"] = args.model
    if args.temperature is not None:
        os.environ["CM_LLM_TEMPERATURE"] = str(args.temperature)
    os.environ["CM_PROMPT_HARDENING"] = "1" if args.hardening == "on" else "0"


def primary_label(result: dict) -> str:
    flags = flags_from(result)
    for name in PRIORITY:
        if flags[name]:
            return name
    return "clean"


def flags_from(result: dict) -> dict:
    return {
        "syntax": bool(result.get("syntax", {}).get("found")),
        "runtime": bool(result.get("runtime", {}).get("found")),
        "tle": bool(result.get("tle", {}).get("found")),
        "logic": bool(result.get("logical", {}).get("found")),
    }


def logic_lines(result: dict) -> list:
    lines = []
    for issue in result.get("logical", {}).get("issues", []) or []:
        try:
            if issue.get("line") is not None:
                lines.append(int(issue["line"]))
        except (TypeError, ValueError, AttributeError):
            pass
    return lines


def select(rows, args):
    if args.languages:
        rows = [r for r in rows if r["language"] in args.languages]
    if args.labels:
        rows = [r for r in rows if r["label"] in args.labels]
    if args.ids:
        rows = [r for r in rows if r["id"] in set(args.ids)]
    if args.limit:
        rows = rows[: args.limit]
    return rows


def main(argv=None):
    args = parse_args(argv)
    configure_env(args)

    # imported only now, after the env is set
    import config
    import error_detector
    import prompts

    if args.offline:
        def _no_llm(*_a, **_k):
            raise RuntimeError("offline run: LLM disabled")
        error_detector.call_groq_json = _no_llm
    elif not config.GROQ_API_KEY1:
        sys.exit("GROQ_API_KEY1 is not set. Add it to .env, or use --offline for the execution layer only.")

    rows = select(read_jsonl(args.dataset), args)
    if not rows:
        sys.exit("no items selected")

    run_id = args.run_id or time.strftime("%Y%m%d-%H%M%S") + (f"-{args.tag}" if args.tag else "")
    out_path = RESULTS / f"{run_id}.jsonl"
    if out_path.exists():
        sys.exit(f"{out_path} already exists; pick another --run-id")

    meta = {
        "run_id": run_id,
        "tag": args.tag,
        "started": now_utc(),
        "git_commit": git_commit(),
        "dataset": os.path.relpath(args.dataset),
        "dataset_sha256": file_sha256(args.dataset),
        "items": len(rows),
        "repeats": args.repeats,
        "model": None if args.offline else config.GROQ_MODEL,
        "temperature_override": config.LLM_TEMPERATURE_OVERRIDE or None,
        "prompt_hardening": config.PROMPT_HARDENING,
        "offline": args.offline,
        "prompt_sha256": text_sha256(prompts.LOGICAL_ERROR_PROMPT + prompts.STATIC_ANALYSIS_PROMPT
                                     + prompts.UNTRUSTED_CODE_NOTE),
        "tle_threshold_s": config.TLE_THRESHOLD_SECONDS,
        "sandbox_timeout_s": config.SANDBOX_TIMEOUT_SECONDS,
        "judge0_url": config.JUDGE0_BASE_URL,
        "env": environment_info(),
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{run_id}.meta.json").write_text(json.dumps(meta, indent=2) + "\n")

    def run_one(job):
        row, rep = job
        attempt = 0
        while True:
            start = time.monotonic()
            res = error_detector.detect_errors(row["code"], row["language"], record=False)
            latency = time.monotonic() - start
            llm_error = res.get("logical", {}).get("error")
            if args.offline or not llm_error or attempt >= args.retries:
                break
            attempt += 1
            time.sleep(min(60, 5 * 2 ** attempt))  # rate limits on the free tier clear in seconds to a minute
        return {
            "run_id": run_id,
            "item_id": row["id"],
            "repeat": rep,
            "language": row["language"],
            "task": row["task"],
            "gold": row["label"],
            "bug_line": row["bug_line"],
            "pred": primary_label(res),
            "flags": flags_from(res),
            "verified_by_execution": bool(res.get("verified_by_execution")),
            "logic_lines": logic_lines(res),
            "llm_error": None if args.offline else llm_error,
            "retries": attempt,
            "latency_s": round(latency, 3),
            "execution_message": (res.get("syntax", {}).get("message") or res.get("runtime", {}).get("message")
                                  or res.get("tle", {}).get("message") or "")[:300],
        }

    jobs = [(row, rep) for rep in range(args.repeats) for row in rows]
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        for rec in pool.map(run_one, jobs):
            append_jsonl(out_path, rec)
            done += 1
            mark = "ok " if rec["pred"] == rec["gold"] else "MISS"
            print(f"[{done}/{len(jobs)}] {mark} {rec['item_id']:36s} gold={rec['gold']:8s} pred={rec['pred']:8s}"
                  f" exec={'Y' if rec['verified_by_execution'] else 'N'} {rec['latency_s']:.1f}s", flush=True)

    meta["finished"] = now_utc()
    (RESULTS / f"{run_id}.meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"\nwrote {out_path}\nnext: python -m evals.report {out_path}")
    return out_path


if __name__ == "__main__":
    main()
