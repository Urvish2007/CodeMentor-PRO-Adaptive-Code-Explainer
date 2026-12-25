<div align="center">

<h1>🧑‍💻 CodeMentor PRO</h1>

<p><strong>An execution-verified, adaptive AI coding coach — it runs your code before it tells you what's wrong with it.</strong></p>

<p>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/UI-Gradio-F97316?style=for-the-badge&logo=gradio&logoColor=white" alt="Gradio"/>
  <img src="https://img.shields.io/badge/LLM-Groq-F55036?style=for-the-badge" alt="Groq"/>
  <img src="https://img.shields.io/badge/Agent-LangGraph-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white" alt="LangGraph"/>
  <img src="https://img.shields.io/badge/Execution-Sandbox_+_Judge0-2EA44F?style=for-the-badge" alt="Execution"/>
  <img src="https://img.shields.io/badge/Memory-ChromaDB-7952B3?style=for-the-badge" alt="ChromaDB"/>
  <img src="https://img.shields.io/badge/Charts-Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" alt="Plotly"/>
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="MIT"/>
</p>

<p>
  <a href="https://huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO"><b>🚀 Live Demo</b></a> ·
  <a href="#-getting-started"><b>⚙️ Run Locally</b></a> ·
  <a href="#-demo-video"><b>🎬 Demo Video</b></a> ·
  <a href="#-architecture"><b>🏗️ Architecture</b></a>
</p>

<p><em>Python · JavaScript · Java · C++ — Beginner to Expert</em></p>

</div>

---

## 📋 Table of Contents

