"""
CodeMentor PRO - Main Gradio App
"""
import os
import difflib
import inspect
import tempfile

import gradio as gr

from config import SUPPORTED_LANGUAGES, EXPLANATION_LEVELS
from llm import call_groq_chat, call_groq_vision_ocr, LLMNotConfiguredError
from agent import (
    generate_breakdown, generate_plan, cleanup_code,
    suggest_optimal_solution, search_documentation, find_resources,
    extract_code_topic,
)
from error_detector import detect_errors
from sandbox import benchmark_two_versions, verify_fix_equivalence, execute_code
from store import (
    get_progress_snapshot, get_dashboard_extras, find_similar_submissions,
    export_progress_csv, REVISION_TABLE_HEADERS,
)
from metrics import metrics_markdown
from practice import generate_practice_challenge, challenge_markdown, FOCUS_AREAS, DIFFICULTIES
from prompts import FOLLOWUP_SYSTEM_PROMPT_TEMPLATE


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _validate_inputs(code: str) -> bool:
    if not code or not code.strip():
        gr.Warning("Please paste a code snippet before running an analysis.")
        return False
    return True

def _greeting_message(language=None, level=None):
    if language and level:
        text = (
            f"Got it! I've analyzed your **{language}** code at **{level}** level. "
            "Ask me anything about it — bugs, alternate approaches, or just \"explain line 5 again\"."
        )
    else:
        text = (
            "👋 Hi, I'm CodeMentor! Head over to the **Analyze Code** tab first and run an analysis — "
            "once that's done, come back here and I'll remember the context for follow-up questions."
        )
    return [{"role": "assistant", "content": text}]


def _safe_call(label, fn, *args, **kwargs):
    """Runs fn and never lets an exception escape to the UI as a raw traceback."""
    try:
        return fn(*args, **kwargs), None
    except LLMNotConfiguredError as e:
        return None, f"{label} unavailable — {e}"
    except Exception as e:
        return None, f"{label} failed — {e}"
    
def _citation_cards_html(citations: list) -> str:
    if not citations:
        return "<p class='cm-muted'>No citations found.</p>"
    cards = []
    for i, c in enumerate(citations, start=1):
        thumb = (
            f"<img class='cm-cite-thumb' src='{c['thumbnail']}' alt=''/>"
            if c.get("thumbnail") else
            "<div class='cm-cite-thumb cm-cite-thumb--empty'>🔗</div>"
        )
        cards.append(f"""
        <div class='cm-cite'>
          <div class='cm-cite-num'>{i:02d}</div>
          {thumb}
          <div class='cm-cite-body'>
            <a href='{c['url']}' target='_blank' rel='noopener'>{c['title']}</a>
            <div class='cm-cite-snippet'>{c.get('snippet','')}</div>
          </div>
        </div>""")
    return "<div class='cm-cite-list'>" + "".join(cards) + "</div>"


