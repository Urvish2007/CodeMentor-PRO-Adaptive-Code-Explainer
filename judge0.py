"""
CodeMentor Pro - Judge0 Execution Client
Adds REAL execution for JavaScript, C++, and Java (Python keeps using the
local subprocess sandbox by default - see config.PYTHON_EXECUTION_ENGINE to
change that).

Uses the free public Judge0 CE instance (ce.judge0.com, no key required,
community rate limits apply) by default. If JUDGE0_RAPIDAPI_KEY is set in
config.py, it switches to the RapidAPI-hosted instance instead.

IMPORTANT: this client does NOT use Judge0's `wait=true` synchronous mode.
Judge0's own docs say this feature "may or may not be enabled" and explicitly
recommend against it ("does not scale well") - the free public instance
rejects it with a 400 Bad Request. Instead this uses the standard, always-
supported flow: create a submission (get a token back), then poll for the
result. Source code / stdin are sent base64-encoded (Judge0's own
recommendation) so code containing quotes/newlines/unicode can't break the
request.

Language IDs below are the classic Judge0 CE ids (confirmed against Judge0's
published language list). If you point this at a different Judge0 instance
and results look wrong, call GET {JUDGE0_BASE_URL}/languages to confirm.
"""
import base64
import time

import requests

from config import JUDGE0_BASE_URL, JUDGE0_RAPIDAPI_KEY, JUDGE0_TIMEOUT_SECONDS
from sandbox import ExecutionResult

LANGUAGE_IDS = {
    "python": 71,      # Python 3.8.1 - only used if PYTHON_EXECUTION_ENGINE=judge0
    "javascript": 63,  # JavaScript (Node.js 12.14.0)
    "java": 62,        # Java (OpenJDK 13.0.1)
    "cpp": 54,         # C++ (GCC 9.2.0)
}

# Judge0 status ids: 1 = In Queue, 2 = Processing, 3 = Accepted,
# 5 = Time Limit Exceeded, 6 = Compilation Error, 7-12 = various runtime
# signals (SIGSEGV, SIGFPE, NZEC, etc).
_STATUS_IN_QUEUE = 1
_STATUS_PROCESSING = 2
_STATUS_ACCEPTED = 3
_STATUS_TLE = 5
_STATUS_COMPILE_ERROR = 6
_STATUS_RUNTIME_ERROR = {7, 8, 9, 10, 11, 12}

_POLL_INTERVAL_SECONDS = 1.0
_MAX_POLL_ATTEMPTS = 15  # ~15s of polling ceiling on top of each request's own timeout


def _headers() -> dict:
    if JUDGE0_RAPIDAPI_KEY:
        return {
            "content-type": "application/json",
            "X-RapidAPI-Key": JUDGE0_RAPIDAPI_KEY,
            "X-RapidAPI-Host": "judge0-ce.p.rapidapi.com",
        }
    return {"content-type": "application/json"}


def is_configured_for(language: str) -> bool:
    return language in LANGUAGE_IDS


def _b64(text: str) -> str:
    return base64.b64encode((text or "").encode("utf-8")).decode("ascii")


def _unb64(text) -> str:
    if not text:
        return ""
    try:
        return base64.b64decode(text).decode("utf-8", errors="replace")
    except Exception:
        return text  # already-plain fallback, just in case


def run_via_judge0(code: str, language: str, stdin_input: str = "") -> ExecutionResult:
    """
    Creates a Judge0 submission, then polls for the result. Translates the
    response into the same ExecutionResult shape the local Python sandbox
    returns, so callers don't care which engine ran.

    `engine_failure=True` specifically marks "the request itself couldn't be
    completed" (network error, rate limit, unmapped language, timed-out
    polling) - as opposed to "the submitted code has a real bug".
    """
    if language not in LANGUAGE_IDS:
        return ExecutionResult(
            ok=False, engine_failure=True,
            error_message=f"No Judge0 language mapping for '{language}'.",
        )

    payload = {
        "source_code": _b64(code),
        "language_id": LANGUAGE_IDS[language],
        "stdin": _b64(stdin_input),
    }

    # Step 1: create the submission.
    try:
        create_resp = requests.post(
            f"{JUDGE0_BASE_URL}/submissions",
            params={"base64_encoded": "true"},
            json=payload,
            headers=_headers(),
            timeout=JUDGE0_TIMEOUT_SECONDS,
        )
        create_resp.raise_for_status()
        token = (create_resp.json() or {}).get("token")
    except requests.RequestException as e:
        return ExecutionResult(
            ok=False, engine_failure=True,
            error_message=f"Judge0 submission failed (network or rate-limit): {e}",
        )
    except ValueError:
        return ExecutionResult(
            ok=False, engine_failure=True,
            error_message="Judge0 returned a non-JSON response while creating the submission.",
        )

    if not token:
        return ExecutionResult(
            ok=False, engine_failure=True,
            error_message="Judge0 did not return a submission token.",
        )

    # Step 2: poll for the result (standard, always-supported flow).
    data = None
    for _ in range(_MAX_POLL_ATTEMPTS):
        try:
            get_resp = requests.get(
                f"{JUDGE0_BASE_URL}/submissions/{token}",
                params={"base64_encoded": "true"},
                headers=_headers(),
                timeout=JUDGE0_TIMEOUT_SECONDS,
            )
            get_resp.raise_for_status()
            data = get_resp.json()
        except requests.RequestException as e:
            return ExecutionResult(
                ok=False, engine_failure=True,
                error_message=f"Judge0 polling failed (network or rate-limit): {e}",
            )
        except ValueError:
            return ExecutionResult(
                ok=False, engine_failure=True,
                error_message="Judge0 returned a non-JSON response while polling.",
            )

        status_id = (data.get("status") or {}).get("id")
        if status_id not in (_STATUS_IN_QUEUE, _STATUS_PROCESSING):
            break
        time.sleep(_POLL_INTERVAL_SECONDS)
    else:
        return ExecutionResult(
            ok=False, engine_failure=True,
            error_message="Judge0 did not finish processing in time (still queued/processing).",
        )

    status = data.get("status") or {}
    status_id = status.get("id")
    status_desc = status.get("description", "Unknown status")
    runtime = float(data.get("time") or 0.0)
    stdout = _unb64(data.get("stdout"))
    stderr = _unb64(data.get("stderr"))
    compile_output = _unb64(data.get("compile_output"))

    if status_id == _STATUS_COMPILE_ERROR:
        return ExecutionResult(
            ok=False, error_type="syntax",
            error_message=compile_output.strip() or status_desc,
            runtime_seconds=runtime,
        )
    if status_id == _STATUS_TLE:
        return ExecutionResult(
            ok=False, error_type="tle",
            error_message=f"Judge0 reported Time Limit Exceeded (runtime: {runtime}s).",
            runtime_seconds=runtime,
        )
    if status_id in _STATUS_RUNTIME_ERROR:
        return ExecutionResult(
            ok=False, error_type="runtime",
            error_message=stderr.strip() or status_desc,
            runtime_seconds=runtime,
        )
    if status_id == _STATUS_ACCEPTED:
        return ExecutionResult(ok=True, stdout=stdout, stderr=stderr, runtime_seconds=runtime)

    # Anything else (Internal Error, etc.) - surface it honestly rather than guessing.
    return ExecutionResult(
        ok=False,
        error_message=f"Judge0 status: {status_desc}",
        runtime_seconds=runtime,
    )