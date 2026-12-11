"""
CodeMentor Pro - Vector Store & Semantic Memory
Uses ChromaDB for persistent semantic memory: every analysed submission is stored with
its error flags, which powers the progress dashboard, the weakness note and the
"similar past code" lookup.

Record format (metadata). Older records may lack the newer fields; _normalize() fills
safe defaults so they still count correctly:
  language, date (YYYY-MM-DD), syntax_error, logical_error, tle   - original fields
  runtime_error (0/1), verified (1 = real execution, 0 = LLM estimate), ts (ISO time) - added
"""
import csv, os, tempfile, uuid
from collections import Counter
from datetime import date, datetime, timedelta
from typing import List
import plotly.graph_objects as go

import matplotlib
matplotlib.use("Agg")  # must happen before pyplot is imported anywhere in the process

import chromadb
from chromadb.config import Settings
from langchain_huggingface import HuggingFaceEmbeddings

from config import STORE_PATH

_db_dir = os.path.dirname(STORE_PATH) or "data"
os.makedirs(_db_dir, exist_ok=True)

_chroma_client = chromadb.PersistentClient(path=_db_dir, settings=Settings(anonymized_telemetry=False))
_embedding_function = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
_memory_collection = _chroma_client.get_or_create_collection(name="user_error_memory", metadata={"hnsw:space": "cosine"})


def _get_embeddings(texts: List[str]) -> List[List[float]]:
    return _embedding_function.embed_documents(texts)


ERROR_TYPES = [
    # (metadata key, label)
    ("syntax_error", "Syntax"),
    ("runtime_error", "Runtime"),
    ("logical_error", "Logical"),
    ("tle", "Performance (TLE)"),
]


def record_submission(language: str, code: str, syntax_error: bool, logical_error: bool, tle: bool,
                      runtime_error: bool = False, verified: bool = None) -> dict:
    doc_id = str(uuid.uuid4())
    metadata = {
        "language": language,
        "syntax_error": int(syntax_error),
        "logical_error": int(logical_error),
        "tle": int(tle),
        "runtime_error": int(runtime_error),
        "date": date.today().isoformat(),
        "ts": datetime.now().isoformat(timespec="seconds"),
    }
    if verified is not None:
        metadata["verified"] = int(bool(verified))
    _memory_collection.add(ids=[doc_id], documents=[code], embeddings=_get_embeddings([code]), metadatas=[metadata])
    return metadata


def _normalize(m: dict) -> dict:
    """Fills defaults for records saved before runtime_error / verified / ts existed."""
    m = dict(m or {})
    for key, _ in ERROR_TYPES:
        m[key] = int(m.get(key, 0) or 0)
    m["verified"] = int(m.get("verified", -1)) if m.get("verified") is not None else -1
    m["date"] = m.get("date") or ""
    m["ts"] = m.get("ts") or (m["date"] + "T00:00:00" if m["date"] else "")
    return m


def _has_error(m: dict) -> bool:
    return any(m.get(key, 0) for key, _ in ERROR_TYPES)


def _error_counts(metadatas: list) -> dict:
    return {label: sum(m.get(key, 0) for m in metadatas) for key, label in ERROR_TYPES}


def get_weakness_note(language: str) -> str:
    results = _memory_collection.get(where={"language": language}, include=["metadatas"])
    metadatas = [_normalize(m) for m in (results.get("metadatas", []) or [])]
    if not metadatas or len(metadatas) < 2:
        return f"Not enough history yet for {language} to determine a weakness pattern."

    counts = _error_counts(metadatas)
    total_errors = sum(counts.values())
    if total_errors == 0:
        return f"Clean track record across {len(metadatas)} submissions in {language}!"

    weakest = max(counts, key=counts.get)
    pct = round(100 * counts[weakest] / total_errors)
    return f"Across {len(metadatas)} {language} submissions, {pct}% of your errors are {weakest} errors. Focus on this."


