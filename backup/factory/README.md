# AI-lazza — 12 Standalone Factory Programs

Each step is a **self-contained Python program** in `factory/steps/`.  
No `factory/lib` — each file includes its own CLI, tracing, and receipt logic.  
Only shared dependency: **`ailazza.py`** (LLM engine) and **`prompts/`**.

**Primary output for coding:** `08_ai_prompts/master_coding_prompt.md` — one standalone document with the full spec package for Grok. Internal code generation is skipped by default.

Each step loads **only its declared prior file(s)** from the run folder (not the entire run). Example: step 2 reads only `01_requirements.md`.

## Run one step (interactive)

Run with no arguments — the program prompts for input:

```bash
# Step 1 — prompts for problem, project name, tagline
python factory/steps/01_requirements.py

# Steps 2–12 — lists recent runs; enter a number or path
python factory/steps/06_specs.py
```

CLI flags still work for automation:

```bash
python factory/steps/01_requirements.py --problem "..." --name "LoanApp"
python factory/steps/06_specs.py --run-dir generated/LoanApp-20260703-1200
```

## List steps

```bash
python factory/list_steps.py
```

## Chain steps (optional)

`orchestrator.py` only **subprocesses** the standalone programs — no shared library.

```bash
# Interactive — prompts for problem, steps, run folder
python factory/orchestrator.py

# Or pass flags
python factory/orchestrator.py --problem "..." --name "LoanApp"
python factory/orchestrator.py --run-dir generated/LoanApp-... --from-step 6
python factory/orchestrator.py --run-dir generated/LoanApp-... --from-step 9 --to-step 9
```

## Traceability

Each program writes:

```
generated/<run>/steps/NN_<step_id>.json
```

and updates `manifest.json`.

## Layout

```
factory/
├── README.md
├── list_steps.py
├── orchestrator.py          # subprocess runner only
└── steps/
    ├── 01_requirements.py   # full program (~230 lines each)
    ├── 02_user_stories.py
    └── ... 12_code_review.py
```

`ailazza.py` remains the monolithic alternative.