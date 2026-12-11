"""
CodeMentor Pro - Static code metrics (no LLM, no execution, instant).

Python is analysed with the `ast` module (exact). JavaScript / Java / C++ use a
lightweight lexer-free heuristic: strings and comments are stripped, then decision
keywords and brace depth are counted. Results are labelled so the user knows which
numbers are exact and which are estimates.

Cyclomatic complexity (McCabe) = 1 + number of decision points. Ratings follow the
common radon scale: A 1-5 (simple), B 6-10, C 11-20, D 21+ (hard to test).
"""
import ast
import re

LONG_FUNCTION_LINES = 40
DEEP_NESTING = 4
LONG_LINE = 100


def _rating(cc: int) -> str:
    if cc <= 5:
        return "A"
    if cc <= 10:
        return "B"
    if cc <= 20:
        return "C"
    return "D"


def _line_counts(code: str, comment_prefixes) -> dict:
    lines = code.splitlines()
    blank = sum(1 for ln in lines if not ln.strip())
    comment = sum(1 for ln in lines if ln.strip().startswith(comment_prefixes))
    return {
        "total": len(lines),
        "blank": blank,
        "comment": comment,
        "code": len(lines) - blank - comment,
        "long_lines": sum(1 for ln in lines if len(ln) > LONG_LINE),
    }


# ----------------------------------------------------------------------------- Python

_DECISIONS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler, ast.With, ast.AsyncWith,
              ast.Assert, ast.comprehension)
_NESTING = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
if hasattr(ast, "Match"):
    _DECISIONS = _DECISIONS + (ast.match_case,)
    _NESTING = _NESTING + (ast.Match,)
if hasattr(ast, "TryStar"):
    _NESTING = _NESTING + (ast.TryStar,)


def _complexity(node) -> int:
    cc = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.With, ast.AsyncWith)):
            continue  # a with-block is not a branch
        if isinstance(child, _DECISIONS):
            cc += 1
            if isinstance(child, ast.comprehension):
                cc += len(child.ifs)
        elif isinstance(child, ast.BoolOp):
            cc += len(child.values) - 1
    return cc


def _max_depth(node, depth=0) -> int:
    best = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            best = max(best, _max_depth(child, 0))
        elif isinstance(child, _NESTING):
            best = max(best, _max_depth(child, depth + 1))
        else:
            best = max(best, _max_depth(child, depth))
    return best


def _python_metrics(code: str) -> dict:
    tree = ast.parse(code)
    functions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = getattr(node, "end_lineno", node.lineno)
            cc = _complexity(node)
            functions.append({
                "name": node.name, "line": node.lineno, "lines": end - node.lineno + 1,
                "complexity": cc, "rating": _rating(cc), "params": len(node.args.args),
                "depth": _max_depth(node),
            })
    module_cc = _complexity(tree) - sum(f["complexity"] - 1 for f in functions)
    imports = sorted({(a.name.split(".")[0]) for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} |
                     {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module})
    return {
        "exact": True,
        "functions": sorted(functions, key=lambda f: f["line"]),
        "classes": sum(1 for n in ast.walk(tree) if isinstance(n, ast.ClassDef)),
        "loops": sum(1 for n in ast.walk(tree) if isinstance(n, (ast.For, ast.AsyncFor, ast.While, ast.comprehension))),
        "branches": sum(1 for n in ast.walk(tree) if isinstance(n, (ast.If, ast.IfExp))),
        "max_depth": _max_depth(tree),
        "top_level_complexity": max(1, module_cc),
        "imports": imports,
        "docstrings": sum(1 for n in ast.walk(tree)
                          if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module))
                          and ast.get_docstring(n)),
    }


# ------------------------------------------------------------------- C-family heuristic

