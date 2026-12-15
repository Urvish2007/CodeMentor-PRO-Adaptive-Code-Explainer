"""
Runs a program locally to find out what really happens to it.

Used only to *verify the benchmark labels* - it is not the thing being
evaluated. CodeMentor itself uses its own sandbox (Python) and Judge0 (JS,
Java, C++). The limits here copy CodeMentor's defaults: 5 s hard timeout and a
3 s "too slow" threshold. C++ is built without -O flags, like Judge0 does.
"""
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

TIMEOUT = 5.0
TLE_THRESHOLD = 3.0

EXT = {"python": "py", "javascript": "js", "cpp": "cpp", "java": "java"}


def toolchain_missing() -> list:
    need = {"python": "python3", "javascript": "node", "cpp": "g++", "java": "javac"}
    return [lang for lang, tool in need.items() if shutil.which(tool) is None]


def _clean_err(text: str) -> str:
    # the JVM prints "Picked up JAVA_TOOL_OPTIONS..." on some machines; it's noise, not the error
    return "\n".join(l for l in text.splitlines() if not l.startswith("Picked up")).strip()[-300:]


def _run(cmd, cwd, timeout):
    start = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return proc, time.monotonic() - start, False
    except subprocess.TimeoutExpired:
        return None, time.monotonic() - start, True


def run_program(code: str, language: str, timeout: float = TIMEOUT, tle_threshold: float = TLE_THRESHOLD) -> dict:
    """Returns {"status": syntax|runtime|tle|ok, "stdout": str, "seconds": float, "detail": str}."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if language == "python":
            try:
                compile(code, "<bench>", "exec")  # same check CodeMentor's sandbox does first
            except SyntaxError as e:
                return {"status": "syntax", "stdout": "", "seconds": 0.0, "detail": f"line {e.lineno}: {e.msg}"}
            src = tmp / "main.py"
            src.write_text(code)
            run_cmd = ["python3", str(src)]
        elif language == "javascript":
            src = tmp / "main.js"
            src.write_text(code)
            check = subprocess.run(["node", "--check", str(src)], capture_output=True, text=True)
            if check.returncode != 0:
                return {"status": "syntax", "stdout": "", "seconds": 0.0, "detail": _clean_err(check.stderr)}
            run_cmd = ["node", str(src)]
        elif language == "cpp":
            src = tmp / "main.cpp"
            src.write_text(code)
            build = subprocess.run(["g++", "-std=c++17", "-o", str(tmp / "main"), str(src)],
                                   capture_output=True, text=True)
            if build.returncode != 0:
                return {"status": "syntax", "stdout": "", "seconds": 0.0, "detail": _clean_err(build.stderr)}
            run_cmd = [str(tmp / "main")]
        elif language == "java":
            src = tmp / "Main.java"
            src.write_text(code)
            build = subprocess.run(["javac", str(src)], cwd=tmp, capture_output=True, text=True)
            if build.returncode != 0:
                return {"status": "syntax", "stdout": "", "seconds": 0.0, "detail": _clean_err(build.stderr)}
            run_cmd = ["java", "-cp", str(tmp), "Main"]
        else:
            raise ValueError(f"unknown language {language}")

        proc, secs, timed_out = _run(run_cmd, tmp, timeout)
        if timed_out:
            return {"status": "tle", "stdout": "", "seconds": secs, "detail": f"killed after {timeout}s"}
        if proc.returncode != 0:
            return {"status": "runtime", "stdout": proc.stdout, "seconds": secs, "detail": _clean_err(proc.stderr)}
        if secs > tle_threshold:
            return {"status": "tle", "stdout": proc.stdout, "seconds": secs, "detail": f"took {secs:.2f}s"}
        return {"status": "ok", "stdout": proc.stdout, "seconds": secs, "detail": ""}
