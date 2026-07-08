"""
CodeMentor Pro - Sandbox Executor
"""
import os, subprocess, sys, tempfile, time
from dataclasses import dataclass
from typing import Optional
from config import SANDBOX_TIMEOUT_SECONDS, TLE_THRESHOLD_SECONDS


@dataclass
class ExecutionResult:
    ok: bool
    stdout: str = ""
    stderr: str = ""
    runtime_seconds: float = 0.0
    error_type: Optional[str] = None
    error_message: str = ""
    # True only when the EXECUTION ENGINE itself couldn't be reached/used
    # (Judge0 network error, rate limit, or no engine mapped for a language) -
    # as opposed to the submitted code having a real syntax/runtime/TLE issue.
    # Callers use this to decide whether to fall back to a static estimate.
    engine_failure: bool = False


def check_syntax(code: str) -> ExecutionResult:
    try:
        compile(code, "<submitted_code>", "exec")
        return ExecutionResult(ok=True)
    except SyntaxError as e:
        return ExecutionResult(ok=False, error_type="syntax", error_message=f"Line {e.lineno}: {e.msg}")


def run_python_sandboxed(code: str, stdin_input: str = "") -> ExecutionResult:
    syntax_check = check_syntax(code)
    if not syntax_check.ok:
        return syntax_check

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            tmp_path = f.name

        start = time.monotonic()
        try:
            proc = subprocess.run(
                [sys.executable, tmp_path],
                input=stdin_input,
                capture_output=True,
                text=True,
                timeout=SANDBOX_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            elapsed = time.monotonic() - start
            return ExecutionResult(ok=False, error_type="tle", error_message="Sandbox timeout exceeded.", runtime_seconds=elapsed)

        elapsed = time.monotonic() - start
        if proc.returncode != 0:
            last_line = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "Unknown runtime error"
            return ExecutionResult(ok=False, stdout=proc.stdout, stderr=proc.stderr, runtime_seconds=elapsed, error_type="runtime", error_message=last_line)

        is_tle = elapsed > TLE_THRESHOLD_SECONDS
        return ExecutionResult(
            ok=not is_tle,
            stdout=proc.stdout,
            stderr=proc.stderr,
            runtime_seconds=elapsed,
            error_type="tle" if is_tle else None,
            error_message=(f"Ran in {elapsed:.2f}s, over {TLE_THRESHOLD_SECONDS}s threshold." if is_tle else ""),
        )
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def execute_code(code: str, language: str, stdin_input: str = "") -> ExecutionResult:
    """
    Single entry point every caller should use. Dispatches to the right
    engine per language:
      - python  -> local subprocess sandbox (default), unless
                   config.PYTHON_EXECUTION_ENGINE == "judge0"
      - cpp/java -> Judge0 (real compile + execute)
      - anything else -> engine_failure=True (caller should fall back)

    Deferred import of judge0 here (not at module top) avoids a circular
    import, since judge0.py itself imports ExecutionResult from this file.
    """
    from config import PYTHON_EXECUTION_ENGINE

    if language == "python" and PYTHON_EXECUTION_ENGINE != "judge0":
        return run_python_sandboxed(code, stdin_input)

    from judge0 import run_via_judge0, is_configured_for
    if is_configured_for(language):
        return run_via_judge0(code, language, stdin_input)

    return ExecutionResult(
        ok=False, engine_failure=True,
        error_message=f"No execution engine configured for '{language}'.",
    )


def benchmark_two_versions(original_code: str, optimized_code: str, language: str = "python") -> dict:
    original = execute_code(original_code, language)
    optimized = execute_code(optimized_code, language)
    speedup = None
    if optimized.ok and original.ok and optimized.runtime_seconds > 0:
        speedup = round(original.runtime_seconds / optimized.runtime_seconds, 2)
    return {
        "original_runtime": round(original.runtime_seconds, 4),
        "optimized_runtime": round(optimized.runtime_seconds, 4),
        "original_ok": original.ok,
        "optimized_ok": optimized.ok,
        "speedup": speedup,
    }


def verify_fix_equivalence(original_code: str, fixed_code: str, language: str = "python", stdin_input: str = "") -> dict:
    """
    Runs the original and a fixed/cleaned version with the same input and
    compares stdout, to confirm a cleanup/fix pass didn't change behaviour.
    Works for Python (local) and now C++/Java too (via Judge0).
    """
    original = execute_code(original_code, language, stdin_input)
    fixed = execute_code(fixed_code, language, stdin_input)
    outputs_match = fixed.ok and (original.stdout == fixed.stdout)
    return {
        "original_ok": original.ok,
        "fixed_ok": fixed.ok,
        "outputs_match": outputs_match,
        "original_stdout": original.stdout,
        "fixed_stdout": fixed.stdout,
    }