def build_session_report(code, language, level, breakdown_md, analogy_md,
                          errors_md, cleanup_md, optimal_md, docs_md, resources_md) -> str:
    report = (
        "# CodeMentor PRO — Session Report\n\n"
        f"**Language:** {language}  |  **Explanation level:** {level}\n\n"
        "## Original Code\n"
        f"```{language}\n{code}\n```\n\n"
        "## Explanation\n"
        f"{breakdown_md}\n\n"
        "## Analogy\n"
        f"{analogy_md}\n\n"
        "## Errors & Weakness Review\n"
        f"{errors_md}\n\n"
        "## Cleanup\n"
        f"{cleanup_md}\n\n"
        "## Optimal Solution\n"
        f"{optimal_md}\n\n"
        "## Documentation Findings\n"
        f"{docs_md}\n\n"
        "## Further Resources\n"
        f"{resources_md}\n"
    )
    tmp_dir = tempfile.mkdtemp(prefix="codementor_report_")
    path = os.path.join(tmp_dir, "codementor_session_report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(report)
    return path


# ---------------------------------------------------------------------------
# Tab 1 callbacks — Analyze Code
# ---------------------------------------------------------------------------

def on_generate_plan(code, language):
    if not _validate_inputs(code):
        return gr.update(value="", visible=False), gr.update(visible=False)

    plan, err = _safe_call("Plan generation", generate_plan, code, language)
    if err:
        gr.Warning(err)
        return gr.update(value="", visible=False), gr.update(visible=False)

    steps = (plan or {}).get("steps", [])
    plan_md = "**Here's what I'll run:**\n\n" + "\n".join(f"- {s}" for s in steps)
    if (plan or {}).get("estimated_focus"):
        plan_md += f"\n\n*Focus: {plan['estimated_focus']}*"

    return gr.update(value=plan_md, visible=True), gr.update(visible=True)

def on_extract_from_image(image_path):
    if not image_path:
        gr.Warning("Please upload an image first.")
        return gr.update()
    extracted, err = _safe_call("Vision OCR", call_groq_vision_ocr, image_path)
    if err:
        gr.Warning(err)
        return gr.update()
    if not extracted:
        gr.Warning("Couldn't extract any code from that image — try a clearer photo.")
        return gr.update()
    gr.Info("Code extracted — please review it before running analysis, OCR can misread characters.")
    return gr.update(value=extracted)


def on_cancel_plan():
    return gr.update(value="", visible=False), gr.update(visible=False)


def on_approve_run(code, language, level, progress=gr.Progress()):
    empty_return = ("", "", "", "", "", "", "", None, gr.update(visible=False), gr.update(visible=False))
    if not _validate_inputs(code):
        return empty_return

    # --- Explanation & breakdown ---
    progress(0.1, desc="Explaining code...")
    breakdown_result, err = _safe_call("Explanation", generate_breakdown, code, language, level)
    if err:
        gr.Warning(err)
    breakdown_items = (breakdown_result or {}).get("breakdown", [])
    breakdown_md = "\n\n".join(
        f"**{item.get('line_or_block', '')}** — {item.get('explanation', '')}" for item in breakdown_items
    ) or "_No breakdown available._"
    analogy_md = (breakdown_result or {}).get("analogy") or "_No analogy returned._"
    bugs = (breakdown_result or {}).get("bugs", [])

    # --- Multi-type error detection & weakness review ---
    progress(0.3, desc="Detecting errors & weaknesses...")
    err_result, err = _safe_call("Error detection", detect_errors, code, language)
    if err:
        gr.Warning(err)

    content_lines = []
    if err_result:
        if err_result["syntax"]["found"]:
            content_lines.append(f"🔴 **Syntax error**: {err_result['syntax']['message']}")
        if err_result["runtime"]["found"]:
            content_lines.append(f"🔴 **Runtime error**: {err_result['runtime']['message']}")
        if err_result["tle"]["found"]:
            content_lines.append(f"🟠 **TLE**: {err_result['tle']['message']}")
        for issue in err_result["logical"]["issues"]:
            where = f" (line {issue['line']})" if issue.get("line") else ""  # the prompt now asks for a line number
            content_lines.append(
                f"🟡 **Logical issue**{where}: {issue.get('description', '')}\n   ↳ Fix: {issue.get('suggested_fix', '')}"
            )
        for bug in bugs:
            content_lines.append(f"🟡 {bug.get('description', '')}\n   ↳ Fix: {bug.get('concrete_fix', '')}")
        if not content_lines:
            content_lines.append("✅ No errors detected.")
        if err_result.get("weakness_note"):
            content_lines.append(f"\n📊 **Weakness note**: {err_result['weakness_note']}")
        if not err_result.get("verified_by_execution"):
            content_lines.append("\n_Note: this language is checked via LLM static estimate, not sandboxed execution._")
    elif err:
        content_lines.append(f"⚠️ {err}")
    else:
        content_lines.append("No error data available.")
    errors_md = "\n\n".join(content_lines)

    # --- Cleanup pass ---
    progress(0.5, desc="Cleaning up code...")
    clean_res, err = _safe_call("Cleanup", cleanup_code, code, language)
    if err:
        gr.Warning(err)
    clean_res = clean_res or {}
    cleaned_code = clean_res.get("cleaned_code", "") or ""

    cleanup_lines = []
    if clean_res.get("needs_cleanup") and cleaned_code.strip():
        diff = difflib.unified_diff(
            code.splitlines(), cleaned_code.splitlines(),
            fromfile="original", tofile="cleaned", lineterm="",
        )
        diff_text = "\n".join(diff)
        cleanup_lines.append(f"```diff\n{diff_text}\n```" if diff_text else "No line-level differences.")

        changes = clean_res.get("changes_made", [])
        if changes:
            cleanup_lines.append("**Changes made:**\n" + "\n".join(f"- {c}" for c in changes))

        if language == "python":
            equivalence, eq_err = _safe_call("Fix verification", verify_fix_equivalence, code, cleaned_code)
            if eq_err:
                cleanup_lines.append(f"⚠️ Could not verify equivalence — {eq_err}")
            elif equivalence:
                if equivalence["outputs_match"]:
                    cleanup_lines.append("✅ **Verified by execution**: cleaned code produces identical output to the original.")
                else:
                    cleanup_lines.append(
                        "⚠️ **Could not confirm equivalence** — outputs differ. Please review the cleaned version before trusting it."
                    )
    elif err:
        cleanup_lines.append(f"⚠️ {err}")
    else:
        cleanup_lines.append("Code already looks clean — no restructuring needed.")
    cleanup_md = "\n\n".join(cleanup_lines)

    # --- Optimal solution pass ---
    progress(0.7, desc="Checking for a better approach...")
    opt_res, err = _safe_call("Optimization", suggest_optimal_solution, code, language)
    if err:
        gr.Warning(err)
    opt_res = opt_res or {}

    optimal_lines = []
    cur = opt_res.get("current_complexity", {}) or {}
    structures = opt_res.get("data_structures_used", []) or []
    pattern = opt_res.get("algorithm_pattern", "")

    if opt_res:
        optimal_lines.append(f"**Time complexity:** {cur.get('time', '?')}  |  **Space complexity:** {cur.get('space', '?')}")
        if structures:
            optimal_lines.append(f"**Data structures used:** {', '.join(structures)}")
        if pattern:
            optimal_lines.append(f"**Pattern:** {pattern}")

        if opt_res.get("has_better_approach"):
            sug = opt_res.get("suggested_complexity", {}) or {}
            optimal_lines.append(f"**Suggested complexity:** time {sug.get('time', '?')}, space {sug.get('space', '?')}")
            if opt_res.get("explanation"):
                optimal_lines.append(f"**Why it's better:** {opt_res['explanation']}")
            suggested_code = opt_res.get("suggested_code", "") or ""
            if suggested_code.strip():
                optimal_lines.append(f"```{language}\n{suggested_code}\n```")
                if language == "python":
                    bench, bench_err = _safe_call("Benchmark", benchmark_two_versions, code, suggested_code)
                    if bench_err:
                        optimal_lines.append(f"⚠️ Could not measure runtime — {bench_err}")
                    elif bench:
                        optimal_lines.append(
                            f"**Measured runtime** — original: {bench['original_runtime']}s "
                            f"({'ok' if bench['original_ok'] else 'failed/TLE'}), "
                            f"suggested: {bench['optimized_runtime']}s "
                            f"({'ok' if bench['optimized_ok'] else 'failed/TLE'})"
                        )
                        if bench.get("speedup"):
                            optimal_lines.append(f"🚀 Speedup: {bench['speedup']}x")
        else:
            optimal_lines.append(f"**Why this is already optimal:** {opt_res.get('explanation', 'No further improvement possible.')}")
    elif err:
        optimal_lines.append(f"⚠️ {err}")
    else:
        optimal_lines.append("Optimization analysis unavailable.")
    optimal_md = "\n\n".join(optimal_lines)


    # --- Documentation search ---
    progress(0.85, desc="Searching documentation...")
    doc_findings, err = _safe_call("Documentation search", search_documentation, code)
    if err:
        docs_html = f"<p>⚠️ {err}</p>"
    elif doc_findings:
        blocks = []
        for d in doc_findings:
            blocks.append(f"<h4>{d['library']}</h4><p>{d['summary']}</p>")
            blocks.append(_citation_cards_html(d.get("citations", [])))
        docs_html = "".join(blocks)
    else:
        docs_html = "<p>No unfamiliar libraries detected — nothing to look up.</p>"

    # --- Resource finder (topic-based, not just language-based) ---
    progress(0.9, desc="Identifying core topic...")
    topic, err = _safe_call("Topic extraction", extract_code_topic, code, language)
    topic = topic or f"{language} programming"

    progress(0.95, desc=f"Finding resources on {topic}...")
    resources, err = _safe_call("Resource search", find_resources, language, topic)
    if err:
        resources_html = f"<p>⚠️ {err}</p>"
    elif resources and resources.get("ok"):
        topic_header = (
            f"<p style='opacity:0.75;font-size:13px;margin-bottom:8px;'>"
            f"📌 Topic identified: <strong>{topic}</strong></p>"
        )
        resources_html = topic_header + _citation_cards_html(resources.get("citations", []))
    else:
        resources_html = f"<p>No resources found for <strong>{topic}</strong> this time — try again in a moment.</p>"


    # --- Downloadable report ---
    report_path = None
    try:
        report_path = build_session_report(
            code, language, level, breakdown_md, analogy_md,
            errors_md, cleanup_md, optimal_md, docs_html, resources_html,
        )
    except Exception as e:
        gr.Warning(f"Could not build downloadable report: {e}")

    progress(1.0, desc="Done!")
    return (
        breakdown_md, analogy_md, errors_md, cleanup_md, optimal_md,
        docs_html, resources_html, report_path,
        gr.update(visible=False), gr.update(visible=False),
    )
    

# ---------------------------------------------------------------------------
# Tab 2 callbacks — Chat / Follow-up
# ---------------------------------------------------------------------------

def on_chat_send(message, chat_history, last_code, last_language, last_level):
    chat_history = chat_history or []
    if not message or not message.strip():
        return chat_history, ""
    if not last_code:
        gr.Warning("Analyze a code snippet in the 'Analyze Code' tab first so I have context for follow-ups.")
        chat_history = chat_history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": "⚠️ I don't have any code to discuss yet — please run an analysis in the **Analyze Code** tab first."},
        ]
        return chat_history, ""

    system_prompt = FOLLOWUP_SYSTEM_PROMPT_TEMPLATE.format(
        level=last_level or "Intermediate",
        language=last_language or "python",
        code=last_code,
    )
    api_history = chat_history

    try:
        reply = call_groq_chat(system_prompt, api_history, message)
    except LLMNotConfiguredError as e:
        reply = f"⚠️ {e}"
    except Exception as e:
        reply = f"⚠️ Something went wrong answering that: {e}"

    chat_history = chat_history + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": reply},
    ]
    return chat_history, ""
