"""Shared bits for the explanation evals."""
import re
from pathlib import Path

CRITERIA = ["correctness", "bug_handling", "level_fit", "clarity"]
LEVELS = ["Beginner", "Intermediate", "Expert"]
RUBRIC = (Path(__file__).resolve().parent / "rubric.md").read_text()

BIG_O = re.compile(r"\bO\s*\(|big[- ]?o\b|time complexity|space complexity", re.IGNORECASE)


def explanation_text(expl: dict) -> str:
    """Flatten the app's breakdown JSON into the text a student would read."""
    if not isinstance(expl, dict):
        return ""
    parts = []
    for block in expl.get("breakdown") or []:
        if isinstance(block, dict):
            parts.append(f"{block.get('line_or_block', '')}\n{block.get('explanation', '')}")
    if expl.get("analogy"):
        parts.append(f"Analogy: {expl['analogy']}")
    for bug in expl.get("bugs") or []:
        if isinstance(bug, dict):
            parts.append(f"Bug: {bug.get('description', '')} Fix: {bug.get('concrete_fix', '')}")
    return "\n\n".join(p.strip() for p in parts if p.strip())


def reference_note(item: dict) -> str:
    if item["gold"] == "clean":
        return "This program is correct. It has no known bug."
    return f"This program has a known {item['gold']} bug on line {item['bug_line']}: {item['bug_description']}."