def _fetch_all():
    """Single ChromaDB read: (normalized metadatas, documents), oldest first."""
    results = _memory_collection.get(include=["metadatas", "documents"])
    metas = [_normalize(m) for m in (results.get("metadatas", []) or [])]
    docs = results.get("documents", []) or [""] * len(metas)
    pairs = sorted(zip(metas, docs), key=lambda p: p[0]["ts"])
    return [p[0] for p in pairs], [p[1] for p in pairs]


def _fetch_all_metadatas():
    """Kept for compatibility - reused by table/chart/summary to avoid 3x round-trips."""
    return _fetch_all()[0]


def _pct(part: int, whole: int) -> float:
    return round(100.0 * part / whole, 1) if whole else 0.0


def _pct_label(part: int, whole: int) -> str:
    return f"{round(100.0 * part / whole)}%" if whole else "—"


def _build_revision_table(metadatas: list) -> list:
    stats = {}
    for m in metadatas:
        lang = m.get("language")
        if not lang:
            continue
        rec = stats.setdefault(lang, {"n": 0, "clean": 0, "syntax": 0, "runtime": 0, "logical": 0, "tle": 0,
                                      "verified": 0, "known": 0, "last": ""})
        rec["n"] += 1
        rec["clean"] += 0 if _has_error(m) else 1
        rec["syntax"] += m["syntax_error"]
        rec["runtime"] += m["runtime_error"]
        rec["logical"] += m["logical_error"]
        rec["tle"] += m["tle"]
        if m["verified"] >= 0:
            rec["known"] += 1
            rec["verified"] += m["verified"]
        rec["last"] = max(rec["last"], m.get("date", ""))
    return [
        [lang, r["n"], _pct_label(r["clean"], r["n"]), r["syntax"], r["runtime"], r["logical"], r["tle"],
         _pct_label(r["verified"], r["known"]), r["last"]]
        for lang, r in sorted(stats.items(), key=lambda kv: (-kv[1]["n"], kv[0]))
    ]


REVISION_TABLE_HEADERS = ["Language", "Submissions", "Clean %", "Syntax", "Runtime", "Logical", "TLE",
                          "Verified %", "Last Seen"]

_CHART_FONT = dict(family="IBM Plex Sans, sans-serif", color="#8b93a1", size=13)
_GREEN, _AMBER, _GRID = "#059669", "#d97706", "rgba(139,147,161,0.18)"


def _empty_figure(message: str):
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=14, color="#8b93a1"),
                       xref="paper", yref="paper", x=0.5, y=0.5)
    fig.update_layout(xaxis=dict(visible=False), yaxis=dict(visible=False), height=320,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin=dict(t=30, b=20, l=20, r=20))
    return fig