_STRIP = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`', re.S)
_DECISION_RE = re.compile(r"\b(if|for|while|case|catch)\b|&&|\|\||\?(?!\.)")
_LOOP_RE = re.compile(r"\b(for|while)\b")
_BRANCH_RE = re.compile(r"\b(if|switch)\b")
_FUNC_RE = {
    "javascript": re.compile(r"\bfunction\s+(\w+)\s*\(|\b(\w+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>|^\s*(?:async\s+)?(\w+)\s*\([^)]*\)\s*\{", re.M),
    "java": re.compile(r"^\s*(?:(?:public|private|protected|static|final|synchronized|abstract)\s+)*[\w<>\[\],\s]+?\s+(\w+)\s*\([^;{)]*\)\s*(?:throws [\w.,\s]+)?\{", re.M),
    "cpp": re.compile(r"^\s*(?:[\w:<>,\*&\s]+?)\s+[\*&]?(\w+)\s*\([^;{)]*\)\s*(?:const\s*)?(?:noexcept\s*)?\{", re.M),
}
_NOT_FUNCTIONS = {"if", "for", "while", "switch", "catch", "return", "else", "do"}


def _cfamily_metrics(code: str, language: str) -> dict:
    clean = _STRIP.sub(lambda m: "" if m.group(0).startswith(("/", )) else '""', code)
    # Nesting = braces opened by control statements (if/for/while/switch/do/else/try/catch),
    # the same rule the Python AST path uses; function/class braces don't count.
    stack, best, seg_start, parens = [], 0, 0, 0
    for i, ch in enumerate(clean):
        if ch == "(":
            parens += 1
        elif ch == ")":
            parens = max(0, parens - 1)
        elif ch == "{":
            head = clean[seg_start:i]
            while re.search(r"\([^()]*\)", head):
                head = re.sub(r"\([^()]*\)", "", head)
            is_control = bool(re.search(r"\b(if|for|while|switch|do|else|try|catch|finally)\b[^;{}]*$", head))
            stack.append(is_control)
            best = max(best, sum(stack))
            seg_start = i + 1
        elif ch == "}":
            if stack:
                stack.pop()
            seg_start = i + 1
        elif ch == ";" and parens == 0:
            seg_start = i + 1
    names = []
    for m in _FUNC_RE.get(language, _FUNC_RE["cpp"]).finditer(clean):
        name = next((g for g in m.groups() if g), None)
        if name and name not in _NOT_FUNCTIONS:
            names.append(name)
    class_kw = r"\bclass\b" if language != "cpp" else r"\b(class|struct)\b"
    return {
        "exact": False,
        "functions": [{"name": n, "line": None, "lines": None, "complexity": None, "rating": None,
                       "params": None, "depth": None} for n in names],
        "classes": len(re.findall(class_kw, clean)),
        "loops": len(_LOOP_RE.findall(clean)),
        "branches": len(_BRANCH_RE.findall(clean)),
        "max_depth": best,
        "top_level_complexity": 1 + len(_DECISION_RE.findall(clean)),
        "imports": sorted({a or b for a, b in re.findall(r"#include\s*[<\"]([\w./]+)[>\"]|\bimport\s+([\w.*]+)", code)}),
        "docstrings": len(re.findall(r"/\*\*", code)),
    }


# ----------------------------------------------------------------------------- public

def compute_metrics(code: str, language: str) -> dict:
    """Returns a metrics dict, or {"error": ...} if the code can't be parsed."""
    if not code or not code.strip():
        return {"error": "No code to measure."}
    prefixes = ("#",) if language == "python" else ("//", "/*", "*", "*/")
    lines = _line_counts(code, prefixes)
    try:
        body = _python_metrics(code) if language == "python" else _cfamily_metrics(code, language)
    except SyntaxError as e:
        return {"error": f"Can't parse the code (line {e.lineno}: {e.msg}) — fix the syntax error first.",
                "lines": lines}
    body["lines"] = lines
    return body


def metrics_markdown(code: str, language: str) -> str:
    m = compute_metrics(code, language)
    if "error" in m and "functions" not in m:
        return f"⚠️ {m['error']}"
    ln = m["lines"]
    exact = m["exact"]
    total_cc = m["top_level_complexity"] if not exact else (
        m["top_level_complexity"] + sum(f["complexity"] - 1 for f in m["functions"]))
    tag = "exact (Python AST)" if exact else f"estimate ({language} heuristic)"

    out = [f"_Measured statically · {tag}_", ""]
    out.append("| Lines | Code | Comments | Blank | Functions | Classes | Loops | Branches | Max nesting | Complexity |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    out.append(f"| {ln['total']} | {ln['code']} | {ln['comment']} | {ln['blank']} | {len(m['functions'])} | "
               f"{m['classes']} | {m['loops']} | {m['branches']} | {m['max_depth']} | {total_cc} ({_rating(total_cc)}) |")

    if exact and m["functions"]:
        out += ["", "**Per function**", "",
                "| Function | Line | Lines | Params | Nesting | Complexity | Rating |", "|---|---|---|---|---|---|---|"]
        for f in m["functions"]:
            out.append(f"| `{f['name']}` | {f['line']} | {f['lines']} | {f['params']} | {f['depth']} | "
                       f"{f['complexity']} | {f['rating']} |")
    elif m["functions"]:
        out += ["", "**Functions found:** " + ", ".join(f"`{f['name']}`" for f in m["functions"])]

    hints = []
    ratio = (ln["comment"] / ln["code"]) if ln["code"] else 0
    if exact:
        for f in m["functions"]:
            if f["complexity"] > 10:
                hints.append(f"🟠 `{f['name']}` has complexity {f['complexity']} — split it into smaller functions.")
            if f["lines"] > LONG_FUNCTION_LINES:
                hints.append(f"🟡 `{f['name']}` is {f['lines']} lines long — consider extracting helpers.")
            if f["params"] > 5:
                hints.append(f"🟡 `{f['name']}` takes {f['params']} parameters — group related ones.")
    elif total_cc > 15:
        hints.append(f"🟠 Overall complexity is about {total_cc} — consider splitting the logic into functions.")
    if m["max_depth"] >= DEEP_NESTING:
        hints.append(f"🟠 Nesting goes {m['max_depth']} levels deep — early returns or helper functions flatten it.")
    if ln["long_lines"]:
        hints.append(f"🟡 {ln['long_lines']} line(s) longer than {LONG_LINE} characters.")
    if ln["code"] >= 15 and ratio < 0.05 and not m.get("docstrings"):
        hints.append("🟡 Almost no comments or docstrings — a short note on intent helps readers.")
    if not hints:
        hints.append("✅ No structural red flags: small functions, shallow nesting, readable lines.")
    out += ["", "**Hints**", ""] + [f"- {h}" for h in hints]
    if m.get("imports"):
        out += ["", "**Dependencies:** " + ", ".join(f"`{i}`" for i in m["imports"])]
    out += ["", "<sub>Complexity rating: A 1–5 simple · B 6–10 · C 11–20 · D 21+ hard to test</sub>"]
    return "\n".join(out)
