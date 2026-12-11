# 🧑‍💻 CodeMentor PRO

**My personal, execution-verified coding coach — it proves your code actually runs before it tells you what's wrong with it.**

![Python](https://img.shields.io/badge/python-3.x-blue)
![UI](https://img.shields.io/badge/UI-Gradio-orange)
![LLM](https://img.shields.io/badge/LLM-Groq-f55036)
![Execution](https://img.shields.io/badge/execution-local%20sandbox%20%2B%20Judge0%20CE-2ea44f)
![Memory](https://img.shields.io/badge/memory-ChromaDB-7952b3)
![License](https://img.shields.io/badge/license-TBD-lightgrey)

🔗 **Repo:** [github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer](https://github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer)
🚀 **Live demo:** [huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO](https://huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO?logs=container)

> Paste in your code and get a plan you can approve first. Then you get an explanation matched to your skill level, real error checking (not guesses), a cleanup diff, an optimization review, learning resources for your topic, and a running record of the mistakes you keep making — all in one Gradio app.

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Problem Statement](#2-problem-statement)
3. [Features](#3-features)
   - [3.1 Plan → Approve Workflow](#31-plan--approve-workflow-human-in-the-loop)
   - [3.2 Level-Adaptive Explanations](#32-level-adaptive-explanations)
   - [3.3 Screenshot-to-Code OCR](#33-screenshot-to-code-ocr)
   - [3.4 Execution-Verified, Multi-Language Error Detection](#34-execution-verified-multi-language-error-detection)
   - [3.5 Logic-Preserving Cleanup + Equivalence Verification](#35-logic-preserving-cleanup--equivalence-verification)
   - [3.6 Optimization Review with Measured Benchmarks](#36-optimization-review-with-measured-benchmarks)
   - [3.7 Topic-Aware Documentation & Resource Search](#37-topic-aware-documentation--resource-search)
   - [3.8 Persistent Weakness Tracking](#38-persistent-weakness-tracking)
   - [3.9 Skill Dashboard](#39-skill-dashboard)
   - [3.10 Context-Aware Follow-Up Chat](#310-context-aware-follow-up-chat)
   - [3.11 Downloadable Session Report](#311-downloadable-session-report)
   - [3.12 Demo video](#312-Demo-video)
   - [3.13 Dashboard v2 & new tools](#313-dashboard-v2--new-tools)
4. [Installation](#4-installation)
5. [Usage Guide](#5-usage-guide)
6. [Technical Design & Architecture](#6-technical-design--architecture)
7. [Contributing](#7-contributing)
8. [License & Acknowledgments](#8-license--acknowledgments)

---

## 1. Introduction

I built CodeMentor PRO as a single-page [Gradio](https://gradio.app) app around one idea I kept coming back to: **a code mentor shouldn't guess.** Most AI "explain my code" tools do everything through a language model's imagination — even deciding whether your code runs at all. I didn't want that. So when it's possible, CodeMentor PRO actually *runs* your code (locally for Python, remotely through [Judge0](https://ce.judge0.com) for JavaScript, Java, and C++) before it tells you whether there's a syntax error, a crash, or a performance problem. And when real execution isn't available, it says so plainly instead of quietly passing off a guess as fact.

You can try the live version here: **[CodeMentor PRO on Hugging Face Spaces](https://huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO?logs=container)**, or grab the code from **[my GitHub repo](https://github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer)** and run it yourself.

The app has three tabs:

- **Analyze Code** — paste or screenshot a snippet, see what the mentor is about to do, approve it, and get a full breakdown: explanation, error detection, cleanup diff, optimization review, documentation lookups, and further-learning resources.
- **Chat / Follow-up** — ask follow-up questions about whatever you last analyzed. The mentor remembers the code, language, and explanation level you were using.
- **My Progress** — a dashboard of your submission history: an error table by language, a skill breakdown chart, and a plain summary of your weakest area.

I made this for people who want to actually get better at coding, not just get an AI to tell them their code is fine. That's self-taught developers, CS students working through algorithms and data structures, bootcamp learners prepping for interviews, and anyone who wants to check whether an "AI mentor" pitch actually holds up once you look under the hood.

## 2. Problem Statement

Three gaps pushed me to build this, and you can see each one directly in the code:

**1. LLM-only code tools can't tell you if your code actually works — they can only guess.** A language model reading a snippet has no way to know if a loop will hang, an index will go out of bounds, or a variable is undefined until the code actually runs. I fixed this by running code through real interpreters and compilers whenever one's available (`sandbox.py`, `judge0.py`), and by clearly labeling any result that *wasn't* checked this way (`error_detector.py`'s `verified_by_execution` flag and its "⚠️ Real execution unavailable this run" message). I wanted the difference between "I ran this and it timed out" and "I think this loop might be slow" to stay clear the whole way through, instead of getting blurred into one confident-sounding answer.

**2. One explanation style doesn't work for both a beginner and a senior engineer.** A learner needs a plain, line-by-line walkthrough with one clear analogy. An experienced developer needs notes on architecture and complexity, not an explanation of what a `for` loop is. I built three `LEVEL_PROMPTS` in `prompts.py` (Beginner / Intermediate / Expert) specifically so the mentor doesn't end up being either condescending or confusing, depending on who's using it.

**3. Learners don't get a lasting picture of their own recurring mistakes.** Most code-review tools judge each submission on its own and forget it right after. I made CodeMentor PRO save every submission's error profile (`store.record_submission`) to a persistent [ChromaDB](https://www.trychroma.com/) store. Once there's enough history for a language, it tells you plainly — in percentages — whether syntax, logic, or performance is your actual weak spot, instead of leaving you to notice the pattern yourself.

## 3. Features

I'm describing each feature below exactly as I built it, with a real example of what it outputs (the JSON/text shapes defined in `prompts.py` and `error_detector.py`), so you can see what the app actually produces rather than a sales pitch for it.

### 3.1 Plan → Approve Workflow (human-in-the-loop)

Before any real analysis runs — before a single execution call or extra LLM request — the app calls `generate_plan()` and shows you what it's about to do. You then choose **Approve & Run Analysis** or **Cancel**. I added this step so that a full analysis (which involves several LLM calls and possibly a remote Judge0 run) is always something you chose on purpose, not something that fires the moment you stop typing.

*Example plan output (from `PLAN_PROMPT`'s defined shape):*

```json
{
  "steps": [
    "Run sandbox for errors",
    "Cleanup pass",
    "Optimization pass",
    "Doc search"
  ],
  "estimated_focus": "Checking whether the loop bound skips the last element"
}
```

### 3.2 Level-Adaptive Explanations

Every snippet is explained at one of three levels you pick from a dropdown (`SUPPORTED_LANGUAGES` / `EXPLANATION_LEVELS`, defined in `config.py`):

| Level | What it does | What it skips on purpose |
|---|---|---|
| **Beginner** | Explains what *every line* does in plain language, anchored to one everyday analogy (cooking, a library, etc.) | Big-O notation and jargon-heavy explanations |
| **Intermediate** | Groups code into logical blocks, names CS concepts (recursion, hashing) where relevant, uses a more technical analogy (e.g. cache ↔ cheat sheet), mentions Big-O briefly | Basic beginner-level, line-by-line mechanics |
| **Expert** | A senior-engineer style review: architecture decisions, exact time/space complexity, subtle correctness issues (race conditions, memory leaks) | Basic mechanics entirely |

*Example — a Beginner-level breakdown of a small buggy function (`find_max`), following the exact schema every level returns (`JSON_OUTPUT_INSTRUCTIONS` in `prompts.py`):*

```json
{
  "breakdown": [
    {"line_or_block": "def find_max(nums):", "explanation": "Starts a recipe called find_max that takes a list of numbers and will hand back the biggest one."},
    {"line_or_block": "max_val = nums[0]", "explanation": "We start by assuming the very first number is the biggest — like tasting the first dish before comparing it to the rest."},
    {"line_or_block": "for i in range(1, len(nums) - 1):", "explanation": "We walk through the rest of the numbers one at a time, comparing each to our current favorite."},
    {"line_or_block": "if nums[i] > max_val: max_val = nums[i]", "explanation": "Whenever we find a bigger number, we swap it in as our new favorite."},
    {"line_or_block": "return max_val", "explanation": "Once we've gone through the list, we serve up the biggest number we found."}
  ],
  "analogy": "Like a judge at a baking contest tasting one entry at a time and only remembering the best one so far.",
  "bugs": [
    {"description": "The loop stops one index early, so the very last number in the list is never checked.", "concrete_fix": "Change range(1, len(nums) - 1) to range(1, len(nums))."}
  ]
}
```

This is exactly the kind of bug the *execution-verified* error detection (3.4) and the *logical-error* pass are built to catch, even though the code never crashes — it just silently returns the wrong answer sometimes.

### 3.3 Screenshot-to-Code OCR

Under an "📸 Or upload a code screenshot" accordion, you can upload an image instead of typing code. It goes to Groq's vision model (`GROQ_VISION_MODEL`, default `qwen/qwen3.6-27b`) through `call_groq_vision_ocr()`, which I told to transcribe *only* the visible code, keeping indentation and symbols, with no commentary or markdown fences added. The extracted text goes straight into the code box, and the app immediately shows a reminder — *"Code extracted — please review it before running analysis, OCR can misread characters."* — instead of silently trusting it.

### 3.4 Execution-Verified, Multi-Language Error Detection

This is the core engineering idea behind the whole project, so let me explain precisely how it works.

`error_detector.detect_errors()` calls a single dispatch point, `sandbox.execute_code()`, which routes by language:

| Language | Engine | Notes |
|---|---|---|
| Python | Local subprocess sandbox (default) | Runs with the *same* Python interpreter (`sys.executable`) in a temp file, with a configurable timeout (`SANDBOX_TIMEOUT_SECONDS`, default 5s) and a separate timeout threshold (`TLE_THRESHOLD_SECONDS`, default 3s) — a run can succeed but still get flagged as too slow. |
| JavaScript | Judge0 CE (Node.js 12.14.0) | Runs remotely — no local Node install needed. |
| Java | Judge0 CE (OpenJDK 13.0.1) | Runs remotely — no local JDK needed. |
| C++ | Judge0 CE (GCC 9.2.0) | Runs remotely — no local compiler needed. |

Because JS/Java/C++ code runs **remotely** through Judge0, you don't need Node, a JDK, or a C++ toolchain on your machine to get real, verified results for those three languages. Only Python needs a local interpreter, and that's the one already running the app.

I deliberately avoided Judge0's synchronous `wait=true` mode (Judge0's own docs say it doesn't scale well, and the free public instance rejects it outright). Instead, `judge0.py` submits the code, gets back a token, and checks in every second for up to about 15 tries. I base64-encode the source code and input before sending, as Judge0 recommends, so code with quotes, newlines, or unicode can't break the request.

**The honesty mechanism:** every `ExecutionResult` carries an `engine_failure` flag, which is `True` *only* when the execution engine itself couldn't be reached or used (network error, Judge0 rate limit, timeout while checking, or no engine set up for that language) — never when your code simply has a bug. `detect_errors()` uses this flag to decide what to tell you:

- If real execution happened → `verified_by_execution: true`, and the syntax/runtime/timeout results come straight from the interpreter or compiler.
- If it didn't → the app falls back to an LLM guess based on reading the code (`STATIC_ANALYSIS_PROMPT`), and for any language that normally has a real engine, it adds a clear warning: *"⚠️ Real execution unavailable this run (...) — showing an unverified static estimate instead."*

Logic errors (off-by-one mistakes, wrong bounds, bad edge cases — the kind of bug no compiler catches) are always checked separately through `LOGICAL_ERROR_PROMPT`, but only if no syntax error was already found.

*Example — running the same `find_max` snippet through Python's local sandbox:*

```json
{
  "syntax": {"found": false, "message": ""},
  "runtime": {"found": false, "message": ""},
  "tle": {"found": false, "message": "", "runtime_seconds": 0.031},
  "logical": {
    "found": true,
    "issues": [
      {"description": "range(1, len(nums) - 1) excludes the last index, so the true maximum can be silently missed if it's the last element.", "suggested_fix": "Use range(1, len(nums)) instead."}
    ]
  },
  "weakness_note": "Not enough history yet for python to determine a weakness pattern.",
  "verified_by_execution": true
}
```

The code runs cleanly (no syntax, runtime, or timeout issue — it's a *silent* logic bug), which is exactly the kind of thing a purely static LLM read might have missed and called "no errors found." Running the code first, then checking the logic on top, is what catches this.

### 3.5 Logic-Preserving Cleanup + Equivalence Verification

`cleanup_code()` (through `CLEANUP_PROMPT`) is told to change *only* naming, indentation, and structure — never the logic — and returns a `cleaned_code` string plus a bullet list of `changes_made`. The app then builds a real unified diff (`difflib.unified_diff`) between your original and the cleaned version, so you see exactly what changed, line by line.

For Python, I didn't just trust the "don't change the logic" instruction — I made the app check it. `sandbox.verify_fix_equivalence()` actually *runs both versions* with the same input and compares the output. If they match, you see *"✅ Verified by execution: cleaned code produces identical output to the original."* If they don't match, you get a clear warning to review the cleaned version yourself, instead of a silent assumption that the LLM followed the rules correctly.

*Example diff for `find_max` (just renames, logic untouched):*

```diff
--- original
+++ cleaned
@@ -1,5 +1,5 @@
-def find_max(nums):
-    max_val = nums[0]
-    for i in range(1, len(nums) - 1):
-        if nums[i] > max_val:
-            max_val = nums[i]
-    return max_val
+def find_max(numbers):
+    current_max = numbers[0]
+    for index in range(1, len(numbers) - 1):
+        if numbers[index] > current_max:
+            current_max = numbers[index]
+    return current_max
```

**Changes made:** renamed `nums` → `numbers`, `max_val` → `current_max`, `i` → `index`.

### 3.6 Optimization Review with Measured Benchmarks

`suggest_optimal_solution()` (through `OPTIMIZATION_PROMPT`) has to report time/space complexity, the data structures used, and the algorithm pattern **every time** — even when nothing needs to change. If a better approach exists, it gives the improved code and explains why. If not, it has to justify why the current approach is already optimal, instead of just saying "looks fine."

For Python, if an improved version is suggested, I take it further than complexity theory — `sandbox.benchmark_two_versions()` actually runs both the original and the suggested code and reports the real wall-clock time and a calculated speedup.

*Example — `find_max` is already optimal, so the mentor has to explain why:*

```json
{
  "current_complexity": {"time": "O(n)", "space": "O(1)"},
  "data_structures_used": ["array"],
  "algorithm_pattern": "linear scan",
  "has_better_approach": false,
  "suggested_code": "",
  "suggested_complexity": {"time": "", "space": ""},
  "explanation": "O(n) is optimal here because every element must be read at least once to guarantee the true maximum is found."
}
```

*If a better approach did exist and Python benchmarking ran, the app would add a line like:*
`**Measured runtime** — original: 0.842s (ok), suggested: 0.091s (ok)` followed by `🚀 Speedup: 9.25x` — real measured numbers, not an LLM's estimate of how much faster something "should" be.

### 3.7 Topic-Aware Documentation & Resource Search

I built two related but separate search features, both on a [LangGraph](https://langchain-ai.github.io/langgraph/) ReAct agent (`create_react_agent`) connected to a DuckDuckGo search tool and backed by `ChatGroq`:

- **Documentation lookup** (`search_documentation`) — reads your code's `import`/`from` lines with a regex, filters out a fixed list of common standard-library modules (`os`, `sys`, `json`, `re`, `math`, `time`, `random`, `collections`, `itertools`, `functools`, `typing`, `datetime`, `string`, `copy`), and for each library it doesn't recognize, asks the agent to find and summarize its official docs in 2–3 sentences, plus the most relevant API for a typical snippet. If your code has no unusual imports, it correctly says *"No unfamiliar libraries detected — nothing to look up"* instead of searching just for the sake of it.
- **Further resources** (`find_resources`) — first calls `extract_code_topic()` (through `TOPIC_EXTRACTION_PROMPT`) to name the actual algorithm or concept your code implements (e.g. *"Dijkstra's Shortest Path Algorithm"*, *"Two Pointer Technique"*) rather than just the language name. Then it runs a video-focused search (`site:youtube.com`) followed by an article search (`site:geeksforgeeks.org OR site:realpython.com OR docs`), skipping any URL the video search already found.

Both paths return structured citations — `title`, `url`, a trimmed `snippet`, and, for YouTube links, an auto-generated thumbnail — shown as clickable cards in the UI.

*Example — for `find_max`, topic extraction would reasonably find something like `"Linear Scan for Maximum Value"`, and resource search would return a small set of citation cards shaped like this (URLs are just examples — real ones are pulled live when the app runs):*

```json
{
  "topic": "Linear Scan for Maximum Value",
  "citations": [
    {"title": "<video/article title>", "url": "<result URL>", "snippet": "<first ~160 characters of the result>", "thumbnail": "<YouTube thumbnail URL, if applicable>"}
  ],
  "ok": true
}
```

### 3.8 Persistent Weakness Tracking

Every submission you analyze — language, whether it had a syntax error, a logic error, and/or a timeout — gets saved to a persistent [ChromaDB](https://www.trychroma.com/) collection (`store.record_submission`), keyed by a UUID with metadata (`language`, `syntax_error`, `logical_error`, `tle`, `date`) and an embedding of the code (via `sentence-transformers/all-MiniLM-L6-v2`, wrapped by `langchain_huggingface.HuggingFaceEmbeddings`).

Once you have at least two submissions in a given language, `get_weakness_note()` counts how many of your errors fell into each category and tells you which one is highest, as a percentage: *"Across 7 python submissions, 57% of your errors are Logical errors. Focus on this."* With fewer than two submissions, it says so plainly instead of guessing from too little data. With zero errors in your history, it congratulates you on a clean record instead.

> **A note on where this could go next:** I set up the collection with `hnsw:space: cosine` and store an embedding for every submission, but right now the weakness-lookup and dashboard logic reads submissions back by metadata filtering (`collection.get(where=...)`), not a vector similarity search. The embeddings are there and ready for a future "show me submissions similar to this one" feature — see the [roadmap discussion](#7-contributing) for where I'd take that next — but I haven't built that specific piece yet.

### 3.9 Skill Dashboard

The **My Progress** tab (backed by one combined read, `get_progress_snapshot()`, so I'm not hitting the database over and over) shows three views built from the same submission history:

1. A **revision table** — one row per language, with columns Submissions / Syntax Errors / Logical Errors / TLE Count / Last Seen.
2. A **skill breakdown donut chart** (Plotly, `go.Pie`) — three categories, *Syntax Mastery*, *Logic Mastery*, *Performance Mastery*, each worked out as `total submissions − error count in that category`, with the largest slice pulled out visually.
3. A **plain summary** naming your single weakest category, or celebrating a clean record if you have one.

*Example revision table:*

| Language | Submissions | Syntax Errors | Logical Errors | TLE Count | Last Seen |
|---|---|---|---|---|---|
| python | 7 | 0 | 4 | 1 | 2026-07-08 |
| javascript | 2 | 1 | 0 | 0 | 2026-07-05 |

### 3.10 Context-Aware Follow-Up Chat

The **Chat / Follow-up** tab lets you keep asking questions about whatever you most recently analyzed. The system prompt (`FOLLOWUP_SYSTEM_PROMPT_TEMPLATE`) rebuilds itself for every message with your last-used explanation level, language, and exact code snippet baked in, so a question like *"why did you suggest that fix?"* has real context behind it instead of starting from zero. Until you've run at least one analysis, the chatbot asks you to do that first instead of pretending to answer without any context.

### 3.11 Downloadable Session Report

Every finished analysis gets bundled into a single Markdown report (`build_session_report`) with the original code, explanation, analogy, error/weakness review, cleanup diff, optimization review, documentation findings, and further resources — saved to a temp file and offered as a direct download. If the report fails to generate for any reason, the app shows a warning without blocking the rest of your results from displaying.
### 3.12 Demo video


https://github.com/user-attachments/assets/a4fd6329-2690-4037-9389-8ff9bd34bde8


Quality is blur because original screen recording was very large. i've compressed it 3x times to get fit in readme.

### 3.13 Dashboard v2 & new tools

**Statistics fixes** (`store.py`, `error_detector.py`)
- Runtime errors are now recorded. Before, a submission that crashed counted as clean.
- Each record notes whether it was **verified by real execution** or only an LLM estimate. Each record also gets a timestamp.
- Skill mastery is now a real rate: the % of submissions without each error type. The old pie compared counts with each other, so it always showed about 33% each, even with no data. Now an empty history shows an empty state.
- Stats refresh on page load, when you open the tab, and after every analysis. Before, they were computed once, when the server started.
- Older records without the new fields still count correctly.

**New dashboard** (My Progress)
- KPI tiles: submissions, clean rate, verified share, day streak, top language and weakest area.
- Activity chart (last 14 days, clean vs with issues).
- Revision table with Clean % and Runtime columns.
- Recent submissions list.
- Trend line in the summary.
- **Export CSV** of your full history.

**New tools**
- **▶️ Run with your own input:** run the code with custom stdin, optionally with expected output. You get a line-by-line pass/fail diff. This uses the same local sandbox and Judge0 engines, and runs are not recorded as submissions.
- **🧠 Similar past code:** semantic search over your saved submissions (ChromaDB embeddings). Shows similar code you wrote before and the mistakes it had.
- **📏 Code metrics:** instant static metrics (lines, functions, loops, nesting depth, McCabe complexity with an A–D rating, and hints). Exact for Python through `ast`; a heuristic for JS, Java and C++.
- **🎯 Practice coach:** an AI-generated exercise that trains your weakest error type. **Load starter code** puts the skeleton in the editor.

## 4. Installation

### Prerequisites

- **Python 3.x** — I haven't pinned a specific minimum version in `requirements.txt` or anywhere else, so any reasonably current Python 3 interpreter should work. I'll pin an exact floor once I've settled on a tested baseline.
- **A Groq API key** — needed for every LLM-backed feature. Get one at [console.groq.com](https://console.groq.com).
- **`git`**, to clone the repository.
- **No local Node.js, JDK, or C++ toolchain needed** — JavaScript, Java, and C++ execution happens remotely through Judge0 (see [3.4](#34-execution-verified-multi-language-error-detection)). Only Python execution is local, and it reuses the interpreter already running the app.
- *(Optional)* A [RapidAPI](https://rapidapi.com/judge0-official/api/judge0-ce) key for the RapidAPI-hosted Judge0 instance, if you want higher rate limits than the free public `ce.judge0.com` instance.

Don't want to set any of this up locally? I've already deployed it here: **[CodeMentor PRO — Live Demo](https://huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO?logs=container)**.

### Step-by-step setup

```bash
# 1. Clone the repository
git clone https://github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer.git
cd CodeMentor-PRO-Adaptive-Code-Explainer

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

**Expected output:** `pip` will resolve and install `groq`, `langchain`, `langchain-community`, `langchain-groq`, `langchain-huggingface`, `duckduckgo-search`, `ddgs`, `gradio`, `chromadb`, `sentence-transformers`, `langgraph`, `matplotlib`, `pandas`, `plotly`, `python-dotenv`, and `requests` (the exact contents of `requirements.txt`). This takes a few minutes the first time — `sentence-transformers` and `chromadb` pull in fairly large ML dependencies.

### Configure environment variables

Create a `.env` file in the project root (loaded automatically at startup through `python-dotenv`'s `load_dotenv()` in `config.py`):

```bash
# Required
GROQ_API_KEY1=gsk_your_key_here

# Optional — all have working defaults, only set what you want to change
# GROQ_MODEL=openai/gpt-oss-120b
# GROQ_VISION_MODEL=qwen/qwen3.6-27b
# JUDGE0_RAPIDAPI_KEY=your_rapidapi_key_here
# PYTHON_EXECUTION_ENGINE=local            # or "judge0" to route Python through Judge0 too
# TLE_THRESHOLD_SECONDS=3.0
# SANDBOX_TIMEOUT_SECONDS=5.0
# JUDGE0_TIMEOUT_SECONDS=10.0
# STORE_PATH=./data/progress.json
```

> ⚠️ **Note the exact variable name:** the app reads `GROQ_API_KEY1`, not the more usual `GROQ_API_KEY`. This tripped me up on my own first run — if the app says the LLM isn't configured, check this first.

You don't need to create the `data/` folder yourself — it's created automatically the first time you import the app (`os.makedirs(_db_dir, exist_ok=True)` in `store.py`), and the embedding model (`all-MiniLM-L6-v2`) downloads automatically from Hugging Face on first run. That means your very first launch needs internet access and will take a bit longer than the ones after it.

### Run it

```bash
python app.py
```

**Expected output:** Gradio's standard startup log, ending with a local URL — by default something like:

```
Running on local URL:  http://127.0.0.1:7860
```

Open that URL in a browser to reach the three-tab UI described in [Section 3](#3-features). `app.py` calls `demo.launch()` with no arguments, so this is just Gradio's default local-only behavior — no `share=True` public link, and no custom `server_name`/`server_port`, so the host and port will follow whatever your installed Gradio version defaults to.

## 5. Usage Guide

> The examples below show the exact output *shapes* each part of the app returns (as defined in `prompts.py` and `error_detector.py`), filled in with sample values so you can see the full pipeline end-to-end. The LLM's actual wording will vary between runs — the JSON/text *shape* is what's guaranteed, not the exact sentences.

### 5.1 Analyzing a snippet

1. Open the **Analyze Code** tab.
2. Paste code into the text box, or open **"📸 Or upload a code screenshot"** and click **Extract Code from Image** to OCR it in instead (the app will remind you to review the result).
3. Pick a **Language** (`python`, `javascript`, `java`, or `cpp`) and an **Explanation level** (`Beginner`, `Intermediate`, or `Expert`).
4. Click **1. Preview Plan**. You'll see a short bullet list of what's about to run, and a choice between "Approve & Run Analysis" and "Cancel" — nothing else happens until you approve.
5. Click **✅ Approve & Run Analysis**. A progress bar walks through named stages — *Explaining code… → Detecting errors & weaknesses… → Cleaning up code… → Checking for a better approach… → Searching documentation… → Identifying core topic… → Finding resources… → Done!*
6. Results show up in seven accordion panels: **Breakdown** (open by default), **Analogy**, **Errors & Weakness Review** (open by default), **Cleanup Diff**, **Optimal Solution**, **Documentation Findings**, and **Further Resources**.
7. A **Download session report** file appears with the full write-up as a single Markdown file.

**Walkthrough example.** Paste this intentionally-buggy snippet, choosing `python` and `Beginner`:

```python
def find_max(nums):
    max_val = nums[0]
    for i in range(1, len(nums) - 1):
        if nums[i] > max_val:
            max_val = nums[i]
    return max_val
```

Here's what you'd see across the panels (illustrative, following each module's real output shape):

- **Breakdown / Analogy** — the line-by-line walkthrough and baking-contest analogy shown in [3.2](#32-level-adaptive-explanations).
- **Errors & Weakness Review** — since the code runs cleanly but silently returns the wrong answer when the maximum is the last element, you'd see `✅ No syntax/runtime/TLE issues` alongside `🟡 Logical issue: range(1, len(nums) - 1) excludes the last index...`, plus a weakness note (on your first submission, this reads *"Not enough history yet for python..."*), and *no* "unverified estimate" warning, since Python ran locally and was genuinely verified.
- **Cleanup Diff** — the cosmetic rename diff from [3.5](#35-logic-preserving-cleanup--equivalence-verification), plus *"✅ Verified by execution: cleaned code produces identical output to the original."*
- **Optimal Solution** — `O(n)` time / `O(1)` space, "linear scan," and the optimality explanation from [3.6](#36-optimization-review-with-measured-benchmarks) (no suggested rewrite, since it's already optimal).
- **Documentation Findings** — *"No unfamiliar libraries detected — nothing to look up"* (no non-standard imports in this snippet).
- **Further Resources** — citation cards for a topic like *"Linear Scan for Maximum Value"*, per [3.7](#37-topic-aware-documentation--resource-search).

### 5.2 Following up in chat

After an analysis runs, switch to **Chat / Follow-up**. The greeting updates to mention your last language and level. Try asking something like:

> *"Why did you say the loop should go to len(nums) instead of len(nums) - 1?"*

The reply is generated with your exact snippet, language, and level baked into the system prompt, so it can answer specifically instead of generically.

### 5.3 Checking your progress

Open **My Progress** and click **🔄 Refresh** any time to pull the latest data. You'll see the revision table, the skill donut chart, and a one-line summary like:

> 📊 **Summary:** 9 submissions across **javascript, python**. Your most frequent issue type is **Logical** (4 occurrences). Focus your next few practice sessions there for the fastest improvement.

## 6. Technical Design & Architecture

### 6.1 Stack

| Layer | Technology | Where |
|---|---|---|
| UI | Gradio `Blocks`, 3 tabs | `app.py` |
| LLM inference | Groq API (`groq` SDK, direct calls) | `llm.py` |
| Agent orchestration | LangGraph `create_react_agent`, LangChain `ChatGroq` + `DuckDuckGoSearchRun` | `agent.py` |
| Web search | `ddgs` (direct) for structured citations | `agent.py` |
| Local execution | Python `subprocess`, stdlib `compile()` for syntax pre-check | `sandbox.py` |
| Remote execution | Judge0 CE REST API (`requests`) | `judge0.py` |
| Persistence / memory | ChromaDB `PersistentClient` + `HuggingFaceEmbeddings` (`all-MiniLM-L6-v2`) | `store.py` |
| Visualization | Plotly (`go.Pie`) for the skill chart | `store.py` |
| Config | `python-dotenv` + `os.environ` | `config.py` |

`requirements.txt` also lists `matplotlib` and `pandas`. I import `matplotlib` in `store.py` (with the `Agg` backend set), but I actually built the skill chart with Plotly, not `pyplot` — that's probably left over from an earlier version of the charting, or something else needs it; I honestly can't tell you its exact remaining role right now. `pandas` isn't directly imported anywhere in my code either — it's most likely a dependency of something else (like `gr.Dataframe` or `chromadb`) rather than something I call directly.

### 6.2 Data flow — the "Approve & Run Analysis" pipeline

```mermaid
flowchart TD
    A[User pastes code or extracts via OCR] --> B["1. Preview Plan\n(generate_plan)"]
    B --> C{User approves?}
    C -- Cancel --> A
    C -- Approve --> D[Full analysis pipeline]

    D --> E["generate_breakdown()\nlevel-adaptive explanation"]
    D --> F["detect_errors()"]
    D --> G["cleanup_code()"]
    D --> H["suggest_optimal_solution()"]
    D --> I["search_documentation()"]
    D --> J["extract_code_topic() + find_resources()"]

    F --> K["execute_code() dispatch"]
    K -- "python, engine=local" --> L[run_python_sandboxed]
    K -- "javascript / java / cpp" --> M[run_via_judge0]
    K -- "engine_failure=True" --> N["LLM static estimate\n(STATIC_ANALYSIS_PROMPT)"]
    F --> O["record_submission()\n→ ChromaDB"]
    O --> P["get_weakness_note()"]

    G -- "language == python" --> Q["verify_fix_equivalence()\nruns both versions, compares stdout"]
    H -- "has_better_approach & language == python" --> R["benchmark_two_versions()\nmeasures real runtime + speedup"]

    D --> S["build_session_report()\n→ downloadable .md"]
    D --> T[Results rendered in 7 accordions]
```

### 6.3 Module responsibilities

| File | Responsibility |
|---|---|
| `app.py` | Gradio UI: 3 tabs, all event wiring, the `_safe_call` error boundary, citation-card HTML rendering, session report assembly |
| `agent.py` | LangGraph ReAct documentation-search agent, import-based library detection, topic extraction, resource finding |
| `llm.py` | Groq API wrapper — text, multi-turn chat, JSON-mode (with fallback parsing), and vision-OCR calls |
| `prompts.py` | Every system prompt and every JSON output contract, centralized in one place |
| `error_detector.py` | Orchestrates execution-first error detection with an honest LLM-static fallback; records each submission |
| `sandbox.py` | Local Python subprocess execution, the `execute_code` dispatch point, benchmarking, and fix-equivalence verification |
| `judge0.py` | Remote execution client for JS/Java/C++ (and optionally Python) via the Judge0 CE API — submit-then-poll, base64-encoded payloads |
| `store.py` | ChromaDB persistence, revision table, Plotly skill chart, and summary text generation |
| `config.py` | Centralized environment variable loading and defaults |
| `requirements.txt` | Python dependency manifest |

### 6.4 Design choices worth calling out

- **`engine_failure` as its own signal.** `ExecutionResult.engine_failure` clearly separates "the tool couldn't check" from "the code is wrong," which is what keeps my fallback-to-static-estimate path honest instead of silently worse.
- **`_safe_call` limits the blast radius.** Every LLM/execution call in `app.py` is wrapped so `LLMNotConfiguredError` (missing API key) is told apart from a generic failure, and neither one ever shows a raw Python traceback in the UI.
- **JSON contracts live in one file.** Every prompt in `prompts.py` defines its exact expected output shape right there, and `llm.call_groq_json` enforces JSON mode plus a fallback parser (stripping stray markdown fences), so a broken response falls back to an empty result instead of crashing the app.
- **Checking, not just claiming, wherever I can.** Cleanup equivalence and optimization speedups aren't just asserted by the LLM — for Python, I independently confirm them by actually running the code (see 3.5 and 3.6).

## 7. Contributing

If you want to contribute, fork the repo from **[github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer](https://github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer)** and follow along below.

### Development setup

```bash
git clone <your-fork-url>
cd CodeMentor-PRO-Adaptive-Code-Explainer
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python app.py
```

I haven't added a `.env.example` file yet, so create your `.env` manually using the variable list in [Section 4](#4-installation) — adding a checked-in `.env.example` (with placeholder values only) would make a good first contribution.

### Coding conventions I've used in this codebase

Please follow the patterns I've already put in place rather than introducing new ones for the same problem:

- **Module-level docstrings** that explain *why*, not just *what* (see the top of any file in this repo for the tone and level of detail I'm going for).
- **`dataclass` for structured results** — `ExecutionResult` in `sandbox.py` is the pattern to follow for any new structured return type.
- **Keep prompts and their JSON contracts in `prompts.py`**, not scattered inline in `agent.py` or `app.py`.
- **Route all LLM/execution calls through `_safe_call`-style wrapping** in the UI layer — new features should never let an exception reach Gradio as a raw traceback.
- **Keep the `engine_failure` distinction** for any new execution engine — code bugs and infrastructure failures need to stay distinguishable to the caller.

### How to extend common areas

- **Add a new language:** add it to `SUPPORTED_LANGUAGES` in `config.py`, and — if Judge0 supports it — add its language ID to `LANGUAGE_IDS` in `judge0.py`. `STATIC_ANALYSIS_PROMPT` is already language-agnostic, so the LLM fallback path needs no changes.
- **Add a new explanation level:** add a prompt to `LEVEL_PROMPTS` in `prompts.py` and to `EXPLANATION_LEVELS` in `config.py`.
- **Add a new analysis pass:** define its prompt and JSON contract in `prompts.py`, add a thin wrapper in `agent.py` (mirroring `generate_plan`/`cleanup_code`), then wire it into `on_approve_run` in `app.py` with a new `progress()` stage and accordion.

### Testing

I haven't written an automated test suite yet. If you want to help, the best places to start, given their clear input/output shapes, are: `judge0.py`'s status-code mapping (`_STATUS_*` constants → `ExecutionResult`), `sandbox.py`'s timeout threshold logic, and `store.py`'s aggregation functions (`_build_revision_table`, `_build_skill_pie_chart`, `_build_skill_summary`). All of these are pure-ish functions over metadata, so they're easy to unit test without needing a live Groq or Judge0 connection.

### Pull request process

1. Fork the repo and branch from `main` (e.g. `feature/add-rust-support`).
2. Keep changes scoped — if a PR changes a prompt's JSON contract in `prompts.py`, say so clearly in the description, since UI code in `app.py` reads specific keys and a schema change elsewhere is a breaking change.
3. Confirm the app still boots with `python app.py` and that `.env` values (especially `GROQ_API_KEY1`) are never committed.
4. Open the PR with a description of what changed and why, and link any related issue.

I haven't set up branch protection rules, required reviewers, or CI checks yet — until those exist, treat the steps above as the working standard. Adding CI (even a simple lint + import-check workflow) would be a good early contribution.

## 8. License & Acknowledgments

### License

I haven't added a LICENSE file yet, so the project doesn't have a declared license right now. I'll add one (probably MIT or Apache-2.0) before treating this as properly open source, and I'll update the badge at the top of this README once I do.

### Acknowledgments

CodeMentor PRO is built on top of, and I'm grateful to:

- **[Groq](https://groq.com)** — LLM inference (explanations, cleanup, optimization review, logical-error detection, vision OCR)
- **[Judge0 CE](https://ce.judge0.com)** — free, real code execution for JavaScript, Java, and C++
- **[LangChain](https://www.langchain.com/) / [LangGraph](https://langchain-ai.github.io/langgraph/)** — the ReAct documentation-search agent
- **[ChromaDB](https://www.trychroma.com/)** — persistent submission history and weakness memory
- **[Hugging Face `sentence-transformers`](https://www.sbert.net/)** (`all-MiniLM-L6-v2`) — code embeddings
- **[DuckDuckGo](https://duckduckgo.com) / `ddgs`** — web search for documentation and learning resources
- **[Gradio](https://gradio.app)** — the entire UI layer
- **[Plotly](https://plotly.com/python/)** — the skill breakdown chart

---

📎 **Repo:** [github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer](https://github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer)
📎 **Live demo:** [huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO](https://huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO?logs=container)

*I wrote this README straight from my own source files (`app.py`, `agent.py`, `llm.py`, `prompts.py`, `error_detector.py`, `sandbox.py`, `judge0.py`, `store.py`, `config.py`, `requirements.txt`), so every claim above traces back to actual code I wrote, not marketing description. A few specifics — exact Python version floor, license, default host/port, and test coverage — I couldn't confirm myself yet, so I've called them out inline above instead of guessing.*
