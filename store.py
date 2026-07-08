"""
CodeMentor Pro - Vector Store & Semantic Memory
Uses ChromaDB for persistent semantic memory. Implements Skill breakdown (pie chart).
"""
import os, uuid
from datetime import date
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


def record_submission(language: str, code: str, syntax_error: bool, logical_error: bool, tle: bool) -> dict:
    doc_id = str(uuid.uuid4())
    metadata = {
        "language": language,
        "syntax_error": int(syntax_error),
        "logical_error": int(logical_error),
        "tle": int(tle),
        "date": date.today().isoformat(),
    }
    _memory_collection.add(ids=[doc_id], documents=[code], embeddings=_get_embeddings([code]), metadatas=[metadata])
    return metadata


def get_weakness_note(language: str) -> str:
    results = _memory_collection.get(where={"language": language}, include=["metadatas"])
    metadatas = results.get("metadatas", [])
    if not metadatas or len(metadatas) < 2:
        return f"Not enough history yet for {language} to determine a weakness pattern."

    counts = {
        "Syntax": sum(m.get("syntax_error", 0) for m in metadatas),
        "Logical": sum(m.get("logical_error", 0) for m in metadatas),
        "TLE": sum(m.get("tle", 0) for m in metadatas),
    }
    total_errors = sum(counts.values())
    if total_errors == 0:
        return f"Clean track record across {len(metadatas)} submissions in {language}!"

    weakest = max(counts, key=counts.get)
    pct = round(100 * counts[weakest] / total_errors)
    return f"Across {len(metadatas)} {language} submissions, {pct}% of your errors are {weakest} errors. Focus on this."


def _fetch_all_metadatas():
    """Single ChromaDB read — reused by table/chart/summary to avoid 3x round-trips."""
    results = _memory_collection.get(include=["metadatas"])
    return results.get("metadatas", []) or []


def _build_revision_table(metadatas: list) -> list:
    stats = {}
    for m in metadatas:
        lang = m.get("language")
        if not lang:
            continue
        if lang not in stats:
            stats[lang] = {"submissions": 0, "syntax_errors": 0, "logical_errors": 0, "tle_count": 0, "last_seen": m.get("date", "")}
        stats[lang]["submissions"] += 1
        stats[lang]["syntax_errors"] += m.get("syntax_error", 0)
        stats[lang]["logical_errors"] += m.get("logical_error", 0)
        stats[lang]["tle_count"] += m.get("tle", 0)
        stats[lang]["last_seen"] = max(stats[lang]["last_seen"], m.get("date", ""))
    return [
        [lang, rec["submissions"], rec["syntax_errors"], rec["logical_errors"], rec["tle_count"], rec["last_seen"]]
        for lang, rec in sorted(stats.items())
    ]


def _build_skill_pie_chart(metadatas: list):
    total = max(len(metadatas), 1)
    mastery = {
        "Syntax Mastery": max(total - sum(m.get("syntax_error", 0) for m in metadatas), 0),
        "Logic Mastery": max(total - sum(m.get("logical_error", 0) for m in metadatas), 0),
        "Performance Mastery": max(total - sum(m.get("tle", 0) for m in metadatas), 0),
    }
    labels = list(mastery.keys())
    values = list(mastery.values())
    pull = [0.08 if v == max(values) else 0 for v in values]

    fig = go.Figure(data=[go.Pie(
        labels=labels, values=values, pull=pull, hole=0.35,
        marker=dict(colors=["#6C63FF", "#00C2A8", "#FF6B6B"], line=dict(color="#1e1e1e", width=2)),
        textinfo="label+percent", hoverinfo="label+value",
    )])
    fig.update_layout(
        title="Your Skill Ability Breakdown", showlegend=True,
        margin=dict(t=60, b=20, l=20, r=20), paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _build_skill_summary(metadatas: list) -> str:
    if not metadatas:
        return "No submissions yet — analyze some code to build your skill profile."
    total = len(metadatas)
    counts = {
        "Syntax": sum(m.get("syntax_error", 0) for m in metadatas),
        "Logical": sum(m.get("logical_error", 0) for m in metadatas),
        "Performance (TLE)": sum(m.get("tle", 0) for m in metadatas),
    }
    languages = sorted({m.get("language") for m in metadatas if m.get("language")})
    if sum(counts.values()) == 0:
        return f"🎉 **Summary:** Clean record across {total} submissions in {', '.join(languages)} — no recurring weak area yet."
    weakest = max(counts, key=counts.get)
    return (
        f"📊 **Summary:** {total} submissions across **{', '.join(languages)}**. "
        f"Your most frequent issue type is **{weakest}** ({counts[weakest]} occurrences). "
        f"Focus your next few practice sessions there for the fastest improvement."
    )


def get_progress_snapshot():
    """ONE DB read, returns (table, chart, summary) together. This is the only
    function app.py should call — used both for the first static render and
    for the manual Refresh button, so there's never a redundant scan."""
    metadatas = _fetch_all_metadatas()
    return _build_revision_table(metadatas), _build_skill_pie_chart(metadatas), _build_skill_summary(metadatas)