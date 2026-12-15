"""
Turns a run log into numbers you can defend.

    python -m evals.report evals/results/<run>.jsonl
    python -m evals.report evals/results/<new>.jsonl --compare evals/results/<old>.jsonl

Writes <run>.report.md and <run>.summary.json next to the log.

How items are counted:
- With --repeats > 1 each item is reduced to its majority prediction first, so
  every item counts once (repeats are not independent samples). The spread
  across repeats is reported separately as the flip rate.
- "Recall" for a bug type = share of items with that bug where the detector
  raised that flag. A crash that the LLM *also* calls a logic bug still counts
  as caught for "runtime".
- "False alarms" = share of correct programs where a flag was raised. This is
  what hurts a learner most: being told their working code is broken.
- Single-label view: the first flag in order syntax > runtime > tle > logic is
  the prediction; this gives the confusion matrix, accuracy, macro-F1 and kappa.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from evals import metrics as M
from evals.common import BUG_LABELS, LABELS, LANGUAGES, read_jsonl

EXEC_LABELS = ["syntax", "runtime", "tle"]


def pct(x):
    return f"{100 * x:.1f}%"


def ci_str(lo, hi):
    return f"[{100 * lo:.1f}, {100 * hi:.1f}]"


def collapse(records):
    """One row per item: majority prediction, all repeat predictions kept for flip rate."""
    by_item = defaultdict(list)
    for r in records:
        by_item[r["item_id"]].append(r)
    items = []
    for item_id, reps in sorted(by_item.items()):
        reps.sort(key=lambda r: r["repeat"])
        preds = [r["pred"] for r in reps]
        maj = M.majority(preds)
        rep = next(r for r in reps if r["pred"] == maj)   # a representative repeat with the majority answer
        flags = {k: M.majority([r["flags"][k] for r in reps]) for k in BUG_LABELS}
        items.append({
            "item_id": item_id, "language": rep["language"], "task": rep["task"],
            "gold": rep["gold"], "bug_line": rep["bug_line"], "pred": maj, "flags": flags,
            "all_preds": preds, "verified": all(r["verified_by_execution"] for r in reps),
            "logic_lines": rep["logic_lines"],
            "llm_error": any(r.get("llm_error") for r in reps),
            "latencies": [r["latency_s"] for r in reps],
        })
    return items


def summarize(items) -> dict:
    gold = [i["gold"] for i in items]
    pred = [i["pred"] for i in items]
    n = len(items)
    s = {"items": n}

    # bug-type recall (multi-label flags)
    s["recall"] = {}
    for c in BUG_LABELS:
        pos = [i for i in items if i["gold"] == c]
        hit = sum(1 for i in pos if i["flags"][c])
        lo, hi = M.wilson_interval(hit, len(pos))
        s["recall"][c] = {"n": len(pos), "hits": hit, "rate": M.safe_div(hit, len(pos)), "ci": [lo, hi]}

    # false alarms on correct programs
    clean = [i for i in items if i["gold"] == "clean"]
    s["false_alarm"] = {}
    for c in BUG_LABELS + ["any"]:
        hit = sum(1 for i in clean if (any(i["flags"].values()) if c == "any" else i["flags"][c]))
        lo, hi = M.wilson_interval(hit, len(clean))
        s["false_alarm"][c] = {"n": len(clean), "hits": hit, "rate": M.safe_div(hit, len(clean)), "ci": [lo, hi]}

    # single-label view
    idx = list(range(n))
    s["accuracy"] = M.accuracy(gold, pred)
    s["accuracy_ci"] = list(M.bootstrap_ci(n, lambda b: M.accuracy([gold[k] for k in b], [pred[k] for k in b])))
    s["macro_f1"] = M.macro_f1(gold, pred, LABELS)
    s["macro_f1_ci"] = list(M.bootstrap_ci(n, lambda b: M.macro_f1([gold[k] for k in b], [pred[k] for k in b], LABELS)))
    s["kappa"] = M.cohen_kappa(gold, pred, LABELS)
    s["per_class"] = M.per_class_prf(gold, pred, LABELS)
    s["confusion"] = M.confusion_matrix(gold, pred, LABELS).tolist()

    # binary: is there any bug?
    g_bug = [x != "clean" for x in gold]
    p_bug = [any(i["flags"].values()) for i in items]

    def bin_prf(b):
        tp = sum(1 for k in b if g_bug[k] and p_bug[k])
        fp = sum(1 for k in b if not g_bug[k] and p_bug[k])
        fn = sum(1 for k in b if g_bug[k] and not p_bug[k])
        return M.prf(tp, fp, fn)

    s["bug_detection"] = bin_prf(idx)
    s["bug_detection"]["f1_ci"] = list(M.bootstrap_ci(n, lambda b: bin_prf(b)["f1"]))

    # logic localisation: did the LLM point at the right line (+/- 1)?
    found = [i for i in items if i["gold"] == "logic" and i["flags"]["logic"]]
    with_line = [i for i in found if i["logic_lines"]]
    near = sum(1 for i in with_line if any(abs(l - i["bug_line"]) <= 1 for l in i["logic_lines"]))
    lo, hi = M.wilson_interval(near, len(found))
    s["logic_localisation"] = {"found": len(found), "with_line": len(with_line), "within_1_line": near,
                               "rate": M.safe_div(near, len(found)), "ci": [lo, hi]}

    # execution coverage, llm errors, stability, latency
    s["execution_coverage"] = M.safe_div(sum(1 for i in items if i["verified"]), n)
    s["llm_errors"] = sum(1 for i in items if i["llm_error"])
    s["flip_rate"] = M.flip_rate([i["all_preds"] for i in items])
    s["flip_rate_by_gold"] = {c: M.flip_rate([i["all_preds"] for i in items if i["gold"] == c]) for c in LABELS}
    lat = [x for i in items for x in i["latencies"]]
    s["latency_s"] = {"p50": M.percentile(lat, 50), "p95": M.percentile(lat, 95)}

    s["by_language"] = {}
    for lang in LANGUAGES:
        sub = [i for i in items if i["language"] == lang]
        if not sub:
            continue
        lg = [i for i in sub if i["gold"] == "logic"]
        s["by_language"][lang] = {
            "n": len(sub),
            "accuracy": M.accuracy([i["gold"] for i in sub], [i["pred"] for i in sub]),
            "logic_recall": M.safe_div(sum(1 for i in lg if i["flags"]["logic"]), len(lg)),
            "execution_coverage": M.safe_div(sum(1 for i in sub if i["verified"]), len(sub)),
        }
    return s


def compare(items_a, items_b) -> dict:
    a = {i["item_id"]: i for i in items_a}
    b = {i["item_id"]: i for i in items_b}
    common = sorted(set(a) & set(b))
    ca = [a[k]["pred"] == a[k]["gold"] for k in common]
    cb = [b[k]["pred"] == b[k]["gold"] for k in common]
    n = len(common)
    diff = lambda idx: M.safe_div(sum(cb[k] for k in idx) - sum(ca[k] for k in idx), len(idx))
    out = {"items": n, "accuracy_a": M.safe_div(sum(ca), n), "accuracy_b": M.safe_div(sum(cb), n),
           "delta": diff(range(n)), "delta_ci": list(M.bootstrap_ci(n, diff)),
           "mcnemar": M.mcnemar_exact(ca, cb)}
    out["fixed"] = [k for k, x, y in zip(common, ca, cb) if not x and y]
    out["broken"] = [k for k, x, y in zip(common, ca, cb) if x and not y]
    return out


def to_markdown(s, meta, items, cmp=None) -> str:
    L = []
    L.append(f"# Error-detector eval: {meta.get('run_id', '?')}\n")
    L.append(f"- model: `{meta.get('model')}`  |  temperature override: `{meta.get('temperature_override')}`"
             f"  |  prompt hardening: `{meta.get('prompt_hardening')}`  |  offline: `{meta.get('offline')}`")
    L.append(f"- dataset: `{meta.get('dataset')}` (sha256 `{str(meta.get('dataset_sha256'))[:12]}`)  |  "
             f"git: `{meta.get('git_commit')}`  |  repeats: {meta.get('repeats')}")
    L.append(f"- items: {s['items']}  |  verified by real execution: {pct(s['execution_coverage'])}"
             f"  |  items with LLM errors: {s['llm_errors']}\n")
    if meta.get("offline"):
        L.append("> Offline run: the LLM was switched off, so only the execution layer (syntax, runtime, TLE) "
                 "is being measured. Logic rows and anything that depends on them say nothing about the model.\n")

    L.append("## Bugs caught, by type (95% Wilson CI)\n")
    L.append("| bug type | layer | n | caught | recall | 95% CI |")
    L.append("|---|---|---|---|---|---|")
    for c in BUG_LABELS:
        r = s["recall"][c]
        layer = "LLM" if c == "logic" else "execution"
        L.append(f"| {c} | {layer} | {r['n']} | {r['hits']} | {pct(r['rate'])} | {ci_str(*r['ci'])} |")

    L.append("\n## False alarms on correct programs\n")
    L.append("| flag raised | clean programs | flagged | rate | 95% CI |")
    L.append("|---|---|---|---|---|")
    for c in BUG_LABELS + ["any"]:
        r = s["false_alarm"][c]
        L.append(f"| {c} | {r['n']} | {r['hits']} | {pct(r['rate'])} | {ci_str(*r['ci'])} |")

    bd = s["bug_detection"]
    L.append("\n## Overall\n")
    L.append(f"- bug vs no bug: precision {pct(bd['precision'])}, recall {pct(bd['recall'])}, "
             f"F1 {pct(bd['f1'])} (95% bootstrap CI {ci_str(*bd['f1_ci'])})")
    L.append(f"- exact bug type: accuracy {pct(s['accuracy'])} {ci_str(*s['accuracy_ci'])}, "
             f"macro-F1 {pct(s['macro_f1'])} {ci_str(*s['macro_f1_ci'])}, Cohen's kappa vs gold {s['kappa']:.3f}")
    loc = s["logic_localisation"]
    L.append(f"- logic bugs found: {loc['found']}; pointed within 1 line of the real bug: {loc['within_1_line']} "
             f"({pct(loc['rate'])}, CI {ci_str(*loc['ci'])}); gave no line at all: {loc['found'] - loc['with_line']}")
    L.append(f"- latency per item: p50 {s['latency_s']['p50']:.1f}s, p95 {s['latency_s']['p95']:.1f}s")
    if meta.get("repeats", 1) > 1:
        L.append(f"- flip rate across {meta['repeats']} repeats: {pct(s['flip_rate'])} "
                 + "(" + ", ".join(f"{c} {pct(v)}" for c, v in s["flip_rate_by_gold"].items()) + ")")

    L.append("\n## Confusion matrix (rows = gold, columns = prediction)\n")
    L.append("| gold \\ pred | " + " | ".join(LABELS) + " |")
    L.append("|---|" + "---|" * len(LABELS))
    for lab, row in zip(LABELS, s["confusion"]):
        L.append(f"| **{lab}** | " + " | ".join(str(x) for x in row) + " |")

    L.append("\n## Per class (single-label view)\n")
    L.append("| class | precision | recall | F1 |")
    L.append("|---|---|---|---|")
    for c in LABELS:
        p = s["per_class"][c]
        L.append(f"| {c} | {pct(p['precision'])} | {pct(p['recall'])} | {pct(p['f1'])} |")

    L.append("\n## By language\n")
    L.append("| language | n | accuracy | logic recall | real execution |")
    L.append("|---|---|---|---|---|")
    for lang, v in s["by_language"].items():
        L.append(f"| {lang} | {v['n']} | {pct(v['accuracy'])} | {pct(v['logic_recall'])} | {pct(v['execution_coverage'])} |")

    if cmp:
        m = cmp["mcnemar"]
        L.append("\n## Compared with the baseline run\n")
        L.append(f"- shared items: {cmp['items']}; accuracy {pct(cmp['accuracy_a'])} -> {pct(cmp['accuracy_b'])} "
                 f"(change {100 * cmp['delta']:+.1f} pts, 95% CI {100 * cmp['delta_ci'][0]:+.1f} to {100 * cmp['delta_ci'][1]:+.1f})")
        L.append(f"- McNemar exact: fixed {m['b01']}, broke {m['b10']}, p = {m['p_value']:.4f}"
                 + ("  -> difference is significant at 0.05" if m["p_value"] < 0.05 else "  -> not significant at 0.05"))
        if cmp["fixed"]:
            L.append(f"- fixed: {', '.join(cmp['fixed'][:15])}")
        if cmp["broken"]:
            L.append(f"- broke: {', '.join(cmp['broken'][:15])}")

    misses = [i for i in items if i["pred"] != i["gold"]]
    L.append(f"\n## Misses ({len(misses)})\n")
    for i in misses[:40]:
        L.append(f"- `{i['item_id']}` gold **{i['gold']}**, predicted **{i['pred']}**")
    if len(misses) > 40:
        L.append(f"- ... and {len(misses) - 40} more in the JSONL")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--compare", help="baseline run JSONL to test against")
    args = ap.parse_args(argv)

    run = Path(args.run)
    meta_path = run.with_suffix("").with_suffix(".meta.json") if run.suffix == ".jsonl" else None
    meta = json.loads(meta_path.read_text()) if meta_path and meta_path.exists() else {}
    items = collapse(read_jsonl(run))
    s = summarize(items)
    cmp = compare(collapse(read_jsonl(args.compare)), items) if args.compare else None
    if cmp:
        s["compare"] = {k: v for k, v in cmp.items() if k not in ("fixed", "broken")}

    md = to_markdown(s, meta, items, cmp)
    base = run.with_suffix("")
    Path(f"{base}.report.md").write_text(md)
    Path(f"{base}.summary.json").write_text(json.dumps(s, indent=2) + "\n")
    print(md)
    print(f"wrote {base}.report.md and {base}.summary.json")


if __name__ == "__main__":
    main()