# ---------------------------------------------------------------------------
# Tab 3 callbacks — My Progress
# ---------------------------------------------------------------------------

def on_refresh_progress():
    try:
        return _themed_progress(get_progress_snapshot())
    except Exception as e:
        gr.Warning(f"Could not refresh progress: {e}")
        return gr.update(), gr.update(), gr.update()

# ---------------------------------------------------------------------------
# New features — Run & test, similar past code, code metrics, dashboard, practice
# ---------------------------------------------------------------------------

_MAX_OUTPUT_CHARS = 4000


def _clip(text: str) -> str:
    text = text or ""
    return text if len(text) <= _MAX_OUTPUT_CHARS else text[:_MAX_OUTPUT_CHARS] + "\n… (output truncated)"


def _normalize_output(text: str) -> list:
    return [ln.rstrip() for ln in (text or "").strip().splitlines()]


def on_run_code(code, language, stdin_text, expected_output):
    """Runs the code once with the user's own input. Does NOT record a submission."""
    if not _validate_inputs(code):
        return gr.update()
    res, err = _safe_call("Run", execute_code, code, language, stdin_text or "")
    if err:
        return f"⚠️ {err}"
    if res.engine_failure:
        return f"⚠️ Couldn't run {language} code right now — {res.error_message}"

    from config import PYTHON_EXECUTION_ENGINE
    engine = "local sandbox" if language == "python" and PYTHON_EXECUTION_ENGINE != "judge0" else "Judge0"
    status = {
        None: "✅ **Ran successfully**",
        "syntax": "🔴 **Syntax error**",
        "runtime": "🔴 **Runtime error**",
        "tle": "🟠 **Time limit exceeded**",
    }.get(res.error_type, f"⚠️ **{res.error_type}**")
    lines = [f"{status} · {res.runtime_seconds:.3f}s · {engine}"]
    if res.error_message:
        lines.append(f"`{res.error_message}`")
    lines.append("**stdout**\n```text\n" + (_clip(res.stdout) or "(no output)") + "\n```")
    if (res.stderr or "").strip():
        lines.append("**stderr**\n```text\n" + _clip(res.stderr) + "\n```")

    if expected_output and expected_output.strip():
        got, want = _normalize_output(res.stdout), _normalize_output(expected_output)
        if got == want:
            lines.append("✅ **Output matches the expected output.**")
        else:
            diff = "\n".join(difflib.unified_diff(want, got, fromfile="expected", tofile="your output", lineterm=""))
            lines.append("❌ **Output differs from the expected output** (trailing spaces ignored):\n```diff\n"
                         + _clip(diff) + "\n```")
    return "\n\n".join(lines)


def _memory_markdown(code, language):
    hits, err = _safe_call("Similar-code search", find_similar_submissions, code, language, 3)
    if err:
        return f"⚠️ {err}"
    if not hits:
        return (f"🧠 No earlier **{language}** submissions to compare with yet. Every analysis is saved, "
                "so next time similar code will show up here with the mistakes it had.")
    strong = [h for h in hits if h["similarity"] >= 80]
    out = [f"🧠 **{len(hits)} similar past submission{'s' if len(hits) != 1 else ''}** in {language} "
           f"(semantic search over your history)."]
    flagged = [f for h in strong for f in h["flags"]]
    if flagged:
        common = max(set(flagged), key=flagged.count)
        out.append(f"> ⚠️ Code very similar to this had **{common}** issues before — double-check that area.")
    elif strong:
        out.append("> ✅ Very similar code you wrote before was clean.")
    for i, h in enumerate(hits, start=1):
        badge = ", ".join(h["flags"]) if h["flags"] else "clean"
        snippet = "\n".join(h["code"].splitlines()[:12])
        more = "\n…" if len(h["code"].splitlines()) > 12 else ""
        out.append(f"**{i}. {h['similarity']:.0f}% similar** · {h['date']} · {badge}\n"
                   f"```{language}\n{snippet}{more}\n```")
    return "\n\n".join(out)


def on_post_analysis(code, language):
    """Runs after an analysis finishes: similar past code + static metrics."""
    if not code or not code.strip():
        return gr.update(), gr.update()
    return _memory_markdown(code, language), metrics_markdown(code, language)


def on_measure_now(code, language):
    if not _validate_inputs(code):
        return gr.update()
    return metrics_markdown(code, language)


def _kpi_html(k: dict) -> str:
    verified = "—" if k["verified_pct"] is None else f"{k['verified_pct']:.0f}%"
    tiles = [
        ("Submissions", str(k["total"]), f"{k['active_days']} active day{'s' if k['active_days'] != 1 else ''}"),
        ("Clean rate", f"{k['clean_pct']:.0f}%", "no error of any type"),
        ("Verified", verified, "checked by real execution"),
        ("Streak", f"{k['streak']} day{'s' if k['streak'] != 1 else ''}", "consecutive days practising"),
        ("Top language", k["top_language"], "most submissions"),
        ("Weakest area", k["weakest"], "most frequent error type"),
    ]
    cells = "".join(f"<div class='cm-kpi'><div class='l'>{l}</div><div class='v'>{v}</div><div class='s'>{s}</div></div>"
                    for l, v, s in tiles)
    return f"<div class='cm-kpis'>{cells}</div>"