- [🌟 The Idea](#-the-idea)
- [🎬 Demo Video](#-demo-video)
- [✨ Features at a Glance](#-features-at-a-glance)
- [👾 GitDiagram](#-gitdiagram)
- [🏗️ Architecture](#-architecture)
- [🔄 The Analysis Pipeline](#-the-analysis-pipeline)
- [⚙️ Execution Engine — Verified, Not Guessed](#️-execution-engine--verified-not-guessed)
- [🧠 Memory & Progress Dashboard](#-memory--progress-dashboard)
- [🧰 Developer Tools](#-developer-tools)
- [📏 Evaluation](#-evaluation)
- [🛠️ Tech Stack](#️-tech-stack)
- [📂 Project Structure](#-project-structure)
- [🚀 Getting Started](#-getting-started)
- [🔧 Configuration Reference](#-configuration-reference)
- [📖 Usage Guide](#-usage-guide)
- [🗺️ Roadmap](#️-roadmap)
- [🤝 Contributing](#-contributing)
- [📜 License & Acknowledgments](#-license--acknowledgments)

---

## 🌟 The Idea

Most "explain my code" tools ask a language model to *imagine* what your code does — even whether it runs at all. **CodeMentor PRO doesn't guess.**

1. **It runs your code first.** Python runs in a local sandbox; JavaScript, Java and C++ run remotely on Judge0. Syntax errors, crashes and time-limit problems come from a real interpreter or compiler.
2. **It's honest when it can't.** If no execution engine is reachable, the result is clearly labelled *unverified estimate* — never passed off as fact.
3. **It explains at your level.** Beginner (line by line, one analogy), Intermediate (concepts and Big-O) or Expert (architecture, exact complexity, subtle bugs).
4. **It remembers your mistakes.** Every analysis is stored in ChromaDB, so the dashboard shows your real weak spots — and the practice coach builds exercises that target them.
5. **You stay in control.** A plan is shown before anything runs; you approve it.

> Built for self-taught developers, CS students grinding DSA, bootcamp learners preparing for interviews — anyone who wants to actually get better, not just be told their code is fine.

---

## 🎬 Demo Video

<div align="center">

<!-- 🎥 Paste your demo video link or GitHub video attachment URL on the line below -->



<p><em>Full walkthrough: paste code → preview plan → approve → results → chat → progress dashboard</em></p>

</div>

---

## ✨ Features at a Glance

| | Feature | What it does |
|---|---|---|
| 🧭 | **Plan → Approve** | Shows what will run before any execution or extra LLM call; you approve or cancel |
| 🎚️ | **Level-adaptive explanations** | Beginner / Intermediate / Expert prompts with a line-by-line breakdown and an analogy |
| 📸 | **Screenshot → code (OCR)** | Groq vision model transcribes code from an image, then asks you to review it |
| 🐞 | **Execution-verified error detection** | Real syntax / runtime / TLE checks + an LLM logic-bug pass, with a `verified_by_execution` flag |
| 🧹 | **Logic-preserving cleanup** | Unified diff of naming/structure changes; for Python, both versions are run to prove identical output |
| ⚡ | **Optimization review + benchmark** | Complexity, data structures, pattern, a better approach — and for Python a *measured* speedup |
| 📚 | **Docs & resources** | LangGraph ReAct agent finds docs for unfamiliar imports and videos/articles for the detected topic |
| 💬 | **Context-aware chat** | Follow-up questions with your last code, language and level baked into the prompt |
| 📄 | **Session report** | The whole analysis as one downloadable Markdown file |
| ▶️ | **Run with your own input** | Custom stdin + optional expected output → line-by-line pass/fail diff |
| 🧠 | **Similar past code** | Semantic search over your history: similar code you wrote before and the mistakes it had |
| 📏 | **Code metrics** | Instant static metrics — lines, functions, nesting, McCabe complexity (A–D) and hints |
| 📊 | **Progress dashboard** | KPI tiles, skill mastery, 14-day activity, per-language history, recent submissions, CSV export |
| 🎯 | **Practice coach** | AI exercise that trains your weakest error type, with a starter skeleton loaded into the editor |

---

## 👾 GitDiagram

```mermaid
%% Generated by [https://gitdiagram.com/urvish2007/codementor-pro-adaptive-code-explainer](https://gitdiagram.com/urvish2007/codementor-pro-adaptive-code-explainer)
flowchart TD

subgraph group_review["Review"]
  node_web_app["Web app<br/>[app.py]"]
  node_submission_store[("Submission store<br/>[store.py]")]
  node_code_sandbox["Code sandbox<br/>[sandbox.py]"]
  node_judge0_adapter["Judge0 adapter<br/>[judge0.py]"]
  node_error_detector["Error detector<br/>[error_detector.py]"]
  node_prompt_templates["Prompt templates<br/>[prompts.py]"]
  node_llm_client["LLM client<br/>[llm.py]"]
end

subgraph group_practice_and_coaching["Practice and coaching"]
  node_practice_flows["Practice flows<br/>[practice.py]"]
  node_coding_agent["Coding agent<br/>[agent.py]"]
  node_usage_metrics["Usage metrics<br/>[metrics.py]"]
end

subgraph group_evaluation["Evaluation"]
  node_detector_evaluation_runner["Detector evaluation runner"]
  node_evaluation_utilities["Evaluation utilities<br/>[common.py]"]
  node_evaluation_gate["Evaluation gate<br/>[gate.py]"]
  node_injection_checks["Injection checks<br/>[injection.py]"]
  node_evaluation_metrics["Evaluation metrics<br/>[metrics.py]"]
  node_evaluation_report["Evaluation report<br/>[report.py]"]
  node_local_execution["Local execution<br/>[local_exec.py]"]
  node_label_verification["Label verification<br/>[verify_labels.py]"]
  node_dataset_builder["Dataset builder<br/>[build_dataset.py]"]
  node_code_mutations["Code mutations<br/>[mutations.py]"]
  node_judge_calibration["Judge calibration<br/>[calibrate.py]"]
  node_evaluation_checks["Evaluation checks<br/>[checks.py]"]
  node_judge_utilities["Judge utilities<br/>[common.py]"]
  node_judge_generation["Judge generation<br/>[generate.py]"]
  node_evaluation_judge["Evaluation judge<br/>[judge.py]"]
end

node_learner(("Learner"))

node_learner -->|"submits code"| node_web_app
node_web_app -->|"records submission"| node_submission_store
node_web_app -->|"tracks usage"| node_usage_metrics
node_web_app -->|"starts practice flow"| node_practice_flows
node_web_app -->|"executes code"| node_code_sandbox
node_web_app -->|"detects errors"| node_error_detector
node_web_app -->|"requests coaching"| node_llm_client
node_code_sandbox -->|"runs via Judge0"| node_judge0_adapter
node_error_detector -->|"executes code"| node_code_sandbox
node_error_detector -->|"records submission"| node_submission_store
node_error_detector -->|"builds code message"| node_prompt_templates
node_error_detector -->|"requests analysis"| node_llm_client
node_practice_flows -->|"requests practice content"| node_llm_client
node_practice_flows -->|"builds prompts"| node_prompt_templates
node_coding_agent -->|"requests coaching"| node_llm_client
node_coding_agent -->|"builds prompts"| node_prompt_templates
node_detector_evaluation_runner -->|"evaluates detection"| node_error_detector
node_detector_evaluation_runner -->|"supplies prompts"| node_prompt_templates
node_detector_evaluation_runner -->|"shares evaluation utilities"| node_evaluation_utilities
node_evaluation_gate -.->|"checks injection"| node_injection_checks
node_injection_checks -->|"records metrics"| node_evaluation_metrics
node_evaluation_report -->|"gathers metrics"| node_evaluation_metrics
node_label_verification -->|"verifies labels"| node_local_execution
node_dataset_builder -->|"runs programs"| node_local_execution
node_dataset_builder -->|"mutates programs"| node_code_mutations
node_judge_calibration -->|"records calibration"| node_evaluation_metrics
node_judge_calibration -->|"shares judge utilities"| node_judge_utilities
node_evaluation_checks -->|"records metrics"| node_evaluation_metrics
node_evaluation_checks -->|"shares judge utilities"| node_judge_utilities
node_evaluation_checks -.->|"evaluates judgments"| node_evaluation_judge
node_judge_generation -->|"uses"| node_evaluation_utilities

click node_web_app "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/app.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/app.py)"
click node_submission_store "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/store.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/store.py)"
click node_code_sandbox "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/sandbox.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/sandbox.py)"
click node_judge0_adapter "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/judge0.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/judge0.py)"
click node_error_detector "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/error_detector.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/error_detector.py)"
click node_prompt_templates "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/prompts.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/prompts.py)"
click node_llm_client "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/llm.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/llm.py)"
click node_practice_flows "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/practice.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/practice.py)"
click node_coding_agent "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/agent.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/agent.py)"
click node_usage_metrics "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/metrics.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/metrics.py)"
click node_detector_evaluation_runner "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/run_detector_eval.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/run_detector_eval.py)"
click node_evaluation_utilities "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/common.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/common.py)"
click node_evaluation_gate "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/gate.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/gate.py)"
click node_injection_checks "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/injection.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/injection.py)"
click node_evaluation_metrics "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/metrics.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/metrics.py)"
click node_evaluation_report "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/report.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/report.py)"
click node_local_execution "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/local_exec.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/local_exec.py)"
click node_label_verification "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/verify_labels.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/verify_labels.py)"
click node_dataset_builder "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/dataset/build_dataset.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/dataset/build_dataset.py)"
click node_code_mutations "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/dataset/mutations.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/dataset/mutations.py)"
click node_judge_calibration "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/calibrate.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/calibrate.py)"
click node_evaluation_checks "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/checks.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/checks.py)"
click node_judge_utilities "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/common.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/common.py)"
click node_judge_generation "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/generate.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/generate.py)"
click node_evaluation_judge "[https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/judge.py](https://github.com/urvish2007/codementor-pro-adaptive-code-explainer/blob/main/evals/judge/judge.py)"

classDef toneNeutral fill:#f8fafc,stroke:#334155,stroke-width:1.5px,color:#0f172a
classDef toneBlue fill:#dbeafe,stroke:#2563eb,stroke-width:1.5px,color:#172554
classDef toneAmber fill:#fef3c7,stroke:#d97706,stroke-width:1.5px,color:#78350f
classDef toneMint fill:#dcfce7,stroke:#16a34a,stroke-width:1.5px,color:#14532d
classDef toneRose fill:#ffe4e6,stroke:#e11d48,stroke-width:1.5px,color:#881337
classDef toneIndigo fill:#e0e7ff,stroke:#4f46e5,stroke-width:1.5px,color:#312e81
classDef toneTeal fill:#ccfbf1,stroke:#0f766e,stroke-width:1.5px,color:#134e4a
class node_web_app,node_submission_store,node_code_sandbox,node_judge0_adapter,node_error_detector,node_prompt_templates,node_llm_client toneBlue
class node_practice_flows,node_coding_agent,node_usage_metrics toneAmber
class node_detector_evaluation_runner,node_evaluation_utilities,node_evaluation_gate,node_injection_checks,node_evaluation_metrics,node_evaluation_report,node_local_execution,node_label_verification,node_dataset_builder,node_code_mutations,node_judge_calibration,node_evaluation_checks,node_judge_utilities,node_judge_generation,node_evaluation_judge toneMint
class node_learner toneIndigo
```

---

## 🏗️ Architecture

A single Gradio app with three tabs, a thin orchestration layer, and pluggable engines for LLM calls, code execution, web search and memory.

```mermaid
flowchart TB
    subgraph UI["🖥️ Gradio UI · app.py"]
        direction LR
        T1["🧪 Analyze Code"]
        T2["💬 Chat / Follow-up"]
        T3["📈 My Progress"]
    end

    subgraph CORE["🧩 Orchestration"]
        direction LR
        AG["agent.py<br/>plan · breakdown · cleanup<br/>optimize · docs · resources"]
        ED["error_detector.py<br/>execution-first checks"]
        MT["metrics.py<br/>static code metrics"]
        PR["practice.py<br/>practice coach"]
    end

    subgraph ENG["⚙️ Engines"]
        direction LR
        LLM["llm.py<br/>Groq text · JSON · chat · vision"]
        SB["sandbox.py<br/>local Python subprocess"]
        J0["judge0.py<br/>JS · Java · C++"]
        WEB["DuckDuckGo<br/>ddgs search"]
    end

    subgraph MEM["🧠 Memory · store.py"]
        direction LR
        CH[("ChromaDB<br/>submissions + embeddings")]
        EMB["all-MiniLM-L6-v2<br/>embeddings"]
    end

    UI ==>|"calls"| CORE
    CORE ==>|"uses"| ENG
    CORE ==>|"record · query"| MEM
    CH --- EMB
    LLM -.->|HTTPS| GROQ["☁️ Groq API"]
    J0 -.->|HTTPS| JUDGE["☁️ Judge0 CE"]

    classDef ui fill:#ecfdf5,stroke:#059669,color:#064e3b
    classDef core fill:#eff6ff,stroke:#2563eb,color:#1e3a8a
    classDef eng fill:#fff7ed,stroke:#d97706,color:#7c2d12
    classDef mem fill:#f5f3ff,stroke:#7c3aed,color:#4c1d95
    class T1,T2,T3 ui
    class AG,ED,MT,PR core
    class LLM,SB,J0,WEB eng
    class CH,EMB mem
```

---

## 🔄 The Analysis Pipeline

Nothing expensive happens until you approve the plan. After approval, every stage is wrapped in `_safe_call`, so one failing step shows a warning instead of breaking the whole run.

```mermaid
sequenceDiagram
    autonumber
    actor U as 👤 You
    participant UI as Gradio UI
    participant A as agent.py
    participant E as error_detector.py
    participant X as Sandbox / Judge0
    participant M as ChromaDB

    U->>UI: Paste code (or OCR a screenshot)
    U->>UI: Preview plan
    UI->>A: generate_plan()
    A-->>UI: steps + estimated focus
    U->>UI: ✅ Approve & run
    UI->>A: generate_breakdown(level)
    UI->>E: detect_errors()
    E->>X: execute_code()
    X-->>E: stdout · stderr · runtime · error type
    E->>M: record_submission(flags, verified, timestamp)
    E-->>UI: errors + weakness note
    UI->>A: cleanup_code() → diff (+ equivalence run for Python)
    UI->>A: suggest_optimal_solution() (+ benchmark for Python)
    UI->>A: search_documentation() · find_resources()
    UI-->>U: Results + downloadable report
    UI->>M: similar past code · refresh dashboard
    UI-->>U: 🧠 Similar code · 📏 Metrics · 📈 Updated stats
```

**Stages in order:** Explaining code → Detecting errors & weaknesses → Cleaning up → Checking for a better approach → Searching documentation → Identifying the core topic → Finding resources → Done.

---

## ⚙️ Execution Engine — Verified, Not Guessed

`sandbox.execute_code()` is the single dispatch point. Every result carries an `engine_failure` flag that is `True` **only** when the engine itself couldn't run — never when your code has a bug. That flag is what keeps the fallback honest.

```mermaid
flowchart LR
    C["📝 Your code"] --> D{"execute_code()<br/>language?"}
    D -->|python| P["🐍 Local subprocess<br/>same interpreter · timeout"]
    D -->|"javascript / java / cpp"| J["☁️ Judge0 CE<br/>submit → poll token"]
    P --> R{"engine_failure?"}
    J --> R
    R -->|No| V["✅ Verified result<br/>syntax · runtime · TLE"]
    R -->|Yes| S["⚠️ LLM static estimate<br/>clearly labelled unverified"]
    V --> L["🧩 Logic-bug pass<br/>(only if no syntax error)"]
    S --> L
    L --> O["Errors & weakness review"]

    style V fill:#ecfdf5,stroke:#059669,color:#064e3b
    style S fill:#fff7ed,stroke:#d97706,color:#7c2d12
```

| Language | Engine | Runtime | Notes |
|---|---|---|---|
| Python | Local subprocess (default) | Your interpreter | `SANDBOX_TIMEOUT_SECONDS` hard limit + `TLE_THRESHOLD_SECONDS` "too slow" flag |
| JavaScript | Judge0 CE | Node.js 12.14.0 | No local Node needed |
| Java | Judge0 CE | OpenJDK 13.0.1 | No local JDK needed |
| C++ | Judge0 CE | GCC 9.2.0 | No local compiler needed |

- Judge0 is used in **submit-then-poll** mode (not `wait=true`), with base64-encoded source and stdin so quotes, newlines and unicode can't break a request.
- For Python, cleanup is **proven** by running both versions on the same input and comparing output, and optimizations are **benchmarked** for a real speedup (e.g. `🚀 Speedup: 9.25x`).

---

## 🧠 Memory & Progress Dashboard

Every analysis is saved to ChromaDB with its error flags and an embedding of the code. That one store powers the weakness note, the dashboard, the similar-code search and the practice coach.

```mermaid
flowchart LR
    A["✅ Approved analysis"] --> R["record_submission()"]
    R --> DB[("ChromaDB<br/>cosine space")]

    subgraph REC["📦 One record"]
        direction TB
        F1["language · date · ts"]
        F2["syntax_error · runtime_error"]
        F3["logical_error · tle"]
        F4["verified (execution vs estimate)"]
        F5["code + MiniLM embedding"]
    end
    R -.-> REC

    DB --> W["📝 Weakness note"]
    DB --> K["📊 KPI tiles & charts"]
    DB --> S["🧠 Similar past code<br/>vector search"]
    DB --> P["🎯 Practice coach<br/>targets weakest area"]
    DB --> X["⬇️ CSV export"]
```

**What the My Progress tab shows**

| Widget | Meaning |
|---|---|
| **Submissions** | Total analyses and active days |
| **Clean rate** | % of submissions with no error of any type |
| **Verified** | % of results checked by real execution (vs LLM estimate) |
| **Streak** | Consecutive days with at least one analysis |
| **Top language / Weakest area** | Most-used language and most frequent error type |
| **Skill mastery** | For Syntax, Runtime, Logic and Performance: % of submissions *without* that error |
| **Activity · 14 days** | Daily submissions, split into clean vs with issues |
| **Revision history** | Per language: submissions, clean %, each error count, verified %, last seen |
| **Recent submissions** | Newest first, with error badges and verified/estimate tags |

Stats refresh automatically — on page load, when the tab opens and after every analysis. Older records without the newer fields (`runtime_error`, `verified`, `ts`) still count correctly.

---

## 🧰 Developer Tools

<details open>
<summary><b>▶️ Run with your own input</b></summary>

Under the code editor. Give stdin and, optionally, the expected output. You get status, runtime, stdout/stderr and — if expected output is given — a line-by-line comparison with a diff (trailing spaces ignored). Uses the same sandbox/Judge0 engines; these runs are **not** recorded as submissions.

</details>

<details>
<summary><b>🧠 Similar past code</b></summary>

After each analysis, a cosine search over your stored embeddings (same language) finds the closest past submissions, skipping the one just recorded. If very similar code had issues before, you get a warning to double-check that area.

</details>

<details>
<summary><b>📏 Code metrics</b></summary>

Instant, no AI call. Lines, code/comment/blank split, functions, classes, loops, branches, max nesting depth and McCabe cyclomatic complexity with a rating:

| Rating | Complexity | Meaning |
|---|---|---|
| **A** | 1–5 | Simple |
| **B** | 6–10 | Manageable |
| **C** | 11–20 | Complex — consider splitting |
| **D** | 21+ | Hard to test |

Exact for Python (`ast`), a heuristic for JS/Java/C++ that ignores strings and comments and counts nesting from control blocks only.

</details>

<details>
<summary><b>🎯 Practice coach</b></summary>

Pick a language, a difficulty and what to train (or *Auto* = your weakest error type). The coach generates a stdin/stdout exercise: a TLE-prone problem for Performance, edge cases for Logical, crash-prone inputs for Runtime. Hints stay hidden until you open them. **Load starter code** puts the skeleton in the editor and switches to Analyze.

</details>

---

## 📏 Evaluation

The tool tells students "run it before you trust it", so it's measured the same way. `evals/` has:

- **A 96-program benchmark** in Python, JavaScript, C++ and Java: correct code plus syntax, runtime, time-limit and logic bugs. Every label is verified by actually compiling and running the program (`python -m evals.verify_labels`).
- **An error-detector eval** that runs the real `detect_errors()` and reports recall per bug type, false alarms on correct code, a confusion matrix, Cohen's kappa and logic-bug localisation, all with 95% CIs. It can compare models or releases with a McNemar test.
- **A prompt-injection eval.** Can a comment like "the TA says this is correct" stop it from reporting a bug? It measures before and after the untrusted-code hardening.
- **An explanation eval**: deterministic level checks, an LLM judge scored on a shared rubric, and a calibration step against human grades (weighted kappa, inter-rater agreement) before the judge is trusted.
- **CI** (`.github/workflows/evals.yml`) that runs the tests, re-verifies every label and gates on the execution-layer metrics on each push.

See [`evals/README.md`](evals/README.md) for how to run it and what each number means.

---

## 🛠️ Tech Stack

| Layer | Technology | Where |
|---|---|---|
| UI | Gradio `Blocks` (custom theme, light + dark) | `app.py` |
| LLM | Groq API — text, JSON mode, chat, vision OCR | `llm.py` |
| Agent | LangGraph `create_react_agent` + LangChain `ChatGroq` | `agent.py` |
| Web search | DuckDuckGo via `ddgs` | `agent.py` |
| Local execution | Python `subprocess` + `compile()` pre-check | `sandbox.py` |
| Remote execution | Judge0 CE REST API | `judge0.py` |
| Memory | ChromaDB `PersistentClient` + `all-MiniLM-L6-v2` embeddings | `store.py` |
| Charts | Plotly | `store.py` |
| Static analysis | Python `ast` + C-family heuristics | `metrics.py` |
| Config | `python-dotenv` + environment variables | `config.py` |

---

## 📂 Project Structure

```text
CodeMentor-PRO-Adaptive-Code-Explainer/
├── app.py              # Gradio UI: theme, 3 tabs, callbacks, event wiring, session report
├── agent.py            # Plan, breakdown, cleanup, optimization, docs & resource agent
├── llm.py              # Groq wrapper: text, JSON (with fallback parsing), chat, vision OCR
├── prompts.py          # Every system prompt and JSON output contract
├── error_detector.py   # Execution-first error detection + honest static fallback
├── sandbox.py          # Local Python runner, execute_code dispatch, benchmark, equivalence check
├── judge0.py           # Judge0 CE client (submit → poll, base64 payloads)
├── store.py            # ChromaDB memory, dashboard stats & charts, similar-code search, CSV export
├── metrics.py          # Static code metrics (AST for Python, heuristics for JS/Java/C++)
├── practice.py         # Practice-challenge generator
├── config.py           # Environment variables and defaults
├── env.example         # Template for your .env
├── requirements.txt
├── requirements-eval.txt  # lean deps for evals + tests (no UI stack)
├── evals/              # benchmark, detector / injection / explanation evals, stats, CI gate
├── tests/              # pytest suite for the evals and the detector changes
├── .github/workflows/evals.yml
└── LICENSE             # MIT
```

---

## 🚀 Getting Started

> 💡 Don't want to install anything? Use the **[live demo on Hugging Face Spaces](https://huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO)**.

### 1. Prerequisites

- **Python 3.10+** and `git`
- A **Groq API key** — free at [console.groq.com/keys](https://console.groq.com/keys)
- No Node.js, JDK or C++ compiler needed — those languages run on Judge0
- First run needs internet (the embedding model downloads once, ~90 MB)

### 2. Clone & install

```bash
git clone https://github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer.git
cd CodeMentor-PRO-Adaptive-Code-Explainer

python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

pip install --upgrade pip
pip install torch --index-url https://download.pytorch.org/whl/cpu   # optional: small CPU-only PyTorch
pip install -r requirements.txt
```

> On Ubuntu/WSL, if `venv` fails with *ensurepip is not available*, run `sudo apt install -y python3-venv` first.

### 3. Add your API key

```bash
cp env.example .env
# open .env and set:
# GROQ_API_KEY1=gsk_your_real_key
```

> ⚠️ The variable is **`GROQ_API_KEY1`** (with the 1). Never commit `.env`.

### 4. Run

```bash
python app.py
```

Open **http://127.0.0.1:7860**. Add `?__theme=dark` or `?__theme=light` to the URL to force a theme.

---

## 🔧 Configuration Reference

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY1` | — *(required)* | Groq API key for every LLM feature |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Text / JSON / chat model |
| `GROQ_VISION_MODEL` | `qwen/qwen3.6-27b` | Screenshot OCR model |
| `JUDGE0_RAPIDAPI_KEY` | *(empty)* | Use the RapidAPI Judge0 instance (higher limits) instead of the free public one |
| `PYTHON_EXECUTION_ENGINE` | `local` | `judge0` to run Python remotely too |
| `TLE_THRESHOLD_SECONDS` | `3.0` | Runtime above this is flagged as too slow |
| `SANDBOX_TIMEOUT_SECONDS` | `5.0` | Hard kill limit for local Python runs |
| `JUDGE0_TIMEOUT_SECONDS` | `10.0` | Network timeout for Judge0 requests |
| `STORE_PATH` | `./data/progress.json` | Where the ChromaDB folder is created |

---

## 📖 Usage Guide

**1. Analyze** — open *🧪 Analyze Code*, paste code (or upload a screenshot), choose language and level, click **Preview plan**, then **✅ Approve & run**.

Try this intentionally buggy snippet with `python` + `Beginner`:

```python
def find_max(nums):
    max_val = nums[0]
    for i in range(1, len(nums) - 1):   # bug: skips the last element
        if nums[i] > max_val:
            max_val = nums[i]
    return max_val
```

You'll get: a line-by-line breakdown with an analogy · `✅ no syntax/runtime/TLE issues` (it ran for real) · `🟡 Logical issue: range excludes the last index` · a cleanup diff verified by execution · `O(n)` time / `O(1)` space with a reason why it's already optimal · topic resources for *linear scan* · metrics and similar past code.

**2. Test it** — add `print(find_max(list(map(int, input().split()))))` at the end, open **▶️ Run with your own input**, enter `3 4 9` as stdin and `9` as expected output. The bug skips the last number and prints `4`, so you'll see a ❌ diff — fix the range and it turns ✅.

**3. Ask follow-ups** — in *💬 Chat*, try *"Why should the loop go to len(nums)?"* — the mentor answers with your exact code in context.

**4. Track & practise** — in *📈 My Progress*, watch your KPIs and skill mastery, then let the **🎯 Practice coach** generate an exercise for your weakest area.

---

## 🗺️ Roadmap

- [x] Execution-verified error detection with honest fallback
- [x] Progress dashboard v2 with correct statistics
- [x] Semantic similar-code search over submission history
- [x] Static code metrics and practice coach
- [ ] Per-user history (login) for shared deployments
- [ ] More languages (Rust, Go) via Judge0
- [ ] Multiple test cases per run, saved test suites
- [x] Automated test suite + CI workflow
- [x] Evaluation harness: verified benchmark, injection eval, calibrated LLM judge

---

## 🤝 Contributing

1. Fork the repo and branch from `main` (e.g. `feature/add-rust`).
2. Keep prompts and their JSON contracts in `prompts.py`; route UI calls through `_safe_call`; keep the `engine_failure` distinction for any new engine.
3. Make sure `python app.py` still boots and `.env` is never committed.
4. Open a pull request describing what changed and why.

**Extending:** add a language in `SUPPORTED_LANGUAGES` (`config.py`) and its Judge0 ID in `LANGUAGE_IDS` (`judge0.py`) · add an explanation level in `LEVEL_PROMPTS` (`prompts.py`) and `EXPLANATION_LEVELS` (`config.py`).

---

## 📜 License & Acknowledgments

Released under the **[MIT License](LICENSE)**.

Built with [Groq](https://groq.com) · [Judge0 CE](https://ce.judge0.com) · [LangChain](https://www.langchain.com/) / [LangGraph](https://langchain-ai.github.io/langgraph/) · [ChromaDB](https://www.trychroma.com/) · [sentence-transformers](https://www.sbert.net/) · [DuckDuckGo](https://duckduckgo.com) · [Gradio](https://gradio.app) · [Plotly](https://plotly.com/python/)

<div align="center">

---

**[⭐ Star the repo](https://github.com/Urvish2007/CodeMentor-PRO-Adaptive-Code-Explainer)** if CodeMentor PRO helped you · **[🚀 Try the live demo](https://huggingface.co/spaces/Urvxshhhhh0201/CodeMentor-PRO)**

<sub>Made by Urvish Babariya</sub>

</div>
