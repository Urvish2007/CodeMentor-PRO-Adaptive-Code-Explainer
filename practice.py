"""
CodeMentor Pro - Personalised practice challenges.
Uses the learner's weakest error type (from the progress store) to generate an exercise
that trains exactly that skill. Output is runnable with the Run & Test panel.
"""
from llm import call_groq_json
from prompts import PRACTICE_PROMPT

FOCUS_AREAS = ["Auto (my weakest area)", "Syntax", "Runtime", "Logical", "Performance (TLE)"]
DIFFICULTIES = ["Easy", "Medium", "Hard"]


def generate_practice_challenge(language: str, weak_area: str, difficulty: str) -> dict:
    prompt = PRACTICE_PROMPT.format(language=language, difficulty=difficulty, weak_area=weak_area)
    data = call_groq_json(prompt, f"Create the exercise now. Language: {language}.", temperature=0.7) or {}
    data.setdefault("title", "Practice challenge")
    data.setdefault("examples", [])
    data.setdefault("constraints", [])
    data.setdefault("hints", [])
    data.setdefault("starter_code", "")
    return data


def challenge_markdown(ch: dict, language: str, weak_area: str, difficulty: str) -> str:
    out = [f"### 🎯 {ch.get('title', 'Practice challenge')}",
           f"`{language}` · `{difficulty}` · trains **{weak_area}**"
           + (f" · concept: _{ch['concept']}_" if ch.get("concept") else ""), "",
           ch.get("problem", "")]
    if ch.get("input_format"):
        out += ["", f"**Input:** {ch['input_format']}"]
    if ch.get("output_format"):
        out += [f"**Output:** {ch['output_format']}"]
    for i, ex in enumerate(ch.get("examples") or [], start=1):
        out += ["", f"**Example {i}**", "```text", f"input:\n{ex.get('input', '')}", f"output:\n{ex.get('output', '')}", "```"]
        if ex.get("explanation"):
            out.append(f"_{ex['explanation']}_")
    if ch.get("constraints"):
        out += ["", "**Constraints**"] + [f"- {c}" for c in ch["constraints"]]
    if ch.get("hints"):
        out += ["", "<details><summary><b>💡 Hints (open only if stuck)</b></summary>", ""]
        out += [f"{i}. {h}" for i, h in enumerate(ch["hints"], start=1)] + ["", "</details>"]
    out += ["", "_Use **Load starter code** to put the skeleton in the editor, solve it, then test it with "
            "**Run with your own input** and analyse it as usual._"]
    return "\n".join(out)