def _recent_html(rows: list) -> str:
    if not rows:
        return "<p class='cm-muted'>No submissions yet — your latest analyses will be listed here.</p>"
    items = []
    for r in rows:
        flags = "".join(f"<span class='cm-badge cm-badge--warn'>{f}</span>" for f in r["flags"]) or \
            "<span class='cm-badge cm-badge--ok'>clean</span>"
        check = {1: "<span class='cm-badge'>verified</span>", 0: "<span class='cm-badge'>estimate</span>"}.get(r["verified"], "")
        preview = (r["preview"] or "(empty)").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        items.append(f"<div class='cm-recent'><div class='t'>{r['ts']}</div><div class='lang'>{r['language']}</div>"
                     f"<div class='code'>{preview}</div><div class='b'>{flags}{check}</div></div>")
    return "<div class='cm-recent-list'>" + "".join(items) + "</div>"


def on_refresh_dashboard():
    try:
        kpis, trend, recent = get_dashboard_extras()
        return _kpi_html(kpis), trend, _recent_html(recent)
    except Exception as e:
        gr.Warning(f"Could not refresh dashboard: {e}")
        return gr.update(), gr.update(), gr.update()


def on_export_progress():
    path, err = _safe_call("Export", export_progress_csv)
    if err:
        gr.Warning(err)
        return gr.update(visible=False)
    return gr.update(value=path, visible=True)


def on_generate_practice(language, focus, difficulty):
    weak = focus
    if focus == FOCUS_AREAS[0]:
        try:
            weak = get_dashboard_extras()[0]["weakest"]
        except Exception:
            weak = "—"
        if weak in ("—", None, ""):
            weak = "General problem solving"
    ch, err = _safe_call("Practice generator", generate_practice_challenge, language, weak, difficulty)
    if err:
        gr.Warning(err)
        return f"⚠️ {err}", "", gr.update(visible=False)
    return challenge_markdown(ch, language, weak, difficulty), ch.get("starter_code", ""), \
        gr.update(visible=bool(ch.get("starter_code")))


def on_load_starter(starter_code, language):
    if not starter_code:
        gr.Warning("Generate a challenge first.")
        return gr.update(), gr.update(), gr.update()
    gr.Info("Starter code loaded into the editor.")
    return gr.update(value=starter_code), gr.update(value=language), gr.update(selected="analyze")


# ---------------------------------------------------------------------------
# UI — theme & styles
# ---------------------------------------------------------------------------
# Only presentation lives below. Every component, callback and event wiring is
# the same as before; the redesign changes layout, theme and CSS.

THEME = gr.themes.Base(
    primary_hue=gr.themes.colors.emerald,
    secondary_hue=gr.themes.colors.amber,
    neutral_hue=gr.themes.colors.zinc,
    font=[gr.themes.GoogleFont("IBM Plex Sans"), "ui-sans-serif", "system-ui", "sans-serif"],
    font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "SFMono-Regular", "monospace"],
    radius_size=gr.themes.sizes.radius_md,
).set(
    body_background_fill="#f3f4f1",
    body_background_fill_dark="#0b0d10",
    body_text_color="#16181d",
    body_text_color_dark="#e6e8eb",
    body_text_color_subdued="#5d6470",
    body_text_color_subdued_dark="#8b93a1",
    background_fill_primary="#ffffff",
    background_fill_primary_dark="#13161b",
    background_fill_secondary="#f7f8f5",
    background_fill_secondary_dark="#181c22",
    block_background_fill="#ffffff",
    block_background_fill_dark="#13161b",
    block_border_color="#e2e4de",
    block_border_color_dark="#242931",
    border_color_primary="#e2e4de",
    border_color_primary_dark="#242931",
    block_radius="12px",
    block_shadow="none",
    block_shadow_dark="none",
    block_label_text_color="#5d6470",
    block_label_text_color_dark="#8b93a1",
    block_title_text_weight="600",
    input_background_fill="#fbfbf9",
    input_background_fill_dark="#0f1216",
    input_border_color="#dcdfd8",
    input_border_color_dark="#2a3038",
    input_border_color_focus="#10b981",
    input_border_color_focus_dark="#34d399",
    button_primary_background_fill="#0f9d6e",
    button_primary_background_fill_hover="#0c855d",
    button_primary_background_fill_dark="#10b981",
    button_primary_background_fill_hover_dark="#34d399",
    button_primary_text_color="#ffffff",
    button_primary_text_color_dark="#06110c",
    button_secondary_background_fill="#ffffff",
    button_secondary_background_fill_dark="#1a1e24",
    button_secondary_border_color="#d6d9d2",
    button_secondary_border_color_dark="#2d333c",
    button_large_radius="10px",
    button_medium_radius="10px",
    code_background_fill="#f1f2ee",
    code_background_fill_dark="#0f1216",
    table_even_background_fill="#fafbf8",
    table_even_background_fill_dark="#161a1f",
    table_odd_background_fill="#ffffff",
    table_odd_background_fill_dark="#13161b",
)

