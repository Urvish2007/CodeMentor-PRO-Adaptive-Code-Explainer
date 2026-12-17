"""
CodeMentor Pro - Configuration
Central place for API keys, model names, and constants.
"""
import os
import matplotlib
from dotenv import load_dotenv

load_dotenv()  # .env file ko actual environment mein load karta hai
# ---- Groq LLM ----
# Support either env var name so existing deployments (GROQ_API_KEY1) and the
# conventional name (GROQ_API_KEY, used internally by langchain_groq) both work.
GROQ_API_KEY1 = (os.environ.get("GROQ_API_KEY1") or os.environ.get("GROQ_API_KEY") or "").strip().strip('"').strip("'") or None

# logs mein sirf key ki jhalak dikhao (poori key kabhi print nahi hoti), taaki pata chale kaunsi key load hui
if GROQ_API_KEY1:
    print(f"[config] Groq key loaded: {GROQ_API_KEY1[:4]}...{GROQ_API_KEY1[-4:]} (length {len(GROQ_API_KEY1)})", flush=True)
else:
    print("[config] Groq key NOT set", flush=True)
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")  # llama-3.3-70b-versatile deprecated by Groq (2026-06-17)
GROQ_VISION_MODEL = os.environ.get("GROQ_VISION_MODEL", "qwen/qwen3.6-27b")

# ---- Sandbox execution ----
TLE_THRESHOLD_SECONDS = float(os.environ.get("TLE_THRESHOLD_SECONDS", "3.0"))
SANDBOX_TIMEOUT_SECONDS = float(os.environ.get("SANDBOX_TIMEOUT_SECONDS", "5.0"))

# ---- Persistent store ----
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORE_PATH = os.environ.get("STORE_PATH", os.path.join(_BASE_DIR, "data", "progress.json"))

SUPPORTED_LANGUAGES = ["python", "javascript", "java", "cpp"]
EXPLANATION_LEVELS = ["Beginner", "Intermediate", "Expert"]

# ---- Judge0 (real execution for JavaScript, C++, and Java; optionally Python too) ----
# Default: the free public Judge0 CE instance (ce.judge0.com) - no key
# required, community rate limits apply, fine for a hackathon/demo workload.
# Set JUDGE0_RAPIDAPI_KEY to switch to the RapidAPI-hosted instance instead
# (its own free tier, higher limits) - see README for setup steps.
JUDGE0_RAPIDAPI_KEY = os.environ.get("JUDGE0_RAPIDAPI_KEY", "")
JUDGE0_BASE_URL = (
    "https://judge0-ce.p.rapidapi.com"
    if JUDGE0_RAPIDAPI_KEY
    else "https://ce.judge0.com"
)
JUDGE0_TIMEOUT_SECONDS = float(os.environ.get("JUDGE0_TIMEOUT_SECONDS", "10.0"))

# Which engine handles Python specifically:
#   "local"  (default) - the existing subprocess sandbox. Fast, free, no
#             network dependency - safest choice for a live demo.
#   "judge0" - routes Python through Judge0 too, for full engine parity with
#             C++/Java. Adds network latency + a dependency on Judge0 uptime.
PYTHON_EXECUTION_ENGINE = os.environ.get("PYTHON_EXECUTION_ENGINE", "local").strip().lower()

# ---- Evaluation knobs (used by evals/, safe defaults for the app) ----
# Empty = every call keeps its own default temperature. Set e.g. "0" to make
# the LLM passes as repeatable as the API allows when measuring run-to-run variance.
LLM_TEMPERATURE_OVERRIDE = os.environ.get("CM_LLM_TEMPERATURE", "").strip()

# "1" (default) = submitted code is wrapped in tags and marked as untrusted
# before it goes to the LLM, so comments inside it can't pose as instructions.
# Set "0" only to measure the old behaviour in the prompt-injection eval.
PROMPT_HARDENING = os.environ.get("CM_PROMPT_HARDENING", "1").strip() != "0"