def _build_skill_pie_chart(metadatas: list):
    """Skill mastery: for each error type, the share of submissions WITHOUT that error.

    (The old chart compared mastery counts against each other in a pie, which always showed
    ~33% each and drew a chart even with no data. A rate per skill is what "mastery" means.)
    The function name is kept so existing callers keep working."""
    total = len(metadatas)
    if not total:
        return _empty_figure("No submissions yet — analyse some code to build your skill profile.")
    skills = ["Syntax", "Runtime", "Logic", "Performance"]
    keys = ["syntax_error", "runtime_error", "logical_error", "tle"]
    rates = [_pct(total - sum(m[k] for m in metadatas), total) for k in keys]
    fig = go.Figure(go.Bar(
        x=rates, y=skills, orientation="h", marker=dict(color=_GREEN, cornerradius=4),
        text=[f"{r:.0f}%" for r in rates], textposition="inside", insidetextanchor="end",
        textfont=dict(color="#ffffff", size=13),
        hovertemplate="%{y}: %{x:.1f}% of submissions without this error<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text=f"Skill mastery · {total} submission{'s' if total != 1 else ''}", x=0.02, font=dict(size=15)),
        xaxis=dict(range=[0, 100], ticksuffix="%", gridcolor=_GRID, zeroline=False, tickvals=[0, 25, 50, 75, 100]),
        yaxis=dict(autorange="reversed"), bargap=0.45, height=320, font=_CHART_FONT, showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin=dict(t=50, b=30, l=10, r=20),
    )
    return fig


def _build_trend_chart(metadatas: list, days: int = 14):
    """Submissions per day for the last `days` days, split into clean vs with issues."""
    if not metadatas:
        return _empty_figure("Your daily activity will appear here.")
    today = date.today()
    labels = [(today - timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
    clean, issues = Counter(), Counter()
    for m in metadatas:
        (issues if _has_error(m) else clean)[m["date"]] += 1
    short = [d[5:] for d in labels]
    fig = go.Figure([
        go.Bar(name="Clean", x=short, y=[clean[d] for d in labels], marker=dict(color=_GREEN, cornerradius=3),
               hovertemplate="%{x}: %{y} clean<extra></extra>"),
        go.Bar(name="With issues", x=short, y=[issues[d] for d in labels], marker=dict(color=_AMBER, cornerradius=3),
               hovertemplate="%{x}: %{y} with issues<extra></extra>"),
    ])
    fig.update_layout(
        barmode="stack", bargap=0.35, title=dict(text=f"Activity · last {days} days", x=0.02, font=dict(size=15)),
        yaxis=dict(gridcolor=_GRID, zeroline=False, rangemode="tozero", dtick=1 if max(
            (clean[d] + issues[d] for d in labels), default=0) <= 6 else None),
        xaxis=dict(type="category", tickangle=0, nticks=8), legend=dict(orientation="h", y=-0.18, x=0, xanchor="left", traceorder="normal"),
        height=320, font=_CHART_FONT, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=50, b=60, l=10, r=10),
    )
    return fig


def _build_skill_summary(metadatas: list) -> str:
    if not metadatas:
        return "No submissions yet — analyze some code to build your skill profile."
    total = len(metadatas)
    counts = _error_counts(metadatas)
    languages = sorted({m.get("language") for m in metadatas if m.get("language")})
    if sum(counts.values()) == 0:
        return f"🎉 **Summary:** Clean record across {total} submissions in {', '.join(languages)} — no recurring weak area yet."
    top = max(counts.values())
    weakest = [k for k, v in counts.items() if v == top]
    weakest_txt = " and ".join(f"**{w}**" for w in weakest)
    recent = metadatas[-5:]
    recent_clean = _pct(sum(0 if _has_error(m) else 1 for m in recent), len(recent))
    overall_clean = _pct(sum(0 if _has_error(m) else 1 for m in metadatas), total)
    trend = ""
    if total >= 6:
        if recent_clean > overall_clean + 5:
            trend = f" 📈 Your last {len(recent)} submissions are cleaner ({recent_clean:.0f}%) than your average ({overall_clean:.0f}%) — keep going."
        elif recent_clean < overall_clean - 5:
            trend = f" 📉 Your last {len(recent)} submissions ({recent_clean:.0f}% clean) are below your average ({overall_clean:.0f}%)."
    return (
        f"📊 **Summary:** {total} submissions across **{', '.join(languages)}**. "
        f"Your most frequent issue type is {weakest_txt} ({top} occurrence{'s' if top != 1 else ''}). "
        f"Focus your next few practice sessions there for the fastest improvement.{trend}"
    )


def _streak(metadatas: list) -> int:
    """Consecutive days (ending today or yesterday) with at least one submission."""
    days = {m["date"] for m in metadatas if m.get("date")}
    if not days:
        return 0
    cur = date.today()
    if cur.isoformat() not in days:
        cur -= timedelta(days=1)
    n = 0
    while cur.isoformat() in days:
        n += 1
        cur -= timedelta(days=1)
    return n


def _build_kpis(metadatas: list) -> dict:
    total = len(metadatas)
    clean = sum(0 if _has_error(m) else 1 for m in metadatas)
    known = [m for m in metadatas if m["verified"] >= 0]
    counts = _error_counts(metadatas)
    langs = Counter(m.get("language") for m in metadatas if m.get("language"))
    weakest = max(counts, key=counts.get) if sum(counts.values()) else "—"
    return {
        "total": total,
        "clean_pct": _pct(clean, total),
        "verified_pct": (_pct(sum(m["verified"] for m in known), len(known)) if known else None),
        "active_days": len({m["date"] for m in metadatas if m.get("date")}),
        "streak": _streak(metadatas),
        "top_language": langs.most_common(1)[0][0] if langs else "—",
        "weakest": weakest,
    }


def _build_recent(metadatas: list, documents: list, limit: int = 8) -> list:
    rows = []
    for m, doc in list(zip(metadatas, documents))[-limit:][::-1]:
        first = next((ln.strip() for ln in (doc or "").splitlines() if ln.strip()), "")
        rows.append({
            "ts": m["ts"].replace("T", " ")[:16] if m["ts"] else m["date"],
            "language": m.get("language", "?"),
            "flags": [label for key, label in ERROR_TYPES if m.get(key)],
            "verified": m["verified"],
            "preview": first[:70] + ("…" if len(first) > 70 else ""),
            "lines": len((doc or "").splitlines()),
        })
    return rows


def get_progress_snapshot():
    """ONE DB read, returns (table, chart, summary) together. Used for the first render
    and the Refresh button, so there's never a redundant scan."""
    metadatas = _fetch_all_metadatas()
    return _build_revision_table(metadatas), _build_skill_pie_chart(metadatas), _build_skill_summary(metadatas)


def get_dashboard_extras():
    """ONE DB read for the extra dashboard widgets: KPIs, activity trend and recent submissions."""
    metadatas, documents = _fetch_all()
    return _build_kpis(metadatas), _build_trend_chart(metadatas), _build_recent(metadatas, documents)


def find_similar_submissions(code: str, language: str, k: int = 3, skip_latest_identical: bool = True) -> list:
    """Semantic search over past submissions (same language) using the stored embeddings.

    Called right after an analysis, when the current submission has just been recorded,
    so the newest identical document is skipped (it is the current one)."""
    where = {"language": language}
    available = len(_memory_collection.get(where=where, include=[]).get("ids", []) or [])
    if available == 0:
        return []
    res = _memory_collection.query(
        query_embeddings=_get_embeddings([code]), n_results=min(k + 1, available), where=where,
        include=["metadatas", "documents", "distances"],
    )
    metas = (res.get("metadatas") or [[]])[0]
    docs = (res.get("documents") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]
    hits = []
    skipped = not skip_latest_identical
    for m, doc, dist in sorted(zip(metas, docs, dists), key=lambda t: (t[2], -len(_normalize(t[0])["ts"]))):
        m = _normalize(m)
        if not skipped and (doc or "").strip() == (code or "").strip():
            skipped = True
            continue
        hits.append({
            "similarity": round(max(0.0, 1.0 - float(dist)) * 100, 1),
            "date": m["ts"].replace("T", " ")[:16] if m["ts"] else m["date"],
            "flags": [label for key, label in ERROR_TYPES if m.get(key)],
            "code": doc or "",
        })
    return hits[:k]


def export_progress_csv() -> str:
    """Writes every recorded submission (metadata + code) to a CSV file and returns its path."""
    metadatas, documents = _fetch_all()
    path = os.path.join(tempfile.mkdtemp(prefix="codementor_progress_"), "codementor_progress.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "language", "syntax_error", "runtime_error", "logical_error", "tle",
                    "verified_by_execution", "clean", "code"])
        for m, doc in zip(metadatas, documents):
            w.writerow([m["ts"], m.get("language", ""), m["syntax_error"], m["runtime_error"], m["logical_error"],
                        m["tle"], {1: "yes", 0: "no"}.get(m["verified"], "unknown"),
                        "no" if _has_error(m) else "yes", doc or ""])
    return path