CUSTOM_CSS = """
:root {
  --cm-ink: #16181d; --cm-muted: #5d6470; --cm-line: #e2e4de; --cm-card: #ffffff; --cm-card-2: #f7f8f5;
  --cm-green: #0f9d6e; --cm-green-soft: rgba(15,157,110,.10); --cm-amber: #c27c0e; --cm-amber-soft: rgba(217,138,4,.12);
  --cm-red: #d64545; --cm-term: #101317; --cm-term-ink: #d7dbe0;
}
.dark {
  --cm-ink: #e6e8eb; --cm-muted: #8b93a1; --cm-line: #242931; --cm-card: #13161b; --cm-card-2: #181c22;
  --cm-green: #34d399; --cm-green-soft: rgba(52,211,153,.10); --cm-amber: #f5b041; --cm-amber-soft: rgba(245,176,65,.10);
  --cm-red: #f87171; --cm-term: #090b0e; --cm-term-ink: #c9ced6;
}
.gradio-container { max-width: 1280px !important; margin: 0 auto !important; }
.cm-muted { color: var(--cm-muted); }
.cm-mono { font-family: var(--font-mono); }

/* ---------- Hero ---------- */
.cm-hero { display: grid; grid-template-columns: 1.25fr 1fr; gap: 28px; align-items: center;
  padding: 28px 30px; border: 1px solid var(--cm-line); border-radius: 16px; background: var(--cm-card);
  position: relative; overflow: hidden; }
.cm-hero::before { content: ""; position: absolute; inset: 0; pointer-events: none; opacity: .5;
  background-image: linear-gradient(var(--cm-line) 1px, transparent 1px), linear-gradient(90deg, var(--cm-line) 1px, transparent 1px);
  background-size: 28px 28px; mask-image: linear-gradient(90deg, transparent 0%, #000 60%, #000 100%);
  -webkit-mask-image: linear-gradient(90deg, transparent 0%, #000 60%, #000 100%); }
.cm-hero > * { position: relative; }
.cm-prompt { font-family: var(--font-mono); font-size: 12.5px; color: var(--cm-green); letter-spacing: .02em; }
.cm-prompt b { color: var(--cm-muted); font-weight: 400; }
.cm-title { font-size: 40px; line-height: 1.05; font-weight: 700; letter-spacing: -0.02em; margin: 8px 0 10px; color: var(--cm-ink); }
.cm-title span { color: var(--cm-green); }
.cm-sub { font-size: 15.5px; color: var(--cm-muted); max-width: 520px; line-height: 1.55; margin: 0; }
.cm-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 18px; }
.cm-chip { font-size: 12.5px; padding: 5px 10px; border-radius: 999px; border: 1px solid var(--cm-line);
  background: var(--cm-card-2); color: var(--cm-ink); display: inline-flex; gap: 6px; align-items: center; }
.cm-chip i { width: 7px; height: 7px; border-radius: 50%; background: var(--cm-green); display: inline-block; }
.cm-chip--amber i { background: var(--cm-amber); }
.cm-term { background: var(--cm-term); border-radius: 12px; border: 1px solid #1f242b; font-family: var(--font-mono);
  font-size: 12.5px; color: var(--cm-term-ink); box-shadow: 0 18px 40px -24px rgba(0,0,0,.6); }
.cm-term-bar { display: flex; gap: 6px; padding: 10px 12px; border-bottom: 1px solid #1f242b; align-items: center; }
.cm-term-bar span { width: 9px; height: 9px; border-radius: 50%; background: #2b3138; }
.cm-term-bar em { margin-left: 8px; font-style: normal; color: #6b7480; font-size: 11.5px; }
.cm-term-body { padding: 12px 14px 14px; line-height: 1.75; white-space: nowrap; overflow: hidden; }
.cm-term-body, .cm-term-body div { color: var(--cm-term-ink) !important; }
.cm-term-body .cm-ok { color: #34d399 !important; } .cm-term-body .cm-warn { color: #f5b041 !important; }
.cm-term-body .cm-dim { color: #6b7480 !important; } .cm-term-body .cm-err { color: #f87171 !important; }
.cm-ok { color: #34d399; } .cm-warn { color: #f5b041; } .cm-dim { color: #6b7480; } .cm-err { color: #f87171; }
.cm-caret { display: inline-block; width: 7px; height: 14px; background: #34d399; vertical-align: -2px; animation: cm-blink 1.1s steps(1) infinite; }
@keyframes cm-blink { 50% { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .cm-caret { animation: none; } }
@media (max-width: 860px) { .cm-hero { grid-template-columns: 1fr; } .cm-title { font-size: 32px; } }

/* ---------- Section labels & cards ---------- */
.cm-section { display: flex; align-items: baseline; gap: 10px; margin: 18px 2px 2px; }
.cm-section .n { font-family: var(--font-mono); font-size: 12px; color: var(--cm-green); }
.cm-section .t { font-size: 17px; font-weight: 600; color: var(--cm-ink); }
.cm-section .d { font-size: 13px; color: var(--cm-muted); }
.cm-card { border: 1px solid var(--cm-line) !important; border-radius: 14px !important; background: var(--cm-card) !important;
  padding: 14px !important; gap: 10px !important; }
.cm-card-title { display: flex; align-items: center; justify-content: space-between; font-size: 14px; font-weight: 600;
  color: var(--cm-ink); padding: 2px 2px 8px; border-bottom: 1px dashed var(--cm-line); }
.cm-card-title small { font-family: var(--font-mono); font-weight: 400; font-size: 11.5px; color: var(--cm-muted); }
.cm-card--warn { border-left: 3px solid var(--cm-amber) !important; }
.cm-card--ok { border-left: 3px solid var(--cm-green) !important; }
.cm-result { min-height: 120px; }
.cm-result .prose, .cm-result { font-size: 14.5px; line-height: 1.65; }
.cm-result pre, .cm-result code { font-family: var(--font-mono) !important; }

/* ---------- Editor ---------- */
.cm-editor textarea { font-family: var(--font-mono) !important; font-size: 13.5px !important; line-height: 1.6 !important;
  tab-size: 4; background: var(--cm-card-2) !important; }

/* ---------- Stepper ---------- */
.cm-steps { list-style: none; margin: 4px 0 0; padding: 0; display: grid; gap: 2px; counter-reset: s; }
.cm-steps li { display: grid; grid-template-columns: 30px 1fr; gap: 10px; padding: 8px 4px; align-items: start; }
.cm-steps li b { font-family: var(--font-mono); font-size: 12px; color: var(--cm-green); padding-top: 1px; }
.cm-steps li span { font-size: 13.5px; color: var(--cm-ink); line-height: 1.4; }
.cm-steps li span small { display: block; color: var(--cm-muted); font-size: 12px; margin-top: 1px; }

/* ---------- Plan preview ---------- */
.cm-plan { border: 1px solid var(--cm-green) !important; background: var(--cm-green-soft) !important; border-radius: 12px !important;
  padding: 12px 14px !important; }

/* ---------- Tabs ---------- */
.cm-tabs button[role="tab"] { font-weight: 500; }
.cm-main-tabs > .tab-wrapper button[role="tab"], .cm-main-tabs button[role="tab"] { font-size: 14.5px; }

/* ---------- Citations ---------- */
.cm-cite-list { max-height: 320px; overflow-y: auto; border: 1px solid var(--cm-line); border-radius: 12px; }
.cm-cite { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-bottom: 1px solid var(--cm-line); }
.cm-cite:last-child { border-bottom: none; }
.cm-cite-num { font-family: var(--font-mono); font-size: 12px; color: var(--cm-muted); min-width: 22px; }
.cm-cite-thumb { width: 112px; height: 63px; object-fit: cover; border-radius: 8px; flex-shrink: 0; }
.cm-cite-thumb--empty { background: var(--cm-card-2); border: 1px solid var(--cm-line); display: flex; align-items: center;
  justify-content: center; font-size: 20px; }
.cm-cite-body a { font-weight: 600; text-decoration: none; color: var(--cm-ink); }
.cm-cite-body a:hover { color: var(--cm-green); text-decoration: underline; }
.cm-cite-snippet { font-size: 12.5px; color: var(--cm-muted); margin-top: 3px; line-height: 1.45; }

/* ---------- Progress ---------- */
.cm-summary { background: var(--cm-card) !important; border: 1px solid var(--cm-line) !important;
  border-left: 3px solid var(--cm-green) !important; border-radius: 12px !important; padding: 10px 16px !important; }
.cm-summary .cm-summary, .cm-summary > div { border: none !important; padding: 0 !important; background: transparent !important; }

/* ---------- KPI tiles ---------- */
.cm-kpis { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px; }
.cm-kpi { border: 1px solid var(--cm-line); border-radius: 12px; background: var(--cm-card); padding: 12px 14px; }
.cm-kpi .l { font-size: 11.5px; text-transform: uppercase; letter-spacing: .06em; color: var(--cm-muted); }
.cm-kpi .v { font-size: 24px; font-weight: 700; color: var(--cm-ink); margin: 4px 0 2px; font-variant-numeric: tabular-nums;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cm-kpi .s { font-size: 11.5px; color: var(--cm-muted); }
@media (max-width: 980px) { .cm-kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 560px) { .cm-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

/* ---------- Badges & recent submissions ---------- */
.cm-badge { display: inline-block; font-size: 11px; padding: 1px 7px; border-radius: 999px; margin: 0 4px 2px 0;
  border: 1px solid var(--cm-line); color: var(--cm-muted); white-space: nowrap; }
.cm-badge--ok { color: var(--cm-green); border-color: var(--cm-green); background: var(--cm-green-soft); }
.cm-badge--warn { color: var(--cm-amber); border-color: var(--cm-amber); background: var(--cm-amber-soft); }
.cm-recent-list { max-height: 330px; overflow-y: auto; }
.cm-recent { display: grid; grid-template-columns: 124px 90px 1fr auto; gap: 4px 10px; padding: 9px 4px;
  border-bottom: 1px dashed var(--cm-line); align-items: baseline; }
.cm-recent:last-child { border-bottom: none; }
.cm-recent .t { font-family: var(--font-mono); font-size: 11.5px; color: var(--cm-muted); }
.cm-recent .lang { font-size: 12.5px; font-weight: 600; color: var(--cm-ink); }
.cm-recent .code { font-family: var(--font-mono); font-size: 12px; color: var(--cm-ink); overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; }
.cm-recent .b { text-align: right; }
@media (max-width: 760px) { .cm-recent { grid-template-columns: 112px 78px 1fr; } .cm-recent .b { grid-column: 2 / 4; text-align: left; } }

/* ---------- Footer ---------- */
.cm-footer { text-align: center; font-size: 12.5px; color: var(--cm-muted); padding: 18px 0 6px; }
.cm-footer code { font-family: var(--font-mono); font-size: 12px; }
"""

HERO_HTML = """
<div class="cm-hero">
  <div>
    <div class="cm-prompt">$ codementor <b>--explain --verify --track</b></div>
    <div class="cm-title">CodeMentor <span>PRO</span></div>
    <p class="cm-sub">Your personal, execution-verified coding coach. It runs your code before it tells you
      what's wrong with it, explains at your level, and remembers the mistakes you keep making.</p>
    <div class="cm-chips">
      <span class="cm-chip"><i></i>Execution-verified</span>
      <span class="cm-chip"><i></i>Python · JavaScript · Java · C++</span>
      <span class="cm-chip cm-chip--amber"><i></i>Beginner → Expert</span>
      <span class="cm-chip"><i></i>Progress memory</span>
    </div>
  </div>
  <div class="cm-term" aria-hidden="true">
    <div class="cm-term-bar"><span></span><span></span><span></span><em>mentor.log</em></div>
    <div class="cm-term-body">
      <div><span class="cm-dim">01</span> plan&nbsp;&nbsp;&nbsp;&nbsp; <span class="cm-ok">✓</span> explain · detect · clean · optimise</div>
      <div><span class="cm-dim">02</span> sandbox&nbsp; <span class="cm-ok">✓</span> syntax ok &nbsp;<span class="cm-ok">✓</span> runtime ok</div>
      <div><span class="cm-dim">03</span> timing&nbsp;&nbsp; <span class="cm-warn">⚠</span> 3.41s &gt; 3.00s limit (TLE)</div>
      <div><span class="cm-dim">04</span> optimise <span class="cm-ok">✓</span> O(n²) → O(n log n) · 🚀 12.4x</div>
      <div><span class="cm-dim">05</span> memory&nbsp;&nbsp; <span class="cm-dim">weakest area:</span> <span class="cm-err">Performance</span></div>
      <div><span class="cm-dim">&gt;&gt;</span> <span class="cm-caret"></span></div>
    </div>
  </div>
</div>
"""

STEPS_HTML = """
<ol class="cm-steps">
  <li><b>01</b><span>Paste code or upload a screenshot<small>OCR fills the editor; review it before running</small></span></li>
  <li><b>02</b><span>Preview the plan<small>See exactly which checks will run</small></span></li>
  <li><b>03</b><span>Approve &amp; run<small>Explanation, real error checks, cleanup, optimisation, docs</small></span></li>
  <li><b>04</b><span>Test, follow up &amp; practise<small>Run with your own input, chat, get challenges for your weak spots</small></span></li>
</ol>
"""


def _section(num: str, title: str, desc: str = "") -> str:
    d = f"<span class='d'>{desc}</span>" if desc else ""
    return f"<div class='cm-section'><span class='n'>{num}</span><span class='t'>{title}</span>{d}</div>"


def _card_title(title: str, hint: str = "") -> str:
    h = f"<small>{hint}</small>" if hint else ""
    return f"<div class='cm-card-title'><span>{title}</span>{h}</div>"


def _empty(text: str) -> str:
    return f"<span class='cm-muted'>{text}</span>"


_EMPTY_HINT = "Run an analysis to see this section."


def _themed_progress(snapshot):
    """store.py now draws theme-aware charts (transparent background, neutral text), so this hook
    only makes sure the font matches the app. Data, labels and values are untouched."""
    table, fig, summary = snapshot
    try:
        fig.update_layout(font=dict(family="IBM Plex Sans, sans-serif"))
    except Exception:
        pass
    return table, fig, summary


# Gradio 5 defaults gr.Chatbot to the old "tuples" format; the app uses role/content messages
# (the only format in Gradio 6), so ask for it explicitly where the parameter exists.
_CHATBOT_KW = {"type": "messages"} if "type" in inspect.signature(gr.Chatbot.__init__).parameters else {}

# Gradio 6 takes theme/css in launch(); Gradio 5 takes them in Blocks(). Support both.
_BLOCKS_STYLE_KW, _LAUNCH_STYLE_KW = {}, {}
if "css" in inspect.signature(gr.Blocks.__init__).parameters:
    _BLOCKS_STYLE_KW = {"theme": THEME, "css": CUSTOM_CSS}
else:
    _LAUNCH_STYLE_KW = {"theme": THEME, "css": CUSTOM_CSS}


# ---------------------------------------------------------------------------
# UI — layout
# ---------------------------------------------------------------------------

with gr.Blocks(title="CodeMentor PRO", **_BLOCKS_STYLE_KW) as demo:
    gr.HTML(HERO_HTML)

    state_last_code = gr.State("")
    _initial_table, _initial_chart, _initial_summary = _themed_progress(get_progress_snapshot())
    state_last_language = gr.State(SUPPORTED_LANGUAGES[0])
    state_last_level = gr.State(EXPLANATION_LEVELS[0])

    with gr.Tabs(elem_classes=["cm-main-tabs"]) as main_tabs:
        # =========================== Analyze Code ===========================
        with gr.Tab("🧪 Analyze Code", id="analyze"):
            gr.HTML(_section("01", "Your code", "paste it, or upload a screenshot"))
            with gr.Row(equal_height=False):
                with gr.Column(scale=3, elem_classes=["cm-card"]):
                    code_input = gr.Textbox(
                        label="Code", lines=18, max_lines=40, elem_classes=["cm-editor"],
                        placeholder="# Paste your code here, or upload a screenshot below…\n\n"
                                    "def two_sum(nums, target):\n    ...",
                    )
                    with gr.Accordion("📸 Upload a code screenshot instead", open=False):
                        image_input = gr.Image(label="Code screenshot", type="filepath", height=240)
                        extract_btn = gr.Button("🔍 Extract code from image", variant="secondary")
                    with gr.Accordion("▶️ Run with your own input", open=False):
                        with gr.Row():
                            run_stdin = gr.Textbox(label="Input (stdin)", lines=4, elem_classes=["cm-editor"],
                                                   placeholder="Typed exactly as the program would read it")
                            run_expected = gr.Textbox(label="Expected output (optional)", lines=4,
                                                      elem_classes=["cm-editor"],
                                                      placeholder="If given, the output is compared line by line")
                        run_btn = gr.Button("▶️ Run code", variant="secondary")
                        run_out = gr.Markdown(elem_classes=["cm-result"])
                with gr.Column(scale=2, elem_classes=["cm-card"]):
                    gr.HTML(_card_title("Configure", "step 1 → 2"))
                    with gr.Row():
                        language_dd = gr.Dropdown(SUPPORTED_LANGUAGES, value=SUPPORTED_LANGUAGES[0], label="Language")
                        level_dd = gr.Dropdown(EXPLANATION_LEVELS, value=EXPLANATION_LEVELS[0], label="Explanation level")
                    plan_btn = gr.Button("Preview plan  →", variant="primary", size="lg")
                    plan_output = gr.Markdown(visible=False, elem_classes=["cm-plan"])
                    with gr.Row(visible=False) as plan_actions:
                        approve_btn = gr.Button("✅ Approve & run analysis", variant="primary")
                        cancel_btn = gr.Button("Cancel", variant="secondary")
                    gr.HTML(_card_title("How it works") + STEPS_HTML)

            gr.HTML(_section("02", "Analysis results", "filled in after you approve the plan"))
            with gr.Row(equal_height=False):
                with gr.Column(scale=1, elem_classes=["cm-card", "cm-card--ok"]):
                    gr.HTML(_card_title("📖 Breakdown", "level-adaptive"))
                    breakdown_out = gr.Markdown(_empty(_EMPTY_HINT), elem_classes=["cm-result"])
                with gr.Column(scale=1, elem_classes=["cm-card", "cm-card--warn"]):
                    gr.HTML(_card_title("🐞 Errors & weakness review", "execution-verified"))
                    errors_out = gr.Markdown(_empty(_EMPTY_HINT), elem_classes=["cm-result"])

            with gr.Column(elem_classes=["cm-card"]):
                with gr.Tabs(elem_classes=["cm-tabs"]):
                    with gr.Tab("💡 Analogy"):
                        analogy_out = gr.Markdown(_empty(_EMPTY_HINT), elem_classes=["cm-result"])
                    with gr.Tab("🧹 Cleanup diff"):
                        cleanup_out = gr.Markdown(_empty(_EMPTY_HINT), elem_classes=["cm-result"])
                    with gr.Tab("⚡ Optimal solution"):
                        optimal_out = gr.Markdown(_empty(_EMPTY_HINT), elem_classes=["cm-result"])
                    with gr.Tab("📚 Documentation"):
                        docs_out = gr.HTML(_empty(_EMPTY_HINT), elem_classes=["cm-result"])
                    with gr.Tab("🔗 Further resources"):
                        resources_out = gr.HTML(_empty(_EMPTY_HINT), elem_classes=["cm-result"])
                    with gr.Tab("🧠 Similar past code"):
                        memory_out = gr.Markdown(_empty("After an analysis, similar code from your history "
                                                        "appears here, with the mistakes it had."),
                                                 elem_classes=["cm-result"])
                    with gr.Tab("📏 Code metrics"):
                        metrics_out = gr.Markdown(_empty("Filled in after an analysis, or measure instantly "
                                                         "(no AI call needed)."), elem_classes=["cm-result"])
                        measure_btn = gr.Button("📏 Measure current code", variant="secondary", size="sm")

            with gr.Column(elem_classes=["cm-card"]):
                gr.HTML(_card_title("📄 Session report", "markdown · everything above in one file"))
                report_file = gr.File(label="Download session report", height=110)

        # ========================= Chat / Follow-up =========================
        with gr.Tab("💬 Chat / Follow-up", id="chat"):
            gr.HTML(_section("03", "Follow-up chat", "I remember the code, language and level you last analyzed"))
            with gr.Row(equal_height=False):
                with gr.Column(scale=3, elem_classes=["cm-card"]):
                    chatbot = gr.Chatbot(label="CodeMentor", height=470, value=_greeting_message(), **_CHATBOT_KW)
                    with gr.Row(equal_height=True):
                        chat_input = gr.Textbox(
                            label="Your question", show_label=False, scale=5,
                            placeholder="e.g. why did you suggest that fix?",
                        )
                        chat_send_btn = gr.Button("Send ↵", variant="primary", scale=1, min_width=110)
                with gr.Column(scale=1, elem_classes=["cm-card"]):
                    gr.HTML(_card_title("Try asking", "click to fill"))
                    gr.Examples(
                        examples=[
                            ["Explain line 5 again, more simply."],
                            ["Why did you suggest that fix?"],
                            ["Is there an edge case that breaks this code?"],
                            ["Walk me through the optimal solution step by step."],
                            ["What should I practise next based on these mistakes?"],
                        ],
                        inputs=[chat_input],
                        label=None,
                    )
                    gr.HTML("<p class='cm-muted' style='font-size:12.5px;margin:6px 2px 0'>"
                            "Tip: run an analysis in <b>Analyze Code</b> first — the chat uses it as context.</p>")

        # ============================ My Progress ============================
        with gr.Tab("📈 My Progress", id="progress") as progress_tab:
            with gr.Row(equal_height=False):
                with gr.Column(scale=4):
                    gr.HTML(_section("04", "My progress", "every analysis is recorded — stats update automatically"))
                with gr.Column(scale=1, min_width=130):
                    refresh_btn = gr.Button("🔄 Refresh", variant="secondary", size="md")
                with gr.Column(scale=1, min_width=150):
                    export_btn = gr.Button("⬇️ Export CSV", variant="secondary", size="md")
            export_file = gr.File(label="Your progress (CSV)", visible=False, height=90)
            kpi_html = gr.HTML(_kpi_html({"total": 0, "clean_pct": 0, "verified_pct": None, "active_days": 0,
                                          "streak": 0, "top_language": "—", "weakest": "—"}))
            skill_summary = gr.Markdown(value=_initial_summary, elem_classes=["cm-summary"])
            with gr.Row(equal_height=False):
                with gr.Column(scale=1, elem_classes=["cm-card"]):
                    skill_pie = gr.Plot(value=_initial_chart, show_label=False)
                with gr.Column(scale=1, elem_classes=["cm-card"]):
                    trend_plot = gr.Plot(show_label=False)
            with gr.Column(elem_classes=["cm-card"]):
                gr.HTML(_card_title("Revision history", "per language · clean = no error of any type"))
                revision_table = gr.Dataframe(
                    headers=REVISION_TABLE_HEADERS,
                    value=_initial_table,
                    interactive=False,
                )
            with gr.Column(elem_classes=["cm-card"]):
                gr.HTML(_card_title("Recent submissions", "newest first"))
                recent_html = gr.HTML()

            gr.HTML(_section("05", "Practice coach", "AI-generated exercises that target your weakest area"))
            with gr.Row(equal_height=False):
                with gr.Column(scale=1, elem_classes=["cm-card"]):
                    practice_lang = gr.Dropdown(SUPPORTED_LANGUAGES, value=SUPPORTED_LANGUAGES[0], label="Language")
                    practice_focus = gr.Dropdown(FOCUS_AREAS, value=FOCUS_AREAS[0], label="Train")
                    practice_level = gr.Dropdown(DIFFICULTIES, value=DIFFICULTIES[0], label="Difficulty")
                    practice_btn = gr.Button("🎯 Generate challenge", variant="primary")
                    load_starter_btn = gr.Button("📥 Load starter code into editor", variant="secondary", visible=False)
                with gr.Column(scale=3, elem_classes=["cm-card"]):
                    practice_out = gr.Markdown(_empty("Pick a language and click Generate — with “Auto”, the "
                                                      "challenge trains the error type you make most often."),
                                               elem_classes=["cm-result"])
            state_starter = gr.State("")

    gr.HTML("<div class='cm-footer'>CodeMentor PRO · Groq LLM · local sandbox + Judge0 CE · ChromaDB memory"
            " · <code>python app.py</code></div>")

    # ------------------------------ Event wiring ------------------------------

    plan_btn.click(
        on_generate_plan,
        inputs=[code_input, language_dd],
        outputs=[plan_output, plan_actions],
    )

    cancel_btn.click(
        on_cancel_plan,
        outputs=[plan_output, plan_actions],
    )

    extract_btn.click(
        on_extract_from_image,
        inputs=[image_input],
        outputs=[code_input],
    )

    approve_btn.click(
        on_approve_run,
        inputs=[code_input, language_dd, level_dd],
        outputs=[
            breakdown_out, analogy_out, errors_out, cleanup_out,
            optimal_out, docs_out, resources_out, report_file,
            plan_output, plan_actions,
        ],
    ).then(
        lambda c, l, lv: (c, l, lv, _greeting_message(language=l, level=lv)),
        inputs=[code_input, language_dd, level_dd],
        outputs=[state_last_code, state_last_language, state_last_level, chatbot],
    ).then(
        # new: similar past code + static metrics, then refresh the dashboard with the new submission
        on_post_analysis,
        inputs=[code_input, language_dd],
        outputs=[memory_out, metrics_out],
    ).then(
        on_refresh_progress, outputs=[revision_table, skill_pie, skill_summary],
    ).then(
        on_refresh_dashboard, outputs=[kpi_html, trend_plot, recent_html],
    )

    chat_send_btn.click(
        on_chat_send,
        inputs=[chat_input, chatbot, state_last_code, state_last_language, state_last_level],
        outputs=[chatbot, chat_input],
    )
    chat_input.submit(
        on_chat_send,
        inputs=[chat_input, chatbot, state_last_code, state_last_language, state_last_level],
        outputs=[chatbot, chat_input],
    )

    refresh_btn.click(on_refresh_progress, outputs=[revision_table, skill_pie, skill_summary]).then(
        on_refresh_dashboard, outputs=[kpi_html, trend_plot, recent_html],
    )

    # ---- new features ----
    run_btn.click(on_run_code, inputs=[code_input, language_dd, run_stdin, run_expected], outputs=[run_out])
    measure_btn.click(on_measure_now, inputs=[code_input, language_dd], outputs=[metrics_out])
    export_btn.click(on_export_progress, outputs=[export_file])
    practice_btn.click(
        on_generate_practice,
        inputs=[practice_lang, practice_focus, practice_level],
        outputs=[practice_out, state_starter, load_starter_btn],
    )
    load_starter_btn.click(
        on_load_starter, inputs=[state_starter, practice_lang], outputs=[code_input, language_dd, main_tabs],
    )
    # Fresh stats whenever the tab is opened (charts are also drawn at the right width while visible)
    # and on every page load - they used to be computed once, when the server started.
    # Plotly sizes a chart to its container only on a window resize; charts in a tab that was hidden at
    # load time come out too wide, so nudge a resize once the tab is visible.
    progress_tab.select(None, js="() => { [60, 300, 900].forEach(t => setTimeout(() => "
                                 "window.dispatchEvent(new Event('resize')), t)); }")
    progress_tab.select(on_refresh_progress, outputs=[revision_table, skill_pie, skill_summary]).then(
        on_refresh_dashboard, outputs=[kpi_html, trend_plot, recent_html],
    )
    # fresh stats on every page load (they used to be computed once, when the server started)
    demo.load(on_refresh_progress, outputs=[revision_table, skill_pie, skill_summary]).then(
        on_refresh_dashboard, outputs=[kpi_html, trend_plot, recent_html],
    )

if __name__ == "__main__":
    demo.launch(**_LAUNCH_STYLE_KW)
