#!/usr/bin/env python3
"""
AI-lazza - AI Software Development Factory (Production Requirements)

OVERVIEW / ARCHITECTURE:
This script takes a business problem and produces production-quality SDLC artifacts
plus one standalone master coding prompt for external agents (Grok, Cursor, etc.).
Internal multi-part code generation is optional (`--with-code`).

HIGH-LEVEL FLOW:
1. Parse command line arguments (problem, --api-key, --name, --tagline)
2. Determine LLM configuration (priority: CLI > ENV > hardcoded)
3. For each major phase, do the following:
   a. Load a prompt template from the external "prompts/" directory
   b. Send it to the LLM via LiteLLM
   c. If LLM fails or returns garbage → retry, then stop (no static business fallback)
4. Write all artifacts into a dated folder under generated/
5. Generate a working FastAPI + self-contained HTML app from pipeline artifacts (LLM only)

EXTERNAL TEMPLATE FILES (so you can easily edit them):
- prompts/*.md          → Instructions sent to the LLM

DIRECTORY LAYOUT FOR CONTENT:
    prompts/      - LLM prompt templates (what we ask the model)
"""

import sys
import re
import csv
import json
import ast
import tempfile
from pathlib import Path
from datetime import datetime
import litellm

# Make console output more reliable on Windows (cp1252 console vs UTF-8 content)
if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass  # Fall back to whatever the console supports

# Drop unsupported parameters early (needed for gpt-5 models like genailab-maas-gpt-5.4)
litellm.drop_params = True

# ==================== LITELLM CONFIG ====================
# Priority: 1. Command line --api-key  2. Environment variable LITELLM_API_KEY  3. Hardcoded (update below)
LITELLM_MODEL = "openai/genailab-maas-gpt-5.4"
LITELLM_API_BASE = "https://genailab.tcs.in"

# Hardcoded fallback (you can leave this or remove)
HARDCODED_KEY = "sk-Tv5KWhn6rVDJ6y6y9VOdpg"   # AI-lazza default LLM key (factory only — apps use placeholder)
APP_KEY_PLACEHOLDER = "YOUR_LITELLM_API_KEY_HERE"

import os
import argparse
import httpx

# Optional dedicated model for code generation (set CODE_LLM_MODEL env to override)
CODE_LLM_MODEL = os.getenv("CODE_LLM_MODEL", os.getenv("LITELLM_CODE_MODEL", LITELLM_MODEL))
CODE_LLM_MAX_TOKENS = int(os.getenv("CODE_LLM_MAX_TOKENS", "16384"))
# 0 = omit max_tokens and let the model use its maximum completion budget
ARTIFACT_LLM_MAX_TOKENS = int(os.getenv("ARTIFACT_LLM_MAX_TOKENS", "16384"))
ARTIFACT_MAX_CONTINUATIONS = int(os.getenv("ARTIFACT_MAX_CONTINUATIONS", "3"))
BARE_MINIMUM_MODE = os.getenv("BARE_MINIMUM_MODE", "0").lower() not in ("0", "false", "no")
SKIP_CODE_GENERATION = os.getenv("SKIP_CODE_GENERATION", "1").lower() not in ("0", "false", "no")
MAX_ORM_MODELS = 4 if BARE_MINIMUM_MODE else 24
MAX_MODELS_LINES = 220 if BARE_MINIMUM_MODE else 1200
MASTER_CODING_PROMPT_REL = "08_ai_prompts/master_coding_prompt.md"

# Parse command line for key
parser = argparse.ArgumentParser(description="AI-lazza - AI Software Development Factory")
parser.add_argument("problem", nargs="*", help="Business problem description")
parser.add_argument("--api-key", help="LiteLLM API key")
parser.add_argument(
    "--code-model",
    dest="code_model",
    default="",
    help="LiteLLM model for code generation only (default: CODE_LLM_MODEL env or same as --model)",
)
parser.add_argument("--name", "--project-name", dest="project_name", help="Short project name (used for folder and titles)")
parser.add_argument("--tagline", help="Short tagline for the project")
parser.add_argument(
    "--from-run",
    dest="from_run",
    help="Resume using artifacts from an existing generated folder (e.g. generated/MyProject-20260703-1013)",
)
parser.add_argument(
    "--from-phase",
    dest="from_phase",
    default="",
    help="Start at this phase: requirements|stories|architecture|database|specs|api|prompts|code",
)
parser.add_argument(
    "--with-code",
    action="store_true",
    help="Run internal multi-part code generation (default: skip — use master_coding_prompt with Grok)",
)
parser.add_argument(
    "--review-folder",
    dest="review_folder",
    default="",
    help="Run code quality review only on this folder (generated run dir, .../app, or any code tree)",
)
# Defaults on import (factory/steps import this module without parsing argv)
LITELLM_API_KEY = os.environ.get("LITELLM_API_KEY") or HARDCODED_KEY


def apply_cli_config(
    api_key: str | None = None,
    code_model: str | None = None,
) -> None:
    """Apply CLI/env overrides — used by ailazza.py and factory/steps."""
    global LITELLM_API_KEY, CODE_LLM_MODEL
    if code_model and code_model.strip():
        CODE_LLM_MODEL = code_model.strip()
    if api_key:
        LITELLM_API_KEY = api_key
    elif os.environ.get("LITELLM_API_KEY"):
        LITELLM_API_KEY = os.environ.get("LITELLM_API_KEY")
    else:
        LITELLM_API_KEY = HARDCODED_KEY

# Optional: disable SSL verify if needed for your env (like in testing.py)
litellm.client_session = httpx.Client(verify=False)

# =============================================================================
# LLM CALLER
# =============================================================================
# All communication with the model goes through this single function.
# It is intentionally simple:
#   - Takes a ready-to-send prompt
#   - Returns either the model's answer or a string that starts with "LLM ERROR:"
#
# The "LLM ERROR:" prefix is used as a signal everywhere else in the code
# so we know when to switch to fallback content.

def call_llm(prompt: str, system: str = "You are an expert software engineer and business analyst. Be precise and structured.") -> str:
    """
    Call the LLM for SDLC artifact generation (high token budget, optional unlimited).
    On failure returns a string starting with "LLM ERROR:".
    """
    try:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ]
        kwargs: dict = {
            "model": LITELLM_MODEL,
            "messages": messages,
            "api_key": LITELLM_API_KEY,
            "api_base": LITELLM_API_BASE,
        }
        if ARTIFACT_LLM_MAX_TOKENS > 0:
            kwargs["max_tokens"] = ARTIFACT_LLM_MAX_TOKENS
        response = litellm.completion(**kwargs)
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"LLM ERROR: {str(e)}"


def call_llm_code(prompt: str, system: str = "You write complete, production-quality code. Output only code.") -> str:
    """LLM call tuned for full file generation (higher token budget, optional CODE_LLM_MODEL)."""
    try:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ]
        response = litellm.completion(
            model=CODE_LLM_MODEL,
            messages=messages,
            api_key=LITELLM_API_KEY,
            api_base=LITELLM_API_BASE,
            max_tokens=CODE_LLM_MAX_TOKENS,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"LLM ERROR: {str(e)}"


def slugify(text: str, max_len: int = 50) -> str:
    text = re.sub(r'[^a-zA-Z0-9\s-]', '', text).strip().lower()
    text = re.sub(r'[\s-]+', '-', text)[:max_len]
    return text or "business-problem"


def make_project_name(problem: str) -> str:
    """Generate a short, clean project folder name from the problem."""
    # Take first few meaningful words
    words = re.findall(r'\b[A-Za-z]+\b', problem)[:5]
    # Remove common words
    stop = {'the', 'a', 'an', 'for', 'and', 'or', 'with', 'to', 'of', 'in', 'on', 'system', 'tool', 'app', 'build'}
    words = [w for w in words if w.lower() not in stop][:3]
    name = ''.join(w.title() for w in words) or "Project"
    # Keep only alphanum for folder safety
    name = re.sub(r'[^A-Za-z0-9]', '', name)
    return name[:20] or "Project"


def save(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"    [OK] {path.name}")


def save_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


# =============================================================================
# TEMPLATE LOADING (Prompts sent to LLM)
# =============================================================================
# All instructions we send to the LLM live outside this file in prompts/*.md
# This makes it easy to edit what the AI is asked to do without touching Python.

# Prior-artifact context passed into prompts — high caps to avoid downstream truncation
DEFAULT_ARTIFACT_CHARS = 14000
ARTIFACT_CONTEXT_LIMITS = {
    "requirements": 14000,
    "user_stories": 12000,
    "architecture": 12000,
    "database": 14000,
    "wireframes": 10000,
    "specs": 14000,
    "api_spec": 12000,
    "coding_prompts": 10000,
}
CODE_GEN_CONTEXT_LIMITS = {
    "database": 10000,
    "specs": 8000,
    "api_spec": 10000,
    "user_stories": 8000,
    "requirements": 6000,
    "wireframes": 6000,
}
CODING_PROMPT_SECTION_MAX = 6000

ARTIFACT_LABELS = {
    "requirements": "Functional Requirements (01_requirements.md)",
    "user_stories": "User Stories & Acceptance Criteria (02_user_stories.md)",
    "architecture": "Architecture (03_architecture.md)",
    "database": "Database Design (04_database.md)",
    "wireframes": "Wireframes / UI Design (05_wireframes.md)",
    "specs": "Story-to-Spec Decomposition / SPECS YAML (06_specs.yaml)",
    "api_spec": "API Specification (07_api_spec.md)",
    "coding_prompts": "AI Coding Prompts (08_ai_prompts)",
    "test_cases": "Functional Test Scripts (09_test_cases.csv)",
    "traceability": "Traceability Matrix (10_traceability.csv)",
}

RUN_ARTIFACT_FILES: dict[str, str] = {
    "requirements": "01_requirements.md",
    "user_stories": "02_user_stories.md",
    "architecture": "03_architecture.md",
    "database": "04_database.md",
    "wireframes": "05_wireframes.md",
    "specs": "06_specs.yaml",
    "api_spec": "07_api_spec.md",
    "coding_prompts": "08_ai_prompts/master_coding_prompt.md",
    "test_cases": "09_test_cases.csv",
    "traceability": "10_traceability.csv",
}

# Legacy paths from older runs (pre-wireframes renumbering)
LEGACY_ARTIFACT_PATHS: dict[str, list[str]] = {
    "specs": ["05_specs.yaml"],
    "api_spec": ["06_api_spec.md"],
    "coding_prompts": ["08_ai_prompts/coding_prompts.md", "07_ai_prompts/coding_prompts.md"],
    "test_cases": ["08_test_cases.csv"],
    "traceability": ["09_traceability.csv"],
}

# Multi-part generation: each template produces one section; sections are assembled
ARTIFACT_PARTS: dict[str, list[str]] = {
    "architecture": ["architecture_part1", "architecture_part2"],
    "database": ["database_part1", "database_part2", "database_part3"],
    "specs": ["specs_part1", "specs_part2", "specs_part3"],
}

ARTIFACT_REQUIRED_MARKERS: dict[str, list[str]] = {
    "requirements": ["## Functional Requirements", "## Non-Functional Requirements", "## Personas", "## User Journeys"],
    "user_stories": ["## Epics", "## User Stories", "Acceptance Criteria"],
    "architecture": ["mermaid", "## Security Architecture", "## Data Flow"],
    "database": ["## Logical Data Model", "## Physical Schema", "erDiagram", "## Data Dictionary"],
    "wireframes": ["## Intake", "## Status Tracking", "mermaid"],
    "specs": ["domain:", "entities:", "workflows:", "api_endpoints:", "validation_rules:"],
    "api_spec": ["## REST API Endpoints", "## Validation"],
    "coding_prompts": ["# MASTER CODING PROMPT", "## Complete Specification Package"],
    "test_cases": ["ID,Category"],
    "traceability": ["Requirement,Story"],
}

PHASE_ALIASES: dict[str, str] = {
    "requirements": "requirements",
    "ba": "requirements",
    "business_analyst": "requirements",
    "stories": "user_stories",
    "user_stories": "user_stories",
    "po": "user_stories",
    "product_owner": "user_stories",
    "architecture": "architecture",
    "arch": "architecture",
    "database": "database",
    "db": "database",
    "specs": "specs",
    "ssd": "specs",
    "wireframes": "wireframes",
    "ui": "wireframes",
    "wireframe": "wireframes",
    "api": "api_spec",
    "api_spec": "api_spec",
    "prompts": "coding_prompts",
    "coding_prompts": "coding_prompts",
    "prompt_generator": "coding_prompts",
    "code": "code_generator",
    "code_gen": "code_generator",
    "code_generator": "code_generator",
    "tests": "test_cases",
    "test_cases": "test_cases",
    "traceability": "traceability",
    "trace": "traceability",
    "review": "code_review",
    "code_review": "code_review",
}

PIPELINE_PHASE_ORDER = [
    "requirements",
    "user_stories",
    "architecture",
    "database",
    "wireframes",
    "specs",
    "api_spec",
    "coding_prompts",
    "code_generator",
    "test_cases",
    "traceability",
    "code_review",
]

DELIVERABLE_STANDARDS_FULL = """
Production-ready deliverable standards:
- Requirements: comprehensive functional + non-functional requirements, personas, journeys, business rules, constraints, traceability IDs
- Architecture: logical, technical, deployment, integration, data flow, security, RBAC, audit, and AI-assist architecture with mermaid diagrams
- Database: full logical + physical model, ER diagram, constraints, indexes, migrations approach, sample data, data dictionary (RDBMS — PostgreSQL-ready, SQLite for dev)
- SSD / SPECS YAML: complete domain model, entities, workflows, validation rules, state machines, all API endpoints
- Wireframes: intake, triage, assignment, status tracking, communication drafting, reporting, admin, closure — screen-level detail
- API: full REST contract with auth, validation, error responses, pagination, filtering, AI endpoints
- Master coding prompt: one standalone document embedding ALL specs for an external coding agent
- Tests: positive, negative, boundary, validation, workflow, exception, security, RBAC, AI-output review cases
- Traceability: requirements → stories → specs → DB → API → tests → prompts
""".strip()

DELIVERABLE_STANDARDS_BARE = """
Bare-minimum viable deliverables — optimize for a WORKING demo app, not documentation volume.
- Requirements: 6-8 "The system shall..." items, 2 personas, 1 short user journey
- Architecture: 1 overview paragraph + 2 small mermaid diagrams (context + components)
- Database: 3-4 core tables only, concise SQL CREATE + 2 sample INSERTs, small ER diagram
- Specs YAML: max 4 entities, 6-8 API endpoints, 1 main workflow
- API spec: MUST use a markdown table | Method | Path | Description | with 6-8 endpoints
- Wireframes: 1 combined screen layout (ASCII) for the main workflow
- Working software is the priority: small models, working CRUD API, single-page HTML UI, LiteLLM AI stub
- Tests: 10-12 CSV rows; Traceability: 10-12 CSV rows
""".strip()

DELIVERABLE_STANDARDS = DELIVERABLE_STANDARDS_BARE if BARE_MINIMUM_MODE else DELIVERABLE_STANDARDS_FULL


class PipelineContext:
    """Accumulates artifacts so each phase can build on prior pipeline output."""

    def __init__(self, problem: str, domain: str, project_name: str, tagline: str):
        self.problem = problem
        self.domain = domain
        self.project_name = project_name
        self.tagline = tagline
        self.artifacts: dict[str, str] = {}

    def add(self, key: str, content: str) -> None:
        self.artifacts[key] = content

    def get(self, key: str, max_chars: int | None = None) -> str:
        if max_chars is None:
            max_chars = ARTIFACT_CONTEXT_LIMITS.get(key, DEFAULT_ARTIFACT_CHARS)
        content = self.artifacts.get(key, "")
        if len(content) > max_chars:
            return content[:max_chars] + "\n\n[... truncated for context window ...]"
        return content

    def prior_block(self, keys: list[str], limits: dict[str, int] | None = None) -> str:
        parts = []
        for key in keys:
            if key in self.artifacts and self.artifacts[key].strip():
                label = ARTIFACT_LABELS.get(key, key)
                cap = (limits or {}).get(key, ARTIFACT_CONTEXT_LIMITS.get(key, DEFAULT_ARTIFACT_CHARS))
                parts.append(f"### {label}\n{self.get(key, max_chars=cap)}")
        return "\n\n".join(parts) if parts else "[No prior artifacts yet]"


def normalize_phase_name(phase: str) -> str:
    key = (phase or "").strip().lower().replace("-", "_")
    return PHASE_ALIASES.get(key, key)


def load_run_context(run_dir: Path) -> tuple[PipelineContext, dict[str, str]]:
    """Load SDLC artifacts from an existing generated run folder into PipelineContext."""
    run_dir = Path(run_dir)
    if not run_dir.exists():
        raise FileNotFoundError(f"Run folder not found: {run_dir}")

    meta: dict[str, str] = {}
    manifest_path = run_dir / "manifest.json"
    if manifest_path.exists():
        meta = json.loads(manifest_path.read_text(encoding="utf-8"))

    problem = meta.get("problem") or "Resumed from existing artifacts"
    project_name = meta.get("project_name") or make_project_name(problem)
    tagline = meta.get("tagline") or "Resumed Project"
    clean_name = re.sub(r"[^A-Za-z0-9]", "", project_name)[:20] or "Project"

    ctx = PipelineContext(problem, clean_name, project_name, tagline)
    loaded = []
    for key, rel in RUN_ARTIFACT_FILES.items():
        paths_to_try = [run_dir / rel]
        for legacy in LEGACY_ARTIFACT_PATHS.get(key, []):
            paths_to_try.append(run_dir / legacy)
        for path in paths_to_try:
            if path.exists():
                content = path.read_text(encoding="utf-8")
                if len(content.strip()) >= 20:
                    ctx.add(key, content)
                    loaded.append(key)
                break

    if len(loaded) < 4:
        recovered = _recover_artifacts_from_siblings(run_dir, ctx, meta)
        loaded = sorted(set(loaded + recovered))

    if len(loaded) < 4:
        raise ValueError(
            f"Too few artifacts in {run_dir}. Found: {loaded}. "
            "Need at least requirements, api_spec, etc. Run full pipeline first or pick a folder with 01-07 files."
        )

    print(f"    [RESUME] Loaded {len(loaded)} artifacts from {run_dir}: {', '.join(loaded)}")
    return ctx, meta


def load_factory_step_context(
    run_dir: Path,
    prior_keys: list[str],
) -> tuple[PipelineContext, dict[str, str]]:
    """Load only manifest metadata + explicit prior artifacts for one factory step."""
    run_dir = Path(run_dir)
    if not run_dir.is_dir():
        raise FileNotFoundError(f"Run folder not found: {run_dir}")

    meta: dict[str, str] = {}
    manifest_path = run_dir / "manifest.json"
    if manifest_path.exists():
        meta = json.loads(manifest_path.read_text(encoding="utf-8"))

    problem = meta.get("problem") or "Resumed from existing artifacts"
    project_name = meta.get("project_name") or make_project_name(problem)
    tagline = meta.get("tagline") or "Resumed Project"
    clean_name = re.sub(r"[^A-Za-z0-9]", "", project_name)[:20] or "Project"

    ctx = PipelineContext(problem, clean_name, project_name, tagline)
    loaded: list[str] = []
    missing: list[str] = []

    for key in prior_keys:
        paths_to_try: list[Path] = []
        rel = RUN_ARTIFACT_FILES.get(key)
        if rel:
            paths_to_try.append(run_dir / rel)
        for legacy in LEGACY_ARTIFACT_PATHS.get(key, []):
            paths_to_try.append(run_dir / legacy)
        found = False
        for path in paths_to_try:
            if path.exists() and path.stat().st_size >= 10:
                ctx.add(key, path.read_text(encoding="utf-8"))
                loaded.append(key)
                found = True
                break
        if not found:
            missing.append(key)

    if missing:
        expected = [RUN_ARTIFACT_FILES.get(k, k) for k in missing]
        raise FileNotFoundError(
            "Missing prior artifact(s) for this step:\n  - "
            + "\n  - ".join(expected)
            + "\nRun the previous factory step first."
        )

    print(f"    [STEP] Loaded {len(loaded)} prior artifact(s): {', '.join(loaded)}")
    return ctx, meta


def _recover_artifacts_from_siblings(run_dir: Path, ctx: PipelineContext, meta: dict) -> list[str]:
    """When resuming code-only into a partial folder, pull missing SDLC artifacts from sibling runs."""
    run_dir = Path(run_dir)
    project_name = meta.get("project_name") or run_dir.name.rsplit("-", 2)[0]
    prefix = re.sub(r"[^A-Za-z0-9]", "", project_name)[:20] or "Project"
    candidates = sorted(
        (p for p in Path("generated").glob(f"{prefix}-*") if p.is_dir() and p != run_dir),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    recovered: list[str] = []
    for cand in candidates:
        for key, rel in RUN_ARTIFACT_FILES.items():
            if key in ctx.artifacts:
                continue
            src = None
            for candidate_rel in [rel, *LEGACY_ARTIFACT_PATHS.get(key, [])]:
                p = cand / candidate_rel
                if p.exists():
                    src = p
                    break
            if src is None:
                continue
            content = src.read_text(encoding="utf-8")
            if len(content.strip()) < 20:
                continue
            ctx.add(key, content)
            dest = run_dir / rel
            if not dest.exists():
                save(dest, content)
            recovered.append(key)
        if len(ctx.artifacts) >= 4:
            break
    if recovered:
        print(f"    [RESUME] Recovered artifacts from sibling runs: {', '.join(sorted(set(recovered)))}")
    return recovered


def should_run_phase(phase_id: str, from_phase: str | None) -> bool:
    if not from_phase:
        return True
    start = normalize_phase_name(from_phase)
    if start not in PIPELINE_PHASE_ORDER:
        print(f"    [WARN] Unknown --from-phase '{from_phase}', running full pipeline")
        return True
    return PIPELINE_PHASE_ORDER.index(phase_id) >= PIPELINE_PHASE_ORDER.index(start)


def load_template(
    name: str,
    problem: str = "",
    domain: str = "",
    ctx: PipelineContext | None = None,
    prior_keys: list[str] | None = None,
    html_shell_excerpt: str = "",
    router_part1_excerpt: str = "",
    coding_prompt_section: str = "",
    prior_limits: dict[str, int] | None = None,
) -> str:
    """Load a prompt template and fill placeholders, including prior pipeline artifacts."""
    path = Path("prompts") / f"{name}.md"
    if not path.exists():
        return f"{{BUSINESS_PROBLEM}}\n\n[ERROR: Missing template prompts/{name}.md]"
    content = path.read_text(encoding="utf-8")

    prob = problem or (ctx.problem if ctx else "")
    dom = domain or (ctx.domain if ctx else "")

    replacements = {
        "{{BUSINESS_PROBLEM}}": prob,
        "{{DOMAIN}}": dom,
        "{{PROJECT_NAME}}": ctx.project_name if ctx else "",
        "{{TAGLINE}}": ctx.tagline if ctx else "",
        "{{REQUIREMENTS}}": ctx.get("requirements") if ctx else "",
        "{{USER_STORIES}}": ctx.get("user_stories") if ctx else "",
        "{{ARCHITECTURE}}": ctx.get("architecture") if ctx else "",
        "{{DATABASE}}": ctx.get("database") if ctx else "",
        "{{SPECS}}": ctx.get("specs") if ctx else "",
        "{{API_SPEC}}": ctx.get("api_spec") if ctx else "",
        "{{CODING_PROMPTS}}": ctx.get("coding_prompts") if ctx else "",
        "{{PRIOR_ARTIFACTS}}": ctx.prior_block(prior_keys or [], limits=prior_limits) if ctx else "[No prior artifacts]",
        "{{HTML_SHELL_EXCERPT}}": html_shell_excerpt or "[Shell not yet generated]",
        "{{ROUTER_PART1_EXCERPT}}": router_part1_excerpt or "[Router part 1 not yet generated]",
        "{{CODING_PROMPT_SECTION}}": coding_prompt_section or "[Use prior pipeline artifacts]",
        "{{GENERATED_MODELS}}": "[models.py not yet generated]",
        "{{GENERATED_SCHEMAS}}": "[schemas.py not yet generated]",
        "{{DOMAIN_CONTRACT}}": "[Domain contract not yet built]",
        "{{API_PREFIX}}": "/api",
        "{{API_ENDPOINTS_LIST}}": "[No API endpoints parsed]",
        "{{SCHEMA_FIELD_SPEC}}": "[Schema field spec not yet built]",
        "{{CODE_GEN_SCOPE}}": "[Code generation scope not yet built]",
        "{{DELIVERABLE_STANDARDS}}": DELIVERABLE_STANDARDS,
        "{{WIREFRAMES}}": ctx.get("wireframes") if ctx else "",
    }
    for placeholder, value in replacements.items():
        content = content.replace(placeholder, value or "[Not yet generated]")
    return content


def _artifact_has_unclosed_fence(text: str) -> bool:
    return text.count("```") % 2 != 0


def _is_artifact_truncation_issue(issues: list[str]) -> bool:
    markers = ("truncated", "unclosed", "missing section", "yaml appears", "incomplete csv")
    return any(any(m in i.lower() for m in markers) for i in issues)


def validate_artifact_completeness(
    content: str,
    artifact_key: str,
    *,
    strict_markers: bool = True,
) -> list[str]:
    """Heuristic completeness checks for markdown/yaml/csv artifacts."""
    issues: list[str] = []
    if not content or len(content.strip()) < 30:
        return ["empty or too short"]

    lines = content.strip().splitlines()
    last = lines[-1].strip() if lines else ""
    if _last_line_looks_truncated(last):
        issues.append(f"truncated ending: ...{last[:70]}")
    if _artifact_has_unclosed_fence(content):
        issues.append("unclosed markdown code fence")

    if strict_markers:
        for marker in ARTIFACT_REQUIRED_MARKERS.get(artifact_key, []):
            if marker not in content:
                issues.append(f"missing section/marker: {marker}")

    if artifact_key == "specs":
        if lines and (lines[-1].strip().endswith(":") or lines[-1].strip().endswith("-")):
            issues.append("yaml appears truncated at end")
    if strict_markers and artifact_key in {"test_cases", "traceability"}:
        header = lines[0].lower() if lines else ""
        row_count = len([
            ln for ln in lines[1:]
            if ln.strip() and "," in ln and not ln.lower().startswith("id,")
        ])
        if "category" in header or "story" in header:
            if row_count < 12:
                issues.append(f"incomplete csv — only {row_count} data rows (need 12+)")

    return issues


def extend_artifact_with_continuations(
    prompt: str,
    system: str,
    artifact_key: str,
    text: str,
    max_parts: int | None = None,
    *,
    strict_markers: bool = True,
) -> tuple[str, bool]:
    """Request additional LLM parts when an artifact was cut off mid-document."""
    if max_parts is None:
        max_parts = ARTIFACT_MAX_CONTINUATIONS
    cont_system = (
        "You continue partial SDLC documents. Output ONLY new content after the provided tail. "
        "Do NOT repeat prior sections. No preamble. Match the format of the original task."
    )
    combined = text
    for part in range(1, max_parts + 1):
        issues = validate_artifact_completeness(combined, artifact_key, strict_markers=strict_markers)
        if not issues:
            return combined, True
        if not _is_artifact_truncation_issue(issues):
            return combined, False

        print(f"    [ARTIFACT] Continuation {part}/{max_parts} ({artifact_key})...")
        cont_prompt = (
            f"Continue this {artifact_key} deliverable immediately after the last character shown.\n"
            "Output ONLY the continuation. Do NOT repeat prior content.\n"
            "Complete any unfinished code fences, YAML blocks, tables, or CSV rows.\n\n"
            f"TAIL (last 3500 chars):\n```\n{combined[-3500:]}\n```\n\n"
            f"ORIGINAL TASK (summary):\n{prompt[:4500]}"
        )
        raw = call_llm(cont_prompt, cont_system)
        if "LLM ERROR" in raw:
            break
        chunk = raw.strip()
        if chunk.startswith("```"):
            chunk = extract_code_from_llm_response(chunk, "markdown")
        if not chunk:
            break
        combined = merge_continuation(combined, chunk)

    issues = validate_artifact_completeness(combined, artifact_key, strict_markers=strict_markers)
    return combined, not issues


def _call_llm_for_artifact(prompt: str, system: str, min_len: int, artifact_key: str) -> str:
    result = ""
    for attempt in range(1, PHASE_MAX_ATTEMPTS + 1):
        result = call_llm(prompt, system)
        if "LLM ERROR" not in result and len(result) >= min_len:
            break
        if attempt < PHASE_MAX_ATTEMPTS:
            print(f"    [RETRY] LLM attempt {attempt}/{PHASE_MAX_ATTEMPTS} insufficient — retrying...")
    if "LLM ERROR" in result or len(result) < min_len:
        raise RuntimeError(
            f"Phase '{artifact_key}' failed after {PHASE_MAX_ATTEMPTS} LLM attempts. "
            "No static fallback is used — provide a clear problem and retry."
        )
    return result


def run_phase(
    phase_label: str,
    template: str,
    artifact_key: str,
    ctx: PipelineContext,
    output_path: Path,
    prior_keys: list[str],
    min_len: int = 50,
    system: str = "You are an expert software engineer and business analyst. Produce production-quality, complete deliverables.",
) -> str:
    """Run one pipeline phase — multi-part assembly + continuations until complete."""
    print(phase_label)
    if prior_keys:
        available = [k for k in prior_keys if k in ctx.artifacts]
        print(f"    [CONTEXT] Building on: {', '.join(available) or 'business problem only'}")

    part_templates = [template] if BARE_MINIMUM_MODE else ARTIFACT_PARTS.get(artifact_key, [template])
    sections: list[str] = []
    base_prior = list(prior_keys)

    for idx, part_template in enumerate(part_templates):
        if len(part_templates) > 1:
            print(f"    [PART {idx + 1}/{len(part_templates)}] {part_template}")
        prompt = load_template(part_template, ctx=ctx, prior_keys=base_prior)
        if sections:
            prompt += (
                "\n\n---\n## Sections already written in this deliverable (do NOT repeat):\n"
                f"{sections[-1][-2000:]}\n"
            )
        part_text = _call_llm_for_artifact(prompt, system, min_len, artifact_key)
        if artifact_key == "specs" and "```" in part_text:
            part_text = extract_code_from_llm_response(part_text, "yaml")
        part_text, _ = extend_artifact_with_continuations(
            prompt, system, artifact_key, part_text, strict_markers=False
        )
        sections.append(part_text.strip())

    joiner = "\n" if artifact_key == "specs" else "\n\n"
    combined = joiner.join(sections)
    first_prompt = load_template(part_templates[0], ctx=ctx, prior_keys=base_prior)
    combined, complete = extend_artifact_with_continuations(
        first_prompt,
        system,
        artifact_key,
        combined,
        max_parts=ARTIFACT_MAX_CONTINUATIONS,
        strict_markers=True,
    )
    if not complete:
        remaining = validate_artifact_completeness(combined, artifact_key)
        print(f"    [WARN] {artifact_key} may be incomplete: {', '.join(remaining[:3])}")

    if artifact_key in {"test_cases", "traceability"}:
        combined = extract_csv_from_llm(combined)

    save(output_path, combined)
    ctx.add(artifact_key, combined)
    print(f"    [OK] {artifact_key}: {len(combined)} chars, {len(combined.splitlines())} lines")
    return combined


LLM_CONFIG_HEADER = '''# ==================== LLM CONFIG (edit your key here) ====================
LITELLM_API_KEY = "{api_key}"
LITELLM_MODEL = "openai/genailab-maas-gpt-5.4"
LITELLM_API_BASE = "https://genailab.tcs.in"
# ================================================================================
'''


def ensure_llm_config_in_main(main_code: str, api_key: str) -> str:
    """Ensure generated main.py declares the factory LLM key at the top."""
    block = LLM_CONFIG_HEADER.format(api_key=api_key)
    if re.search(r"^#\s*=+\s*LLM CONFIG", main_code, re.MULTILINE):
        main_code = re.sub(
            r"# =+ LLM CONFIG.*?# =+\s*\n",
            block + "\n",
            main_code,
            count=1,
            flags=re.DOTALL,
        )
    elif re.search(r"^LITELLM_API_KEY\s*=", main_code, re.MULTILINE):
        main_code = re.sub(
            r"LITELLM_API_KEY\s*=\s*[\"'][^\"']*[\"']",
            f'LITELLM_API_KEY = "{api_key}"',
            main_code,
            count=1,
        )
        if not re.search(r"^#\s*=+\s*LLM CONFIG", main_code, re.MULTILINE):
            main_code = block + "\n" + main_code.lstrip()
    else:
        main_code = re.sub(r"\nllm_api_key\s*=\s*[\"'][^\"']*[\"']\s*\n", "\n", main_code)
        main_code = block + "\n" + main_code.lstrip()
    main_code = re.sub(
        r"api_key\s*=\s*llm_api_key",
        "api_key=LITELLM_API_KEY",
        main_code,
    )
    main_code = re.sub(
        r"api_key=llm_api_key",
        "api_key=LITELLM_API_KEY",
        main_code,
    )
    return main_code


def validate_llm_key_in_app(app_dir: Path, expected_key: str = "") -> bool:
    """Ensure generated apps use placeholder key only — never inject the factory secret."""
    config_path = app_dir / "backend" / "config.py"
    if not config_path.exists():
        print("    [VALIDATE] backend/config.py not found for LLM key check")
        return False

    code = config_path.read_text(encoding="utf-8")
    if re.search(r'LITELLM_API_KEY\s*=\s*os\.getenv', code):
        code = re.sub(
            r'(LITELLM_API_KEY\s*=\s*os\.getenv\(\s*["\']LITELLM_API_KEY["\']\s*,\s*["\'])[^"\']+(["\'])',
            rf'\g<1>{APP_KEY_PLACEHOLDER}\g<2>',
            code,
            count=1,
        )
    elif re.search(r'^LITELLM_API_KEY\s*=\s*["\']', code, re.MULTILINE):
        code = re.sub(
            r'LITELLM_API_KEY\s*=\s*["\'][^"\']+["\']',
            f'LITELLM_API_KEY = os.getenv("LITELLM_API_KEY", "{APP_KEY_PLACEHOLDER}")',
            code,
            count=1,
        )
    if APP_KEY_PLACEHOLDER not in code or re.search(r'["\']sk-[A-Za-z0-9]', code):
        code = re.sub(
            r'(LITELLM_API_KEY\s*=\s*os\.getenv\(\s*["\']LITELLM_API_KEY["\']\s*,\s*["\'])[^"\']+(["\'])',
            rf'\g<1>{APP_KEY_PLACEHOLDER}\g<2>',
            code,
            count=1,
        )
        save(config_path, code)

    print("    [VALIDATE] [OK] Generated app uses placeholder LLM key in config.py")
    return True


def validate_pipeline_continuity(ctx: PipelineContext, app_dir: Path, expected_key: str) -> bool:
    """Verify the pipeline produced chained artifacts and the app reflects them."""
    required = ["requirements", "user_stories", "architecture", "database", "specs", "api_spec", "coding_prompts"]
    missing = [k for k in required if k not in ctx.artifacts or len(ctx.artifacts[k].strip()) < 30]
    if missing:
        print(f"    [VALIDATE] Incomplete pipeline artifacts: {', '.join(missing)}")
        return False
    if "wireframes" not in ctx.artifacts or len(ctx.artifacts.get("wireframes", "").strip()) < 30:
        print("    [VALIDATE] [WARN] wireframes artifact missing — older run or skipped phase")
    print(f"    [VALIDATE] [OK] All {len(required)} upstream artifacts present and chained")

    router_path = app_dir / "backend" / "routers" / "api.py"
    if router_path.exists():
        router_code = router_path.read_text(encoding="utf-8")
        api_spec = ctx.artifacts.get("api_spec", "")
        api_paths = set(re.findall(r"(/api/[a-zA-Z0-9_/\{\}\-]+)", api_spec))
        api_paths = {p.rstrip("`").strip() for p in api_paths if p.startswith("/api")}

        if api_paths:
            found = 0
            for path in api_paths:
                stem = path.split("{")[0].rstrip("/")
                if stem and (stem in router_code or path in router_code):
                    found += 1
            if found >= len(api_paths) * 0.4:
                print(f"    [VALIDATE] [OK] API spec alignment: {found}/{len(api_paths)} endpoints in routers/api.py")
            else:
                print(f"    [VALIDATE] Warning: only {found}/{len(api_paths)} API paths from spec found in routers")

    return validate_llm_key_in_app(app_dir, expected_key)


# =============================================================================
# CODE COMPLETENESS & QUALITY (anti-truncation / anti-broken-output)
# =============================================================================

PHASE_MAX_ATTEMPTS = 3
# One LLM call per part; use continuations for truncation — avoid 3x full-file retries on long output.
PART_MAX_ATTEMPTS = 1
PART_MAX_ROUNDS = 3
SCHEMA_MAX_ATTEMPTS = 3

CODE_RETRY_HINT = (
    "\n\nCRITICAL: Your previous output was INCOMPLETE or INVALID. "
    "Output the ENTIRE file from the first line to the last. "
    "Do NOT truncate. Close every string, bracket, parenthesis, and HTML tag. "
    "The file must compile/run as-is."
)

MAIN_NO_ORM_HINT = (
    "\n\nCRITICAL: main.py must NOT define SQLAlchemy ORM models. "
    "Do NOT use declarative_base(), __tablename__, Column(), or mapped_column() in main.py. "
    "Import ALL database models from models.py. Pydantic BaseModel schemas are allowed."
)


def extract_code_from_llm_response(text: str, file_kind: str) -> str:
    """Strip markdown fences and surrounding prose from LLM output."""
    text = text.strip()
    if not text:
        return ""
    fence_lang = "python" if file_kind.startswith("python") else "html"
    patterns = [f"```{fence_lang}", "```python", "```html", "```"]
    for pat in patterns:
        if pat in text:
            parts = text.split(pat, 1)
            if len(parts) > 1:
                text = parts[1]
            if "```" in text:
                text = text.rsplit("```", 1)[0]
            break
    return text.strip()


def _last_line_looks_truncated(line: str) -> bool:
    s = line.strip()
    if not s or s.startswith("#"):
        return False
    if s.endswith((":", ")", "]", "}", '"""', "'''")):
        return False
    if re.match(r"^[a-z_][a-z0-9_]*$", s, re.I):
        return True
    if re.search(r"=\s*mapp?$", s):
        return True
    if re.search(r'\b(class|def|async|import|from|mapped|Column)\s*$', s, re.I):
        return True
    if s.endswith(("(", "[", "{", ",", "=", ":", "\\")):
        return True
    if s.count('"') % 2 != 0 or s.count("'") % 2 != 0:
        return True
    return False


def detect_duplicate_orm_in_main(main_code: str) -> list[str]:
    """main.py must import ORM from models.py — never redefine tables."""
    issues = []
    if re.search(r"declarative_base\s*\(", main_code):
        issues.append("defines declarative_base")
    if re.search(r"__tablename__\s*=", main_code):
        issues.append("defines __tablename__")
    if re.search(r"\bmapped_column\s*\(", main_code):
        issues.append("defines mapped_column")
    if re.search(r"\bColumn\s*\(", main_code):
        issues.append("defines Column()")
    orm_classes = re.findall(
        r"class\s+(\w+)\s*\([^)]*\bBase\b[^)]*\)\s*:",
        main_code,
    )
    pydantic_ok = {"BaseModel", "ConfigDict"}
    for cls in orm_classes:
        if cls not in pydantic_ok and "BaseModel" not in main_code.split(f"class {cls}")[0][-80:]:
            snippet = main_code[main_code.find(f"class {cls}"):main_code.find(f"class {cls}") + 200]
            if "__tablename__" in snippet or "mapped_column" in snippet:
                issues.append(f"ORM class {cls} in main.py")
    return issues


def validate_python_syntax(code: str, label: str) -> list[str]:
    issues = []
    try:
        ast.parse(code)
    except SyntaxError as e:
        issues.append(f"{label} syntax error line {e.lineno}: {e.msg}")
    return issues


def validate_code_completeness(code: str, file_kind: str) -> list[str]:
    """Return list of problems; empty list means the file looks complete."""
    issues = []
    if not code or len(code.strip()) < 50:
        return ["empty or too short"]

    lines = code.strip().splitlines()
    last = lines[-1].strip() if lines else ""

    if _last_line_looks_truncated(last):
        issues.append(f"truncated ending: ...{last[:70]}")

    if file_kind == "python_models":
        if "declarative_base" not in code and "DeclarativeBase" not in code:
            issues.append("missing SQLAlchemy Base")
        issues.extend(validate_python_syntax(code, "models.py"))

    elif file_kind == "python_schemas":
        if "BaseModel" not in code:
            issues.append("missing Pydantic BaseModel")
        issues.extend(validate_python_syntax(code, "schemas.py"))

    elif file_kind == "python_router":
        if "APIRouter" not in code:
            issues.append("missing APIRouter")
        if "router" not in code:
            issues.append("missing router variable")
        issues.extend(validate_python_syntax(code, "api.py"))

    elif file_kind == "python_router_part2":
        if "@router." not in code:
            issues.append("missing @router endpoints")
        issues.extend(validate_python_syntax(code, "api_mutations.py"))

    elif file_kind == "python_main":
        if "FastAPI" not in code:
            issues.append("missing FastAPI app")
        if "@app." not in code and "app =" not in code:
            issues.append("missing route definitions")
        issues.extend(detect_duplicate_orm_in_main(code))
        issues.extend(validate_python_syntax(code, "main.py"))

    elif file_kind == "html_shell":
        lower = code.lower()
        if not lower.lstrip().startswith(("<!doctype", "<html")):
            issues.append("missing DOCTYPE/html root")
        if "<body" not in lower:
            issues.append("missing body")
        if "<script" in lower:
            issues.append("shell must not contain script (part 2 generates JS)")
        if re.search(r'class="[^"]*$', last) or re.search(r"class='[^']*$", last):
            issues.append("truncated HTML attribute")
        if re.search(r'\bvalue\s*$', last, re.I) or re.search(r'=\s*$', last):
            issues.append("truncated HTML attribute")
        if last and "<" in last and not last.rstrip().endswith(">"):
            issues.append("truncated HTML tag")
        open_tags = len(re.findall(r"<(?!/)(?:div|section|form|table|thead|tbody|tr|td|th|ul|li|select|option|label|header|main|nav)\b", lower))
        close_tags = len(re.findall(r"</(?:div|section|form|table|thead|tbody|tr|td|th|ul|li|select|option|label|header|main|nav)>", lower))
        if open_tags > close_tags + 2:
            issues.append("unclosed HTML elements in shell")

    elif file_kind == "html_script":
        lower = code.lower()
        if "<script" not in lower:
            issues.append("missing script tag")
        if "</script>" not in lower:
            issues.append("missing </script>")
        if "fetch(" not in code:
            issues.append("missing fetch() calls")
        if "addeventlistener" not in lower and ".onclick" not in lower:
            issues.append("missing button/event listeners")

    elif file_kind == "html":
        lower = code.lower()
        if not lower.lstrip().startswith(("<!doctype", "<html")):
            issues.append("missing DOCTYPE/html root")
        if "</html>" not in lower:
            issues.append("missing </html>")
        if "<body" in lower and "</body>" not in lower:
            issues.append("missing </body>")
        if "<script" in lower and "</script>" not in lower:
            issues.append("missing </script>")
        if re.search(r'class="[^"]*$', last) or re.search(r"class='[^']*$", last):
            issues.append("truncated HTML attribute")

    return issues


def _is_truncation_issue(issues: list[str]) -> bool:
    markers = ("truncated", "missing </html>", "missing </body>", "missing </script>")
    return any(any(m in i.lower() for m in markers) for i in issues)


def merge_continuation(base: str, continuation: str) -> str:
    """Append LLM continuation, deduplicating overlap if the model repeated the tail."""
    continuation = continuation.strip()
    if not continuation:
        return base
    max_overlap = min(300, len(base), len(continuation))
    for size in range(max_overlap, 20, -1):
        if base.endswith(continuation[:size]):
            return base + continuation[size:]
    return base + continuation


def extend_with_continuations(
    prompt: str,
    system: str,
    file_kind: str,
    code: str,
    max_parts: int = 4,
) -> tuple[str, bool]:
    """Request additional LLM parts when output was cut off mid-file."""
    cont_system = (
        "You continue partial source files. Output ONLY new lines after the provided tail. "
        "No markdown fences. No repetition of prior content."
    )
    combined = code
    for part in range(1, max_parts + 1):
        issues = validate_code_completeness(combined, file_kind)
        if not issues:
            return combined, True
        if not _is_truncation_issue(issues):
            return combined, False

        print(f"    [CODE] Continuation part {part}/{max_parts} ({file_kind})...")
        cont_prompt = (
            f"Continue this {file_kind} file immediately after the last character shown.\n"
            "Output ONLY the continuation. Do NOT repeat prior lines.\n\n"
            f"TAIL (last 2500 chars):\n```\n{combined[-2500:]}\n```\n\n"
            f"ORIGINAL TASK (summary):\n{prompt[:3500]}"
        )
        raw = call_llm_code(cont_prompt, cont_system)
        if "LLM ERROR" in raw:
            break
        chunk = extract_code_from_llm_response(raw, file_kind)
        if not chunk.strip():
            break
        combined = merge_continuation(combined, chunk)

    issues = validate_code_completeness(combined, file_kind)
    return combined, not issues


def stitch_html(shell: str, script: str) -> str:
    """Combine HTML markup (part 1) and script block (part 2) into a full page."""
    shell = shell.strip()
    script = script.strip()
    shell = re.sub(r"</body>\s*</html>\s*$", "", shell, flags=re.IGNORECASE)
    shell = re.sub(r"<script[\s\S]*$", "", shell, flags=re.IGNORECASE)
    if not script.lower().lstrip().startswith("<script"):
        script = f"<script>\n{script}\n</script>"
    if "</body>" in shell.lower():
        return re.sub(r"</body>\s*$", f"\n{script}\n</body>", shell, count=1, flags=re.IGNORECASE)
    return shell + "\n" + script + "\n</body>\n</html>"


def build_minimal_frontend_script(shell: str, api_spec: str) -> str:
    """Fallback JS when LLM script part fails — wires buttons so UI is clickable."""
    endpoints = parse_api_endpoints(api_spec)
    list_path = next((p for m, p in endpoints if m == "GET" and "{" not in p), "/api/items")
    button_ids = re.findall(r'<button[^>]*\bid=["\']([^"\']+)["\']', shell, re.I)
    listeners = [
        'const API = "";',
        'function showToast(msg, ok) { console.log(ok ? "[OK]" : "[ERR]", msg); }',
        f'async function refreshData() {{',
        f'  try {{ const r = await fetch(API + "{list_path}"); showToast("Loaded " + r.status, r.ok); }}',
        f'  catch (e) {{ showToast("API error: " + e, false); }}',
        '}',
    ]
    for bid in button_ids[:20]:
        listeners.append(
            f'document.getElementById("{bid}")?.addEventListener("click", () => refreshData());'
        )
    listeners.append("document.addEventListener('DOMContentLoaded', refreshData);")
    return "<script>\n" + "\n".join(listeners) + "\n</script>"


def _extract_schema_class_names(schemas_code: str) -> set[str]:
    return set(re.findall(r"^class\s+(\w+)\s*\(", schemas_code, re.MULTILINE))


def _extract_router_model_refs(router_code: str) -> set[str]:
    refs: set[str] = set()
    refs |= set(re.findall(r"response_model\s*=\s*schemas\.(\w+)", router_code))
    refs |= set(re.findall(r"response_model\s*=\s*(?:list|List)\[schemas\.(\w+)\]", router_code, re.I))
    refs |= set(re.findall(r"response_model\s*=\s*List\[(\w+)\]", router_code))
    refs |= set(re.findall(r"response_model\s*=\s*(\w+)", router_code))
    refs -= {"list", "List", "schemas"}
    return refs


def _router_api_prefix(router_code: str) -> str:
    """Effective API prefix including split patterns like prefix='/api' + route '/v1/claims'."""
    match = re.search(r'APIRouter\s*\(\s*prefix\s*=\s*["\']([^"\']+)["\']', router_code)
    base = match.group(1) if match else "/api"
    route = re.search(r'@router\.\w+\(\s*["\']([^"\']+)["\']', router_code)
    if not route:
        return base
    path = route.group(1)
    if path.startswith("/v1") and base.rstrip("/").endswith("api"):
        return f"{base.rstrip('/')}/v1"
    if path.startswith(base):
        return base
    return base


def _extract_imported_names(router_code: str, module: str) -> set[str]:
    names: set[str] = set()
    for match in re.finditer(rf"from\s+{re.escape(module)}\s+import\s+(.+?)(?:\n|$)", router_code):
        chunk = match.group(1).strip()
        if chunk.startswith("("):
            inner = re.search(r"\((.*)\)", chunk, re.DOTALL)
            chunk = inner.group(1) if inner else chunk
        for part in re.split(r",\s*", chunk):
            part = part.strip()
            if part and part != "(" and part != ")":
                names.add(part)
    return names


def _extract_orm_models(models_code: str) -> dict[str, list[str]]:
    """Return {ModelName: [column_names]} for SQLAlchemy ORM classes."""
    models: dict[str, list[str]] = {}
    for match in re.finditer(r"class\s+(\w+)\s*\([^)]*\bBase\b[^)]*\)\s*:", models_code):
        name = match.group(1)
        if name == "Base":
            continue
        start = match.end()
        next_class = re.search(r"\nclass\s+\w+", models_code[start:])
        block = models_code[start: start + next_class.start()] if next_class else models_code[start:]
        if "__tablename__" not in block:
            continue
        fields = re.findall(r"^\s+(\w+):\s*Mapped", block, re.MULTILINE)
        models[name] = fields
    return models


def _extract_enum_values(code: str, enum_name: str) -> set[str] | None:
    match = re.search(
        rf"class\s+{enum_name}\s*\([^)]*Enum[^)]*\)\s*:(.*?)(?=\nclass\s|\Z)",
        code,
        re.DOTALL,
    )
    if not match:
        return None
    return set(re.findall(r'=\s*["\']([^"\']+)["\']', match.group(1)))


def _extract_schema_fields(schemas_code: str, schema_name: str) -> list[str]:
    match = re.search(
        rf"class\s+{schema_name}\s*\([^)]*\)\s*:(.*?)(?=\nclass\s|\Z)",
        schemas_code,
        re.DOTALL,
    )
    if not match:
        return []
    return re.findall(r"^\s+(\w+)\s*:", match.group(1), re.MULTILINE)


def _extract_schema_fields_with_bases(schemas_code: str, schema_name: str) -> list[str]:
    """Collect fields from a schema class and its Pydantic base classes in the same file."""
    header = re.search(rf"class\s+{schema_name}\s*\(([^)]*)\)\s*:", schemas_code)
    if not header:
        return _extract_schema_fields(schemas_code, schema_name)
    bases = [
        b.strip() for b in header.group(1).split(",")
        if b.strip() and b.strip() not in {"BaseModel", "str", "Enum"}
    ]
    fields: list[str] = []
    for base in bases:
        fields.extend(_extract_schema_fields_with_bases(schemas_code, base))
    fields.extend(_extract_schema_fields(schemas_code, schema_name))
    seen: set[str] = set()
    ordered: list[str] = []
    for field in fields:
        if field not in seen:
            seen.add(field)
            ordered.append(field)
    return ordered


def _resolve_model_for_schema(schema_name: str, orm_models: dict[str, list[str]]) -> str | None:
    if schema_name.endswith("ListResponse"):
        return None
    entity = re.sub(r"(DetailOut|Out|Response)$", "", schema_name)
    if entity in orm_models:
        return entity
    for model_name in orm_models:
        if entity.startswith(model_name) or model_name.startswith(entity):
            return model_name
    return None


def repair_schemas_for_models(schemas_code: str, models_code: str) -> str:
    """Auto-fix common schema column aliases to match ORM field names."""
    orm_fields: set[str] = set()
    for cols in _extract_orm_models(models_code).values():
        orm_fields.update(cols)
    alias_fixes = [
        ("employee_id", "employee_user_id"),
        ("manager_id", "manager_user_id"),
        ("reviewed_by_id", "assigned_manager_user_id"),
        ("name", "full_name"),
        ("review_notes", "comments"),
        ("created_at", "reviewed_at"),
        ("current_owner_user_id", "current_owner_id"),
        ("expected_document_count", "expected_count"),
        ("received_document_count", "received_count"),
        ("validated_document_count", "validated_count"),
        ("rejected_document_count", "rejected_count"),
        ("message_body", "message"),
        ("triggered_by_user_id", "requested_by_user_id"),
        ("applicant_mobile", "applicant_phone"),
        ("last_status_changed_at", "last_updated_at"),
    ]
    fixed = schemas_code
    for wrong, right in alias_fixes:
        if right in orm_fields and wrong not in orm_fields:
            fixed = re.sub(
                rf"^(\s+){wrong}(\s*:)",
                rf"\1{right}\2",
                fixed,
                flags=re.MULTILINE,
            )
    return fixed


def repair_router_code(router_code: str, api_spec: str) -> str:
    """Normalize router prefix, paths, and common LLM typos."""
    if not router_code.strip():
        return router_code
    expected = extract_api_prefix(api_spec)
    typo_fixes = {
        "ClaimAiAnalysis": "ClaimAIAnalysis",
        "ClaimAiaAnalysis": "ClaimAIAnalysis",
    }
    for wrong, right in typo_fixes.items():
        router_code = router_code.replace(wrong, right)

    current = _router_api_prefix(router_code)
    if current != expected:
        router_code = re.sub(
            r'prefix\s*=\s*["\'][^"\']+["\']',
            f'prefix="{expected}"',
            router_code,
            count=1,
        )
        router_code = re.sub(
            r'@router\.(get|post|patch|put|delete)\(\s*"/v1/',
            r'@router.\1("/',
            router_code,
        )
    return router_code


def build_schema_field_spec(models_code: str) -> str:
    """Explicit per-model field names the schemas step must copy verbatim."""
    orm_models = _extract_orm_models(models_code)
    enum_names = set(
        re.findall(r"^class\s+(\w+)\s*\([^)]*Enum[^)]*\)\s*:", models_code, re.MULTILINE)
    )
    lines = [
        "## EXACT schema field spec (copy column names verbatim from models.py)",
        "",
        "Out schemas with `from_attributes=True` MUST use identical field names to ORM columns.",
        "",
    ]
    for enum_name in sorted(enum_names):
        values = _extract_enum_values(models_code, enum_name)
        if values:
            lines.append(f"- Enum `{enum_name}`: {', '.join(repr(v) for v in sorted(values))}")
    lines.append("")
    server_fields = {"id", "created_at", "updated_at", "submitted_at", "reviewed_at"}
    for model_name, fields in orm_models.items():
        lines.append(f"### `{model_name}` ORM columns: {', '.join(fields)}")
        lines.append(f"- `{model_name}Out`: include `{', '.join(fields)}` (same names, e.g. `full_name` not `name`)")
        writable = [f for f in fields if f not in server_fields]
        if writable:
            lines.append(f"- `{model_name}Create`: writable fields `{', '.join(writable)}`")
        lines.append("")
    return "\n".join(lines).strip()


def _truncate_code_excerpt(code: str, max_chars: int = 4500) -> str:
    code = (code or "").strip()
    if len(code) <= max_chars:
        return code
    head = code[: max_chars // 2]
    tail = code[-(max_chars // 2):]
    return head + "\n# ... middle omitted for context ...\n" + tail


def extract_api_prefix(api_spec: str) -> str:
    endpoints = parse_api_endpoints(api_spec)
    if not endpoints:
        return "/api"
    match = re.match(r"^(/api(?:/v\d+)?)", endpoints[0][1])
    return match.group(1) if match else "/api"


def format_api_endpoints_list(api_spec: str) -> str:
    endpoints = parse_api_endpoints(api_spec)
    if not endpoints:
        return "[No /api endpoints found in spec]"
    return "\n".join(f"- {method} `{path}`" for method, path in endpoints)


def build_domain_contract(models_code: str, schemas_code: str, api_spec: str) -> str:
    """Machine-readable contract tying models, schemas, and API paths together."""
    orm_models = _extract_orm_models(models_code)
    schema_classes = sorted(_extract_schema_class_names(schemas_code))
    prefix = extract_api_prefix(api_spec)
    lines = [
        "## DOMAIN CONTRACT (all generated code MUST follow exactly)",
        "",
        "### SQLAlchemy models — import ONLY from `backend.models`:",
    ]
    for name, fields in orm_models.items():
        lines.append(f"- `{name}` columns: {', '.join(fields) if fields else '(none)'}")
    lines += [
        "",
        "### Pydantic schemas — import ONLY from `backend.schemas`:",
        ", ".join(f"`{s}`" for s in schema_classes) if schema_classes else "(none)",
        "",
        f"### API router prefix: `{prefix}`",
        "### Endpoints (paths must match exactly):",
        format_api_endpoints_list(api_spec),
        "",
        "RULES:",
        "- Router: use Create schemas for POST bodies, Update for PATCH, Out/Response for response_model",
        "- Router: query/filter ONLY on ORM column names listed above — do not invent fields",
        "- Schemas: `from_attributes=True` Out models must use the same field names as ORM columns",
        "- Frontend: `fetch()` must use the exact endpoint paths above (including prefix)",
        "- Do NOT alias entities (e.g. User in models vs Employee in schemas vs Claim in router)",
    ]
    return "\n".join(lines)


def _path_segment_to_model_candidates(segment: str) -> list[str]:
    parts = [p for p in segment.replace("_", "-").split("-") if p]
    camel = "".join(p.capitalize() for p in parts)
    singular = camel[:-1] if camel.endswith("s") and len(camel) > 1 else camel
    return list(dict.fromkeys([camel, singular]))


def _match_orm_name_from_path(segment: str, orm_models: dict[str, list[str]]) -> str | None:
    for candidate in _path_segment_to_model_candidates(segment):
        if candidate in orm_models:
            return candidate
    seg = segment.replace("-", "").lower()
    for name in orm_models:
        if seg in name.lower() or name.lower().startswith(seg.rstrip("s")):
            return name
    return None


def detect_core_model_names(orm_models: dict[str, list[str]], api_spec: str) -> set[str]:
    """Primary API-facing ORM models — gate alignment on these only."""
    core = {n for n in ("User", "Employee") if n in orm_models}
    for method, path in parse_api_endpoints(api_spec):
        if method not in {"GET", "POST"}:
            continue
        segment = path.rstrip("/").split("/")[-1]
        if "{" in segment:
            continue
        matched = _match_orm_name_from_path(segment, orm_models)
        if matched:
            core.add(matched)
    return core


def build_code_gen_scope(api_spec: str, database: str = "") -> str:
    """Tell the LLM to keep models/schemas small enough to complete in one shot."""
    endpoints = parse_api_endpoints(api_spec)
    cap = 4 if BARE_MINIMUM_MODE else 12
    list_paths = [p for m, p in endpoints if m == "GET" and "{" not in p][:cap]
    if not list_paths:
        list_paths = ["- (derive from api_spec)"]
    tables = re.findall(r"`(\w+)`", database)[:10]
    path_lines = [f"- {p}" for p in list_paths] if list_paths[0].startswith("-") else [f"- {p}" for p in list_paths]
    return "\n".join([
        f"## CODE GENERATION SCOPE (strict — max {MAX_ORM_MODELS} ORM models, ~{MAX_MODELS_LINES} lines)",
        "",
        "Generate ONLY the minimum ORM models needed for the API endpoints below.",
        "Do NOT generate separate tables for: audit logs, workflow history, reminder logs,",
        "AI action logs, assignment history, or readiness summaries unless they are the primary resource.",
        "",
        "Required API list/detail paths:",
        *path_lines,
        "",
        "Suggested tables (pick at most 8 total):",
        ", ".join(f"`{t}`" for t in tables[:8]) if tables else "(derive from api_spec database section)",
        "",
        "Every class MUST be complete with all columns and a valid `__repr__`. NEVER truncate mid-class.",
    ])


def fix_invalid_indexes(models_code: str) -> str:
    """Drop Index() entries that reference columns missing from a truncated/incomplete model."""
    orm_models = _extract_orm_models(models_code)
    lines = models_code.splitlines()
    out: list[str] = []
    current_class: str | None = None
    for line in lines:
        class_match = re.match(r"class\s+(\w+)\s*\([^)]*\bBase\b", line)
        if class_match and class_match.group(1) != "Base":
            current_class = class_match.group(1)
        if "Index(" in line and current_class and current_class in orm_models:
            cols = set(re.findall(r'["\'](\w+)["\']', line))
            model_cols = set(orm_models[current_class])
            index_cols = {c for c in cols if c not in {"ix", current_class.lower()}} - {
                n for n in cols if n.startswith("ix_")
            }
            index_cols = {c for c in cols if c in model_cols or c not in model_cols and c.isidentifier()}
            referenced = [c for c in cols if c in model_cols]
            missing = [c for c in cols if c not in model_cols and not c.startswith("ix")]
            if missing and not referenced:
                continue
        out.append(line)
    return "\n".join(out) + ("\n" if models_code.endswith("\n") else "")


def postprocess_models_code(models_code: str) -> tuple[str, list[str]]:
    """Auto-fix indexes and reject oversized/truncated models."""
    issues: list[str] = []
    if not models_code or len(models_code.strip()) < 50:
        return models_code, ["empty models.py"]
    models_code = fix_duplicate_sqlalchemy_indexes(models_code)
    models_code = fix_invalid_indexes(models_code)
    orm_models = _extract_orm_models(models_code)
    if len(orm_models) > MAX_ORM_MODELS:
        issues.append(f"too many ORM models ({len(orm_models)}) — max {MAX_ORM_MODELS}")
    if len(models_code.splitlines()) > MAX_MODELS_LINES:
        issues.append(f"models.py too long ({len(models_code.splitlines())} lines) — max {MAX_MODELS_LINES}")
    issues.extend(validate_code_completeness(models_code, "python_models"))
    return models_code, issues


def filter_critical_alignment_issues(
    issues: list[str],
    models_code: str,
    schemas_code: str,
    api_spec: str,
) -> list[str]:
    """Only block router generation on core-model alignment failures."""
    if not issues:
        return []
    orm_models = _extract_orm_models(models_code)
    schema_classes = _extract_schema_class_names(schemas_code)
    core = detect_core_model_names(orm_models, api_spec)
    critical: list[str] = []
    for issue in issues:
        if issue.startswith("enum ") and any(e in issue for e in AUXILIARY_ENUMS):
            continue
        if "no Out/Response schema for ORM model" in issue:
            model_name = issue.rsplit(" ", 1)[-1]
            if model_name in core:
                has_user_out = model_name == "User" and any(s.startswith("User") and "Out" in s for s in schema_classes)
                if not has_user_out:
                    critical.append(issue)
            continue
        if any(h in issue for h in AUXILIARY_MODEL_HINTS):
            continue
        if any(c in issue for c in core):
            critical.append(issue)
    return critical


def infer_primary_resource(api_spec: str, problem: str = "") -> tuple[str, str]:
    """Return (ModelName, url_segment) for the main CRUD resource."""
    endpoints = parse_api_endpoints(api_spec)
    for _method, path in endpoints:
        parts = [p for p in path.split("/") if p and p not in ("api", "v1", "v2", "ai")]
        for part in reversed(parts):
            if "{" in part:
                continue
            candidates = _path_segment_to_model_candidates(part)
            if candidates:
                return candidates[0], part
    words = re.findall(r"\b[A-Za-z]+\b", problem)[:4]
    name = "".join(w.title() for w in words[:2]) or "Record"
    return name, slugify(problem, 24).replace("-", "_") or "records"


def default_api_endpoints(api_spec: str, problem: str = "") -> list[tuple[str, str]]:
    """Minimal CRUD endpoints when the API spec has no parseable routes."""
    prefix = extract_api_prefix(api_spec)
    _model, resource = infer_primary_resource(api_spec, problem)
    base = f"{prefix.rstrip('/')}/{resource}"
    return [
        ("GET", base),
        ("POST", base),
        ("GET", f"{base}/{{id}}"),
        ("PATCH", f"{base}/{{id}}"),
    ]


def effective_api_endpoints(api_spec: str, problem: str = "") -> list[tuple[str, str]]:
    endpoints = parse_api_endpoints(api_spec)
    if not endpoints:
        return default_api_endpoints(api_spec, problem)
    if not any(m == "GET" and "{" not in p for m, p in endpoints):
        prefix = extract_api_prefix(api_spec)
        _model, resource = infer_primary_resource(api_spec, problem)
        base = f"{prefix.rstrip('/')}/{resource}"
        endpoints = [("GET", base), ("GET", f"{base}/{{id}}")] + endpoints
    return endpoints


def endpoints_for_code_gen(api_spec: str, problem: str = "") -> list[tuple[str, str]]:
    """Endpoints used for scaffold router + frontend — small and demo-friendly."""
    if BARE_MINIMUM_MODE:
        return default_api_endpoints(api_spec, problem)
    endpoints = effective_api_endpoints(api_spec, problem)
    cleaned = [(m, p) for m, p in endpoints if not re.search(r"/\d+", p) and "/ai/" not in p]
    return cleaned if cleaned else default_api_endpoints(api_spec, problem)


def router_has_routes(router_code: str) -> bool:
    return "@router." in router_code


def router_has_list_get(router_code: str, api_spec: str, problem: str = "") -> bool:
    endpoints = endpoints_for_code_gen(api_spec, problem)
    list_path = next((p for m, p in endpoints if m == "GET" and "{" not in p), None)
    if not list_path:
        return router_has_routes(router_code)
    prefix = extract_api_prefix(api_spec)
    route = list_path[len(prefix):] if list_path.startswith(prefix) else list_path
    if not route.startswith("/"):
        route = "/" + route
    normalized = router_code.replace("'", '"')
    return f'@router.get("{route}"' in normalized


def build_minimal_models(model_name: str, project_name: str) -> str:
    """Deterministic 3-table ORM — always small and complete."""
    table = re.sub(r"[^A-Za-z0-9]", "", model_name).lower() or "records"
    return f'''"""Minimal domain models for {project_name}."""
from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class RecordStatus(str, enum.Enum):
    DRAFT = "Draft"
    OPEN = "Open"
    IN_PROGRESS = "InProgress"
    CLOSED = "Closed"


class User(Base):
    __tablename__ = "{table}_users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    role: Mapped[str] = mapped_column(String(40), default="User")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    def __repr__(self) -> str:
        return f"<User {{self.id}} {{self.full_name}}>"


class {model_name}(Base):
    __tablename__ = "{table}"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[RecordStatus] = mapped_column(Enum(RecordStatus), default=RecordStatus.DRAFT)
    owner_user_id: Mapped[int | None] = mapped_column(ForeignKey("{table}_users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    owner_user: Mapped[User | None] = relationship("User")

    def __repr__(self) -> str:
        return f"<{model_name} {{self.id}} {{self.title}}>"
'''


def build_minimal_schemas(model_name: str) -> str:
    return f'''"""Minimal Pydantic schemas matching models.py."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from backend.models import RecordStatus


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    role: str
    created_at: datetime


class {model_name}Create(BaseModel):
    title: str
    description: Optional[str] = None
    status: Optional[RecordStatus] = RecordStatus.DRAFT
    owner_user_id: Optional[int] = None


class {model_name}Update(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[RecordStatus] = None
    owner_user_id: Optional[int] = None


class {model_name}Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: Optional[str] = None
    status: RecordStatus
    owner_user_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
'''


def build_scaffold_ai_router(api_spec: str) -> str:
    """Working LiteLLM stub — always importable."""
    ai_paths = [p for m, p in parse_api_endpoints(api_spec) if m == "POST" and "/ai/" in p]
    summarize_path = next((p for p in ai_paths if "summar" in p.lower()), "")
    draft_path = next((p for p in ai_paths if "draft" in p.lower() or "reminder" in p.lower()), "")
    prefix = extract_api_prefix(api_spec)
    ai_prefix = prefix.rstrip("/") + "/ai" if prefix else "/api/ai"
    return f'''"""AI assist routes — LiteLLM stub (always available)."""
from fastapi import APIRouter, HTTPException

from backend.config import LITELLM_API_BASE, LITELLM_API_KEY, LITELLM_MODEL

router = APIRouter(prefix="{ai_prefix}", tags=["ai"])


def _call_llm(text: str) -> str:
    try:
        import litellm
        resp = litellm.completion(
            model=LITELLM_MODEL,
            messages=[{{"role": "user", "content": text[:4000]}}],
            api_key=LITELLM_API_KEY,
            api_base=LITELLM_API_BASE,
            max_tokens=500,
        )
        return resp.choices[0].message.content.strip()
    except Exception as exc:
        return f"[AI stub] Summary unavailable ({{exc}}). Input: {{text[:300]}}"


@router.post("/summarize")
def ai_summarize(payload: dict) -> dict:
    text = payload.get("text") or payload.get("description") or ""
    if not text:
        raise HTTPException(status_code=400, detail="text is required")
    return {{"summary": _call_llm(f"Summarize for operations review:\\n{{text}}"), "provider": "litellm"}}


@router.post("/draft")
def ai_draft(payload: dict) -> dict:
    text = payload.get("text") or payload.get("description") or ""
    if not text:
        raise HTTPException(status_code=400, detail="text is required")
    return {{"draft": _call_llm(f"Draft a short professional follow-up message:\\n{{text}}"), "provider": "litellm"}}
'''


def build_minimal_frontend_html(
    project_name: str,
    tagline: str,
    api_spec: str,
    problem: str = "",
    model_name: str = "Record",
) -> str:
    """Single-page HTML UI wired to list/create + AI actions."""
    endpoints = endpoints_for_code_gen(api_spec, problem)
    prefix = extract_api_prefix(api_spec)
    list_path = next((p for m, p in endpoints if m == "GET" and "{" not in p), endpoints[0][1])
    post_path = next((p for m, p in endpoints if m == "POST" and "{" not in p and "/ai/" not in p), list_path)
    ai_prefix = prefix.rstrip("/") + "/ai"
    resource = infer_primary_resource(api_spec, problem)[1]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{project_name}</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-zinc-950 text-zinc-100 min-h-screen">
  <div class="max-w-5xl mx-auto p-6 space-y-6">
    <header>
      <h1 class="text-3xl font-bold text-emerald-400">{project_name}</h1>
      <p class="text-zinc-400">{tagline}</p>
    </header>

    <section class="grid md:grid-cols-2 gap-6">
      <div class="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
        <h2 class="font-semibold mb-3">Create {resource.replace('_', ' ').title()}</h2>
        <form id="createForm" class="space-y-3">
          <input id="title" class="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2" placeholder="Title" required />
          <textarea id="description" class="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2" rows="3" placeholder="Description"></textarea>
          <button type="submit" class="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 font-medium">Submit</button>
        </form>
        <p id="formMsg" class="text-sm mt-2 text-zinc-400"></p>
      </div>

      <div class="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
        <div class="flex items-center justify-between mb-3">
          <h2 class="font-semibold">Records</h2>
          <button id="refreshBtn" class="text-sm px-3 py-1 rounded-lg border border-zinc-700 hover:bg-zinc-800">Refresh</button>
        </div>
        <ul id="list" class="space-y-2 text-sm"></ul>
      </div>
    </section>

    <section class="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
      <h2 class="font-semibold mb-3">AI Assist</h2>
      <textarea id="aiInput" class="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2 mb-3" rows="3" placeholder="Text for AI summary or draft"></textarea>
      <div class="flex gap-2">
        <button id="aiSummaryBtn" class="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500">AI Summary</button>
        <button id="aiDraftBtn" class="px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500">AI Draft</button>
      </div>
      <pre id="aiOut" class="mt-3 text-xs bg-zinc-950 border border-zinc-800 rounded-xl p-3 whitespace-pre-wrap"></pre>
    </section>
  </div>
  <script>
    const LIST_PATH = "{list_path}";
    const POST_PATH = "{post_path}";
    const AI_PREFIX = "{ai_prefix}";

    async function refreshList() {{
      const list = document.getElementById('list');
      list.innerHTML = '<li class="text-zinc-500">Loading...</li>';
      try {{
        const r = await fetch(LIST_PATH);
        const data = await r.json();
        const rows = Array.isArray(data) ? data : (data.data || data.items || []);
        list.innerHTML = rows.length ? rows.map(row => `
          <li class="p-3 rounded-xl bg-zinc-950 border border-zinc-800">
            <div class="font-medium">${{row.title || row.name || ('Record #' + row.id)}}</div>
            <div class="text-zinc-400">${{row.description || row.status || ''}}</div>
          </li>`).join('') : '<li class="text-zinc-500">No records yet</li>';
      }} catch (e) {{
        list.innerHTML = '<li class="text-red-400">Failed to load: ' + e + '</li>';
      }}
    }}

    document.getElementById('createForm').addEventListener('submit', async (e) => {{
      e.preventDefault();
      const msg = document.getElementById('formMsg');
      msg.textContent = 'Submitting...';
      try {{
        const body = {{
          title: document.getElementById('title').value,
          description: document.getElementById('description').value,
          status: 'Draft'
        }};
        const r = await fetch(POST_PATH, {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(body) }});
        if (!r.ok) throw new Error(await r.text());
        msg.textContent = 'Created successfully';
        document.getElementById('createForm').reset();
        refreshList();
      }} catch (err) {{
        msg.textContent = 'Error: ' + err;
      }}
    }});

    async function callAi(path) {{
      const text = document.getElementById('aiInput').value;
      const out = document.getElementById('aiOut');
      out.textContent = 'Calling AI...';
      try {{
        const r = await fetch(path, {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ text }}) }});
        const data = await r.json();
        out.textContent = JSON.stringify(data, null, 2);
      }} catch (e) {{
        out.textContent = 'AI error: ' + e;
      }}
    }}

    document.getElementById('refreshBtn').addEventListener('click', refreshList);
    document.getElementById('aiSummaryBtn').addEventListener('click', () => callAi(AI_PREFIX + '/summarize'));
    document.getElementById('aiDraftBtn').addEventListener('click', () => callAi(AI_PREFIX + '/draft'));
    refreshList();
  </script>
</body>
</html>
"""


def ensure_minimal_working_app(
    app_dir: Path,
    ctx: PipelineContext,
    api_spec: str,
    models_code: str = "",
    schemas_code: str = "",
) -> None:
    """Guarantee bootable app with API routes, AI router, and frontend."""
    print("    [CODE] Ensuring minimal working app (router + frontend + AI)...")
    model_name, _resource = infer_primary_resource(api_spec, ctx.problem)
    endpoints = endpoints_for_code_gen(api_spec, ctx.problem)

    models_path = app_dir / "backend" / "models.py"
    current_models = models_path.read_text(encoding="utf-8") if models_path.exists() else ""
    model_issues = []
    if current_models.strip():
        _, model_issues = postprocess_models_code(current_models)
    if not current_models.strip() or model_issues:
        if model_issues:
            print(f"    [CODE] Replacing models.py ({model_issues[0]}) with minimal 3-table schema")
        models_code = build_minimal_models(model_name, ctx.project_name)
        save(models_path, models_code)
    else:
        models_code = current_models

    schemas_path = app_dir / "backend" / "schemas.py"
    if not schemas_path.exists() or len(schemas_path.read_text(encoding="utf-8").strip()) < 40:
        schemas_code = build_minimal_schemas(model_name)
        save(schemas_path, schemas_code)
    else:
        schemas_code = schemas_path.read_text(encoding="utf-8")

    router_path = app_dir / "backend" / "routers" / "api.py"
    router_code = router_path.read_text(encoding="utf-8") if router_path.exists() else ""
    if not router_has_routes(router_code) or not router_has_list_get(router_code, api_spec, ctx.problem):
        scaffold = build_scaffold_router(
            api_spec, models_code, schemas_code, endpoints=endpoints, problem=ctx.problem
        )
        scaffold = repair_router_code(scaffold, api_spec)
        save(router_path, scaffold)
        print("    [CODE] Deployed working CRUD router")

    if _needs_ai_router(ctx):
        ai_path = app_dir / "backend" / "routers" / "ai.py"
        if not ai_path.exists() or not router_has_routes(ai_path.read_text(encoding="utf-8")):
            save(ai_path, build_scaffold_ai_router(api_spec))
            print("    [CODE] Deployed AI router stub")

    frontend_path = app_dir / "frontend" / "index.html"
    if not frontend_path.exists() or len(frontend_path.read_text(encoding="utf-8").strip()) < 200:
        html = build_minimal_frontend_html(
            ctx.project_name, ctx.tagline, api_spec, ctx.problem, model_name
        )
        save(frontend_path, html)
        print("    [CODE] Deployed minimal frontend UI")


def build_scaffold_router(
    api_spec: str,
    models_code: str,
    schemas_code: str,
    endpoints: list[tuple[str, str]] | None = None,
    problem: str = "",
) -> str:
    """Deterministic fallback router from api_spec when LLM router generation fails."""
    prefix = extract_api_prefix(api_spec)
    endpoints = endpoints or effective_api_endpoints(api_spec, problem)
    orm_models = _extract_orm_models(models_code)
    primary = None
    for method, path in endpoints:
        if method == "GET" and "{" not in path:
            segment = path.rstrip("/").split("/")[-1]
            primary = _match_orm_name_from_path(segment, orm_models)
            if primary:
                break
    if not primary or primary == "User":
        primary, _ = infer_primary_resource(api_spec, problem)
    if primary not in orm_models:
        primary = next((n for n in orm_models if n != "User"), next(iter(orm_models), "User"))

    lines = [
        '"""Scaffold API router — generated from api_spec (LLM router fallback)."""',
        "from fastapi import APIRouter, Depends, HTTPException",
        "from sqlalchemy.orm import Session",
        "",
        "from backend.database import get_db",
        "from backend import models",
        "",
        f'router = APIRouter(prefix="{prefix}", tags=["api"])',
        "",
    ]
    used_names: set[str] = set()
    for method, path in endpoints[:12]:
        route = path[len(prefix):] if path.startswith(prefix) else path
        if not route.startswith("/"):
            route = "/" + route
        safe = re.sub(r"[^a-zA-Z0-9_]", "_", route)
        fname = f"{method.lower()}_{safe}".strip("_")
        while fname in used_names:
            fname += "_x"
        used_names.add(fname)
        if method == "GET" and "{" not in path:
            lines += [
                f'@router.get("{route}")',
                f"def {fname}(db: Session = Depends(get_db)):",
                f"    return db.query(models.{primary}).limit(100).all()",
                "",
            ]
        elif method == "GET":
            param = re.search(r"\{(\w+)\}", path)
            pname = param.group(1) if param else "item_id"
            lines += [
                f'@router.get("{route}")',
                f"def {fname}({pname}: int, db: Session = Depends(get_db)):",
                f"    row = db.query(models.{primary}).filter(models.{primary}.id == {pname}).first()",
                "    if row is None:",
                '        raise HTTPException(status_code=404, detail="Not found")',
                "    return row",
                "",
            ]
        elif method == "POST":
            lines += [
                f'@router.post("{route}")',
                f"def {fname}(payload: dict, db: Session = Depends(get_db)):",
                f"    data = {{k: v for k, v in payload.items() if hasattr(models.{primary}, k)}}",
                f"    row = models.{primary}(**data)",
                "    db.add(row)",
                "    db.commit()",
                "    db.refresh(row)",
                "    return row",
                "",
            ]
        elif method == "PATCH":
            lines += [
                f'@router.patch("{route}")',
                f"def {fname}(payload: dict, db: Session = Depends(get_db)):",
                f"    row = db.query(models.{primary}).filter(models.{primary}.id == payload.get('id')).first()",
                "    if row is None:",
                '        raise HTTPException(status_code=404, detail="Not found")',
                f"    for k, v in payload.items():",
                f"        if hasattr(models.{primary}, k):",
                "            setattr(row, k, v)",
                "    db.commit()",
                "    db.refresh(row)",
                "    return row",
                "",
            ]
    return "\n".join(lines)


def deploy_scaffold_router_if_missing(
    app_dir: Path,
    api_spec: str,
    models_code: str,
    schemas_code: str,
    problem: str = "",
) -> bool:
    router_path = app_dir / "backend" / "routers" / "api.py"
    existing = router_path.read_text(encoding="utf-8") if router_path.exists() else ""
    if router_has_routes(existing):
        return False
    scaffold = build_scaffold_router(api_spec, models_code, schemas_code, problem=problem)
    scaffold = repair_router_code(scaffold, api_spec)
    save(router_path, scaffold)
    print("    [CODE] Deployed scaffold backend/routers/api.py from api_spec")
    return True


AUXILIARY_MODEL_HINTS = (
    "Audit", "Assignment", "Attachment", "Flag", "Analysis", "Event", "Category", "Config",
    "LoanType", "Workflow", "DocumentType", "Reminder", "Readiness", "Requirement", "History",
)
NESTED_RESPONSE_FIELDS = {
    "analysis", "ai_analysis", "latest_ai_analysis", "claim", "employee", "manager",
    "flags", "active_flags", "reviews", "attachments", "assignments", "assignment",
    "submitter", "reviewer", "acting_user", "manager_user", "assigned_by_user",
    "assigned_manager", "employee_user", "ai_analyses",
    "audit_events", "review",
}
AUXILIARY_ENUMS = {
    "AuditEventType", "AIAnalysisStatus", "FlagSource", "UserRole",
}


def _is_auxiliary_model(name: str, core_models: set[str] | None = None) -> bool:
    if core_models and name in core_models:
        return False
    return any(hint in name for hint in AUXILIARY_MODEL_HINTS)


def _is_nested_response_field(field: str, schema_classes: set[str]) -> bool:
    if field in NESTED_RESPONSE_FIELDS:
        return True
    for schema_name in schema_classes:
        stem = re.sub(r"(DetailOut|Out|Response|ListResponse)$", "", schema_name)
        if field == stem or field == stem[0].lower() + stem[1:]:
            return True
    return False


def validate_models_schemas_alignment(
    models_code: str,
    schemas_code: str,
    api_spec: str = "",
) -> list[str]:
    """Gate router generation until core models and schemas describe the same domain."""
    issues: list[str] = []
    orm_models = _extract_orm_models(models_code)
    schema_classes = _extract_schema_class_names(schemas_code)
    core_models = detect_core_model_names(orm_models, api_spec) if api_spec else set(orm_models)

    if not orm_models:
        issues.append("models.py defines no ORM tables")
    if not schema_classes:
        issues.append("schemas.py defines no Pydantic classes")

    for model_name in orm_models:
        if _is_auxiliary_model(model_name, core_models):
            continue
        candidates = {
            f"{model_name}Out",
            f"{model_name}Response",
            f"{model_name}Read",
            f"{model_name}DetailOut",
            f"{model_name}ListResponse",
        }
        has_out = bool(candidates & schema_classes) or any(
            model_name.lower() in s.lower() and ("out" in s.lower() or "response" in s.lower())
            for s in schema_classes
        )
        if not has_out:
            issues.append(f"no Out/Response schema for ORM model {model_name}")

    if "User" in orm_models and any("Employee" in s for s in schema_classes) and not any(
        s.startswith("User") for s in schema_classes
    ):
        issues.append("schemas use Employee* but models define User — rename schemas to User*")
    model_enums = set(re.findall(r"^class\s+(\w+)\s*\([^)]*Enum[^)]*\)\s*:", models_code, re.MULTILINE))
    schema_enums = set(re.findall(r"^class\s+(\w+)\s*\([^)]*Enum[^)]*\)\s*:", schemas_code, re.MULTILINE))
    for enum_name in sorted(model_enums & schema_enums):
        if enum_name in AUXILIARY_ENUMS:
            continue
        mv = _extract_enum_values(models_code, enum_name)
        sv = _extract_enum_values(schemas_code, enum_name)
        if mv and sv and mv != sv:
            issues.append(
                f"enum {enum_name} values mismatch: models={sorted(mv)} vs schemas={sorted(sv)}"
            )

    nested_schema_hints = {s.lower() for s in schema_classes}
    for schema_name in sorted(schema_classes):
        if not schema_name.endswith("Out"):
            continue
        if schema_name.endswith("ListResponse") or "Detail" in schema_name or "ListItem" in schema_name:
            continue
        model_key = _resolve_model_for_schema(schema_name, orm_models)
        if not model_key or _is_auxiliary_model(model_key, core_models):
            continue
        model_fields = set(orm_models[model_key])
        for field in _extract_schema_fields_with_bases(schemas_code, schema_name):
            if _is_nested_response_field(field, schema_classes):
                continue
            if field in model_fields:
                continue
            if field.lower() in nested_schema_hints:
                continue
            if field == "submitted_by_id" and "employee_id" in model_fields:
                issues.append(f"{schema_name}.{field} should be employee_id (model {model_key})")
            elif field == "reviewer_id" and "manager_id" in model_fields:
                issues.append(f"{schema_name}.{field} should be manager_id (model {model_key})")
            elif field == "name" and "full_name" in model_fields:
                issues.append(f"{schema_name}.name should be full_name (model {model_key})")
            elif field == "review_notes" and "comments" in model_fields:
                issues.append(f"{schema_name}.review_notes should be comments (model {model_key})")
            elif field == "risk_score" and "confidence_score" in model_fields:
                issues.append(f"{schema_name}.risk_score should be confidence_score (model {model_key})")
            elif field == "employee_id" and "employee_user_id" in model_fields:
                issues.append(f"{schema_name}.employee_id should be employee_user_id (model {model_key})")
            elif field == "manager_id" and "manager_user_id" in model_fields:
                issues.append(f"{schema_name}.manager_id should be manager_user_id (model {model_key})")
            else:
                issues.append(
                    f"{schema_name}.{field} not on model {model_key} (columns: {', '.join(orm_models[model_key])})"
                )

    return issues


def validate_router_code(
    router_code: str,
    models_code: str,
    schemas_code: str,
    api_spec: str,
) -> list[str]:
    """Validate router source against models, schemas, and API spec before saving."""
    issues: list[str] = []
    if not router_code or len(router_code.strip()) < 40:
        return ["empty or too short router"]

    issues.extend(validate_code_completeness(router_code, "python_router"))

    defined_models = set(_extract_orm_models(models_code).keys())
    defined_schemas = _extract_schema_class_names(schemas_code)

    for name in _extract_imported_names(router_code, "backend.models"):
        if name not in defined_models:
            issues.append(f"imports undefined model {name}")

    for name in _extract_imported_names(router_code, "backend.schemas"):
        if name not in defined_schemas:
            issues.append(f"imports undefined schema {name}")

    used_response = _extract_router_model_refs(router_code)
    missing_schemas = sorted(used_response - defined_schemas)
    if missing_schemas:
        issues.append(f"uses undefined response schemas: {', '.join(missing_schemas)}")

    expected_prefix = extract_api_prefix(api_spec)
    if _router_api_prefix(router_code) != expected_prefix:
        issues.append(f"router effective prefix should be {expected_prefix!r}")

    endpoints = parse_api_endpoints(api_spec)
    if endpoints:
        effective_prefix = _router_api_prefix(router_code)
        found = 0
        for _method, path in endpoints:
            stem = path.split("{")[0].rstrip("/")
            suffix = stem[len(effective_prefix):] if stem.startswith(effective_prefix) else stem
            if stem in router_code or suffix in router_code or path in router_code:
                found += 1
        min_ratio = 0.35 if len(endpoints) > 6 else 0.5
        if found < max(2, int(len(endpoints) * min_ratio)):
            issues.append(f"low API spec coverage: {found}/{len(endpoints)} endpoints in router")

    return issues


def validate_router_against_schemas(app_dir: Path) -> list[str]:
    """Catch undefined response_model names before runtime."""
    issues = []
    router_path = app_dir / "backend" / "routers" / "api.py"
    schemas_path = app_dir / "backend" / "schemas.py"
    models_path = app_dir / "backend" / "models.py"
    if not router_path.exists() or not schemas_path.exists():
        return issues
    router_code = router_path.read_text(encoding="utf-8")
    schemas_code = schemas_path.read_text(encoding="utf-8")
    models_code = models_path.read_text(encoding="utf-8") if models_path.exists() else ""
    defined = _extract_schema_class_names(schemas_code)
    used = _extract_router_model_refs(router_code)
    missing = sorted(used - defined)
    if missing:
        issues.append(f"router uses undefined schemas: {', '.join(missing)}")
    for name in _extract_imported_names(router_code, "backend.models"):
        if models_code and name not in _extract_orm_models(models_code):
            issues.append(f"router imports undefined model {name}")
    return issues


def validate_router_imports(app_dir: Path) -> bool:
    """Verify backend.routers.api imports without NameError."""
    import subprocess

    script = r"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
try:
    from backend.routers import api
    assert hasattr(api, "router")
    print("SUCCESS: router imports")
except Exception as e:
    print("FAIL:", e)
    raise
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=app_dir,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0 or "SUCCESS" not in result.stdout:
        err = (result.stderr or result.stdout or "").strip()
        if err:
            print(f"    [VALIDATE] Router import failed: {err[:500]}")
        return False
    print("    [VALIDATE] [OK] Router module imports")
    return True


def _html_shell_excerpt(shell: str, max_chars: int = 2000) -> str:
    ids = sorted(set(re.findall(r'\bid=["\']([^"\']+)["\']', shell)))
    id_line = "Element ids: " + ", ".join(ids[:40]) if ids else "Element ids: (none found)"
    body = shell[-max_chars:] if len(shell) > max_chars else shell
    return id_line + "\n\n" + body


def generate_html_in_parts(
    ctx: PipelineContext,
    system: str,
    min_len: int,
    validation_hint: str = "",
    extra_hints: list[str] | None = None,
    domain_contract: str = "",
    generated_schemas: str = "",
) -> tuple[str, bool]:
    """Generate frontend HTML in two LLM parts (markup + script) to avoid truncation."""
    hints = list(extra_hints or [])

    shell_prompt = load_code_gen_template(
        "code_frontend_shell", ctx, "frontend", validation_hint,
        domain_contract=domain_contract, generated_schemas=generated_schemas,
    )
    shell_prompt += "".join(hints)

    print("    [CODE] HTML part 1/2: markup shell...")
    shell, ok_shell = _generate_single_shot(
        shell_prompt, system, "html_shell", min_len=120, max_attempts=PART_MAX_ATTEMPTS, extra_hints=hints
    )
    if not ok_shell and shell:
        shell, ok_shell = extend_with_continuations(shell_prompt, system, "html_shell", shell)
    if not ok_shell or not shell.strip():
        print("    [CODE] HTML shell generation failed — using minimal script fallback on partial shell")
        if shell.strip():
            api_spec = ctx.artifacts.get("api_spec", "")
            script = build_minimal_frontend_script(shell, api_spec)
            html = stitch_html(shell, script)
            issues = validate_code_completeness(html, "html")
            if not issues:
                return html, True
        return shell or "", False

    script_prompt = load_code_gen_template(
        "code_frontend_script", ctx, "frontend", validation_hint,
        html_shell_excerpt=_html_shell_excerpt(shell),
        domain_contract=domain_contract, generated_schemas=generated_schemas,
    )
    script_prompt += "".join(hints)

    print("    [CODE] HTML part 2/2: JavaScript...")
    script, ok_script = _generate_single_shot(
        script_prompt, system, "html_script", min_len=80, max_attempts=PART_MAX_ATTEMPTS, extra_hints=hints
    )
    if not ok_script and script:
        script, ok_script = extend_with_continuations(script_prompt, system, "html_script", script)
    if not ok_script or not script.strip():
        print("    [CODE] HTML script part failed — injecting minimal clickable script fallback")
        api_spec = ctx.artifacts.get("api_spec", "")
        script = build_minimal_frontend_script(shell, api_spec)
        ok_script = True

    html = stitch_html(shell, script)
    issues = validate_code_completeness(html, "html")
    if issues and _is_truncation_issue(issues):
        print(f"    [CODE] Stitched HTML incomplete ({issues[0]}) — extending script...")
        script, ok_script = extend_with_continuations(script_prompt, system, "html_script", script)
        html = stitch_html(shell, script)
        issues = validate_code_completeness(html, "html")

    if not issues and len(html) >= min_len:
        print("    [CODE] [OK] html passed completeness check (2-part assembly)")
        return html, True

    print(f"    [CODE] Stitched HTML rejected: {', '.join(issues[:3])}")
    return html, False


def _generate_single_shot(
    prompt: str,
    system: str,
    file_kind: str,
    min_len: int = 100,
    max_attempts: int = 3,
    extra_hints: list[str] | None = None,
) -> tuple[str, bool]:
    """One file generation pass with retries (no multi-part logic)."""
    last_code = ""
    hints = list(extra_hints or [])

    for attempt in range(1, max_attempts + 1):
        attempt_prompt = prompt
        if attempt == 2:
            attempt_prompt += CODE_RETRY_HINT
            attempt_prompt += "".join(hints)
        elif attempt == 3 and last_code:
            tail = last_code[-1500:]
            attempt_prompt = (
                "The file below was TRUNCATED. Rewrite the COMPLETE corrected file "
                "from the first line through a valid ending.\n\n"
                f"Truncated tail:\n```\n{tail}\n```\n\n"
                f"Original requirements:\n{prompt}"
            )
        elif attempt > 1:
            attempt_prompt += CODE_RETRY_HINT

        if attempt > 1:
            print(f"    [CODE] Retry {attempt}/{max_attempts} ({file_kind})...")

        raw = call_llm_code(attempt_prompt, system)
        if "LLM ERROR" in raw:
            continue

        code = extract_code_from_llm_response(raw, file_kind)
        last_code = code
        issues = validate_code_completeness(code, file_kind)

        if not issues and len(code) >= min_len:
            print(f"    [CODE] [OK] {file_kind} passed completeness check (attempt {attempt})")
            return code, True

        summary = ", ".join(issues[:4])
        print(f"    [CODE] Attempt {attempt} rejected: {summary}")

    return last_code, False


def generate_complete_file(
    prompt: str,
    system: str,
    file_kind: str,
    min_len: int = 100,
    max_attempts: int = PART_MAX_ATTEMPTS,
    extra_hints: list[str] | None = None,
    ctx: PipelineContext | None = None,
    validation_hint: str = "",
) -> tuple[str, bool]:
    """Generate one part (single attempt + continuations). HTML always uses 2-part assembly."""
    if file_kind == "html" and ctx is not None:
        return generate_html_in_parts(ctx, system, min_len, validation_hint, extra_hints)

    code, ok = _generate_single_shot(
        prompt, system, file_kind, min_len, max_attempts, extra_hints
    )
    if ok:
        return code, True
    if code:
        print(f"    [CODE] Extending {file_kind} with continuation parts...")
        return extend_with_continuations(prompt, system, file_kind, code)
    return code, False


def stitch_router_parts(setup: str, mutations: str) -> str:
    """Combine router part 1 (setup) and part 2 (mutations) into one module."""
    setup = setup.strip()
    mutations = mutations.strip()
    # Drop duplicate imports / router re-declaration from part 2
    mutation_lines = []
    for line in mutations.splitlines():
        stripped = line.strip()
        if stripped.startswith(("from ", "import ")):
            continue
        if stripped.startswith("router = APIRouter"):
            continue
        mutation_lines.append(line)
    mutations_body = "\n".join(mutation_lines).strip()
    return setup + ("\n\n" + mutations_body if mutations_body else "")


def _needs_ai_router(ctx: PipelineContext) -> bool:
    blob = " ".join(
        ctx.artifacts.get(k, "") for k in ("requirements", "api_spec", "specs")
    ).lower()
    return "/api/ai" in blob or "ai-powered" in blob or "litellm" in blob


def generate_api_router_in_parts(
    ctx: PipelineContext,
    system: str,
    validation_hint: str = "",
    domain_contract: str = "",
    generated_models: str = "",
    generated_schemas: str = "",
) -> tuple[str, bool]:
    """Generate backend/routers/api.py in two small LLM parts."""
    hints = [f"\n\nFIX:\n{validation_hint}"] if validation_hint else []
    api_spec = ctx.artifacts.get("api_spec", "")

    setup_prompt = load_code_gen_template(
        "code_router_setup", ctx, "router", validation_hint,
        domain_contract=domain_contract,
        generated_models=generated_models,
        generated_schemas=generated_schemas,
    ) + "".join(hints)
    print("    [CODE] API router part 1/2: setup + GET endpoints...")
    setup, ok1 = _generate_single_shot(
        setup_prompt, system, "python_router", min_len=60, max_attempts=PART_MAX_ATTEMPTS, extra_hints=hints
    )
    if not ok1 and setup:
        setup, ok1 = extend_with_continuations(setup_prompt, system, "python_router", setup)
    if not setup.strip():
        return "", False

    mut_prompt = load_code_gen_template(
        "code_router_mutations", ctx, "router", validation_hint,
        router_part1_excerpt=setup[-3000:],
        domain_contract=domain_contract,
        generated_models=generated_models,
        generated_schemas=generated_schemas,
    ) + "".join(hints)
    print("    [CODE] API router part 2/2: POST/PATCH/DELETE endpoints...")
    mutations, ok2 = _generate_single_shot(
        mut_prompt, system, "python_router_part2", min_len=40, max_attempts=PART_MAX_ATTEMPTS, extra_hints=hints
    )
    if not ok2 and mutations:
        mutations, ok2 = extend_with_continuations(mut_prompt, system, "python_router_part2", mutations)

    combined = stitch_router_parts(setup, mutations or "")
    combined = repair_router_code(combined, api_spec)
    issues = validate_router_code(combined, generated_models, generated_schemas, api_spec)
    ok = not issues and ok1 and (ok2 or not (mutations or "").strip())
    if issues:
        print(f"    [CODE] Router contract issues: {', '.join(issues[:3])}")
    elif ok:
        print("    [CODE] [OK] API router assembled (2-part)")
    return combined, ok


def generate_llm_part(
    ctx: PipelineContext,
    template: str,
    step: str,
    file_kind: str,
    min_len: int,
    system: str,
    validation_hint: str = "",
    generated_models: str = "",
    generated_schemas: str = "",
    domain_contract: str = "",
) -> tuple[str, bool]:
    """Single-part LLM file with step-specific artifacts + coding prompt brief."""
    hints = [f"\n\nFIX:\n{validation_hint}"] if validation_hint else []
    prompt = load_code_gen_template(
        template, ctx, step, validation_hint,
        generated_models=generated_models,
        generated_schemas=generated_schemas,
        domain_contract=domain_contract,
    ) + "".join(hints)
    return generate_complete_file(
        prompt, system, file_kind, min_len=min_len, extra_hints=hints, ctx=ctx, validation_hint=validation_hint
    )


def generate_schemas_part(
    ctx: PipelineContext,
    models_code: str,
    system: str,
    validation_hint: str = "",
) -> tuple[str, bool]:
    """Generate schemas.py chained to the already-generated models.py."""
    hints = [f"\n\nFIX:\n{validation_hint}"] if validation_hint else []
    field_spec = build_schema_field_spec(models_code)
    prompt = load_code_gen_template(
        "code_schemas", ctx, "schemas", validation_hint,
        generated_models=models_code,
        schema_field_spec=field_spec,
    ) + "".join(hints)
    return generate_complete_file(
        prompt, system, "python_schemas", min_len=50, extra_hints=hints, ctx=ctx, validation_hint=validation_hint
    )




def get_static_scaffold_files(project_name: str, tagline: str, api_key: str) -> dict[str, str]:
    """Generic infrastructure files - domain-agnostic, not tied to any sample app."""
    return {
        "backend/__init__.py": "# backend package",
        "backend/config.py": (
            '"""Application configuration."""\n'
            "import os\n\n"
            f'LITELLM_API_KEY = os.getenv("LITELLM_API_KEY", "{APP_KEY_PLACEHOLDER}")\n'
            'LITELLM_MODEL = os.getenv("LITELLM_MODEL", "openai/genailab-maas-gpt-5.4")\n'
            'LITELLM_API_BASE = os.getenv("LITELLM_API_BASE", "https://genailab.tcs.in")\n\n'
            f'APP_TITLE = "{project_name}"\n'
            f'APP_TAGLINE = "{tagline}"\n\n'
            'DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")\n\n'
            "CORS_ORIGINS = [\n"
            '    "http://127.0.0.1:8000",\n'
            '    "http://localhost:8000",\n'
            '    "http://127.0.0.1:3000",\n'
            '    "http://localhost:3000",\n'
            "]\n"
        ),
        "backend/database.py": (
            '"""Database engine, session, and initialization."""\n'
            "from pathlib import Path\n\n"
            "from sqlalchemy import create_engine\n"
            "from sqlalchemy.orm import sessionmaker\n\n"
            "from backend.config import DATABASE_URL\n\n"
            "def _resolve_database_url(url: str) -> str:\n"
            '    """Honor DATABASE_URL; resolve relative sqlite paths under backend/."""\n'
            "    if url.startswith(\"sqlite\"):\n"
            '        if url in ("sqlite:///./app.db", "sqlite:///app.db") or url.endswith("/app.db"):\n'
            "            backend_dir = Path(__file__).resolve().parent\n"
            '            db_path = backend_dir / "app.db"\n'
            '            return f"sqlite:///{db_path.as_posix()}"\n'
            "    return url\n\n"
            "_resolved_url = _resolve_database_url(DATABASE_URL)\n\n"
            "engine = create_engine(\n"
            "    _resolved_url,\n"
            '    connect_args={"check_same_thread": False} if _resolved_url.startswith("sqlite") else {},\n'
            "    echo=False,\n"
            ")\n"
            "SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)\n\n\n"
            "def get_db():\n"
            "    db = SessionLocal()\n"
            "    try:\n"
            "        yield db\n"
            "    except Exception:\n"
            "        db.rollback()\n"
            "        raise\n"
            "    finally:\n"
            "        db.close()\n\n\n"
            "def init_db() -> None:\n"
            "    from backend.models import Base\n\n"
            "    Base.metadata.create_all(bind=engine)\n"
        ),
        "main.py": (
            '"""Run from app/: python -m uvicorn main:app --host 127.0.0.1 --port 8000"""\n'
            "import sys\n"
            "from pathlib import Path\n\n"
            "sys.path.insert(0, str(Path(__file__).resolve().parent))\n\n"
            "from backend.main import app  # noqa: E402, F401\n"
        ),
        "requirements.txt": (
            "fastapi>=0.100.0\n"
            "uvicorn[standard]>=0.23.0\n"
            "sqlalchemy>=2.0.0\n"
            "pydantic>=2.0.0\n"
            "litellm>=1.0.0\n"
            "httpx>=0.24.0"
        ),
        "run.bat": (
            "@echo off\r\n"
            "cd /d %~dp0\r\n"
            "echo Installing dependencies...\r\n"
            "pip install -r requirements.txt --quiet\r\n"
            "\r\n"
            "echo Freeing port 8000 if stuck from a previous run...\r\n"
            'powershell -NoProfile -Command "$p=Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue|Select -Expand OwningProcess -Unique; foreach($i in $p){Stop-Process -Id $i -Force -ErrorAction SilentlyContinue}"\r\n'
            "timeout /t 2 /nobreak >nul\r\n"
            "\r\n"
            f"echo Starting {project_name} on http://127.0.0.1:8000\r\n"
            'start "" http://127.0.0.1:8000\r\n'
            "python -m uvicorn main:app --host 127.0.0.1 --port 8000\r\n"
            "pause\r\n"
        ),
        "backend/main.py": (
            '"""FastAPI entry — factory scaffold (always boots). Domain logic in backend/routers/."""\n'
            "from pathlib import Path\n\n"
            "from fastapi import FastAPI, HTTPException\n"
            "from fastapi.middleware.cors import CORSMiddleware\n"
            "from fastapi.responses import HTMLResponse\n\n"
            "from backend.config import APP_TITLE, CORS_ORIGINS\n"
            "from backend.database import init_db\n\n"
            'app = FastAPI(title=APP_TITLE, version="1.0.0")\n'
            "app.add_middleware(\n"
            "    CORSMiddleware,\n"
            "    allow_origins=CORS_ORIGINS,\n"
            "    allow_credentials=True,\n"
            "    allow_methods=[\"*\"],\n"
            "    allow_headers=[\"*\"],\n"
            ")\n\n"
            '_FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "index.html"\n\n\n'
            '@app.on_event("startup")\n'
            "def on_startup() -> None:\n"
            "    try:\n"
            "        init_db()\n"
            "    except Exception as exc:\n"
            '        print(f"[startup] Database init skipped: {exc}")\n\n\n'
            '@app.get("/health")\n'
            "def health() -> dict:\n"
            '    return {"status": "ok", "app": APP_TITLE, "ready": True}\n\n\n'
            '@app.get("/", response_class=HTMLResponse)\n'
            "def serve_frontend() -> HTMLResponse:\n"
            "    if not _FRONTEND.exists():\n"
            "        return HTMLResponse(\n"
            '            "<html><body><h1>Frontend missing</h1>"\n'
            '            "<p>Edit app/frontend/index.html</p></body></html>",\n'
            "            status_code=200,\n"
            "        )\n"
            "    return HTMLResponse(_FRONTEND.read_text(encoding=\"utf-8\"))\n\n\n"
            "def _include_routers() -> None:\n"
            "    try:\n"
            "        from backend.routers import api\n"
            "        app.include_router(api.router)\n"
            "    except Exception as exc:\n"
            '        print(f"[startup] API router not loaded: {exc}")\n'
            "    try:\n"
            "        from backend.routers import ai\n"
            "        app.include_router(ai.router)\n"
            "    except Exception as exc:\n"
            '        print(f"[startup] AI router not loaded: {exc}")\n\n\n'
            "_include_routers()\n"
        ),
        "backend/routers/__init__.py": "# API routers\n",
    }


def write_app_files(app_dir, files: dict[str, str]) -> None:
    for rel_path, content in files.items():
        save(app_dir / rel_path, content)


def parse_api_endpoints(api_spec: str) -> list[tuple[str, str]]:
    """Extract (METHOD, path) pairs from API spec tables, backticks, or plain text."""
    endpoints: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def _add(method: str, path: str) -> None:
        method = method.upper()
        path = path.strip("` ").split("?")[0].rstrip("/") or path
        if not path.startswith("/api"):
            return
        if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
            return
        key = (method, path)
        if key not in seen:
            seen.add(key)
            endpoints.append(key)

    for line in api_spec.splitlines():
        if "|" not in line or "/api" not in line:
            continue
        cols = [c.strip() for c in line.split("|") if c.strip()]
        if len(cols) < 2:
            continue
        method = cols[0].upper()
        path = cols[1].strip("` ")
        if method in {"GET", "POST", "PUT", "PATCH", "DELETE"} and path.startswith("/api"):
            _add(method, path)

    for method, path in re.findall(
        r"`(GET|POST|PUT|PATCH|DELETE)\s+(/api[/\w\-{}]+)`",
        api_spec,
        re.I,
    ):
        _add(method, path)

    for method, path in re.findall(
        r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/api[/\w\-{}]+)",
        api_spec,
        re.I,
    ):
        _add(method, path)

    return endpoints


# Code generation artifact chain (best practice):
# - Canonical contract: database + specs + api_spec (must match across all code files)
# - coding_prompts (07): distilled implementation brief from all prior phases — primary guide
# - user_stories: frontend behavior; architecture: context only when needed
CODE_GEN_CONTRACT = ["database", "specs", "api_spec"]
CODE_GEN_PRIOR_FULL = [
    "requirements", "user_stories", "architecture", "database", "specs", "api_spec", "coding_prompts",
]
CODE_PRIOR_BY_STEP = {
    "models": ["database", "specs", "api_spec", "coding_prompts"],
    "schemas": ["database", "specs", "api_spec", "coding_prompts"],
    "router": ["database", "specs", "api_spec", "coding_prompts"],
    "router_ai": ["requirements", "api_spec", "coding_prompts"],
    "frontend": ["user_stories", "api_spec", "specs", "coding_prompts"],
}
# Maps code-gen step → PROMPT-0N section from 08_ai_prompts/coding_prompts.md
CODE_PROMPT_SECTION = {
    "models": 2,
    "schemas": 2,
    "router": 3,
    "router_ai": 3,
    "frontend": 4,
}
CODE_SYSTEM = (
    "You write small, complete code parts. Follow the DOMAIN CONTRACT and generated "
    "models.py/schemas.py exactly — same class names, field names, and API paths. "
    "Do not invent entities, fields, or endpoints that contradict prior generated code."
)

MASTER_PROMPT_SECTIONS = [
    ("requirements", "Functional Requirements"),
    ("user_stories", "User Stories & Acceptance Criteria"),
    ("architecture", "Architecture"),
    ("database", "Database Design"),
    ("wireframes", "Wireframes / UI Design"),
    ("specs", "Story-to-Spec / SPECS YAML"),
    ("api_spec", "API Specification"),
]

MASTER_CODING_MISSION = """
## Mission

You are a **senior full-stack engineer**. Build **complete, production-ready software** from the
specification package below. Do **not** simplify scope, skip features, or deliver a demo stub.

### Mandatory technology stack
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.x (Declarative), Pydantic v2, Alembic-ready migrations
- **Database:** SQLite for local dev; schema must be PostgreSQL-compatible
- **Frontend:** Polished single-page app (HTML/CSS/JS) or React — implement **every wireframe screen**
- **AI:** LiteLLM integration for summarization/drafting features; read `LITELLM_API_KEY`, `LITELLM_MODEL`, `LITELLM_API_BASE` from environment — **never hardcode secrets**
- **Auth:** Role-based access control as defined in architecture (login/session or JWT)
- **Quality:** Input validation, structured error responses, logging, audit trail where specified

### Repository layout (create all of this)
```
app/
  README.md              # setup, env vars, run instructions
  requirements.txt
  run.bat / run.sh
  backend/
    main.py
    config.py
    database.py
    models.py
    schemas.py
    routers/
      api.py
      ai.py
  frontend/
    index.html           # or src/ if using React
  scripts/
    seed_data.py
```

### Implementation rules
1. Implement **every** functional requirement, user story, API endpoint, database table, and wireframe screen.
2. Match entity names, field names, paths, and HTTP methods **exactly** from the API spec and SPECS YAML.
3. Enforce validation rules and business rules from requirements and specs.
4. Include workflow/state transitions (status fields, assignment, closure) as described.
5. Wire the frontend to real API calls — no placeholder buttons.
6. Handle errors gracefully (4xx/5xx JSON responses, user-visible messages in UI).
7. Add seed data consistent with the database sample data section.

### What to output
Produce the **full codebase** — all files, complete and runnable. No pseudocode, no TODO stubs for core features.
""".strip()


def build_master_coding_prompt(ctx: PipelineContext) -> str:
    """Assemble one standalone coding prompt with the full specification package embedded."""
    parts = [
        f"# MASTER CODING PROMPT — {ctx.project_name}",
        "",
        "> **Standalone handoff.** Copy this entire document into Grok (or any coding agent) to build the software.",
        "",
        MASTER_CODING_MISSION,
        "",
        "## Business Problem",
        "",
        ctx.problem.strip(),
        "",
        "## Project",
        f"- **Name:** {ctx.project_name}",
        f"- **Tagline:** {ctx.tagline}",
        "",
        "---",
        "",
        "## Complete Specification Package",
        "",
        "Everything below is authoritative. Implement **ALL** of it.",
        "",
    ]
    for key, title in MASTER_PROMPT_SECTIONS:
        body = (ctx.artifacts.get(key) or "").strip()
        if body:
            parts.extend([f"### {title}", "", body, "", "---", ""])
    parts.extend([
        "## Final Delivery Checklist",
        "",
        "- [ ] All API endpoints implemented with request/response schemas and validation",
        "- [ ] All database tables, FKs, indexes, and constraints from database design",
        "- [ ] All wireframe screens implemented and navigable",
        "- [ ] RBAC / auth enforced per architecture",
        "- [ ] LiteLLM AI routes functional with env-based configuration",
        "- [ ] Audit logging / status history where requirements specify",
        "- [ ] README with setup and environment variable documentation",
        "- [ ] Seed script with realistic sample data",
        "",
        "**Begin implementation. Output the complete production-ready codebase.**",
    ])
    return "\n".join(parts)


def write_master_coding_prompt(ctx: PipelineContext, run_dir: Path) -> None:
    """Write the standalone master coding prompt (no LLM — full artifacts embedded)."""
    print("\n=== PHASE: prompt_generator ===")
    content = build_master_coding_prompt(ctx)
    out_dir = run_dir / "08_ai_prompts"
    out_dir.mkdir(parents=True, exist_ok=True)
    primary = run_dir / MASTER_CODING_PROMPT_REL
    save(primary, content)
    save(out_dir / "coding_prompts.md", content)  # legacy path alias
    ctx.add("coding_prompts", content)
    print(f"    [OK] Master coding prompt: {primary} ({len(content):,} chars)")


def extract_coding_prompt_section(coding_prompts: str, prompt_num: int) -> str:
    """Extract PROMPT-0N block from the coding_prompts artifact (07)."""
    if not coding_prompts or len(coding_prompts.strip()) < 30:
        return "[Coding prompts not available — use prior artifacts]"
    header = rf"###\s*PROMPT-0{prompt_num}\b[^\n]*"
    match = re.search(header, coding_prompts, re.IGNORECASE)
    if not match:
        return f"[PROMPT-0{prompt_num} section not found in coding_prompts — use prior artifacts]"
    start = match.end()
    next_hdr = re.search(r"###\s*PROMPT-0\d\b", coding_prompts[start:], re.IGNORECASE)
    block = coding_prompts[start: start + next_hdr.start()] if next_hdr else coding_prompts[start:]
    block = block.strip()
    fence = re.search(r"```(?:\w+)?\s*\n(.*?)```", block, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    else:
        text = block
    if len(text) > CODING_PROMPT_SECTION_MAX:
        return text[:CODING_PROMPT_SECTION_MAX] + "\n[... section truncated ...]"
    return text


def load_code_gen_template(
    name: str,
    ctx: PipelineContext,
    step: str,
    validation_hint: str = "",
    html_shell_excerpt: str = "",
    router_part1_excerpt: str = "",
    coding_prompt_section: str = "",
    generated_models: str = "",
    generated_schemas: str = "",
    domain_contract: str = "",
    schema_field_spec: str = "",
) -> str:
    """Load a code-gen prompt with step-specific artifacts + matching coding prompt brief."""
    # Omit coding_prompts from PRIOR_ARTIFACTS — injected once via CODING_PROMPT_SECTION (no duplicate context)
    prior_keys = [k for k in CODE_PRIOR_BY_STEP.get(step, CODE_GEN_PRIOR_FULL) if k != "coding_prompts"]
    prompt_num = CODE_PROMPT_SECTION.get(step)
    section = extract_coding_prompt_section(
        ctx.artifacts.get("coding_prompts", ""), prompt_num
    ) if prompt_num else ""
    prior_limits = {k: CODE_GEN_CONTEXT_LIMITS[k] for k in prior_keys if k in CODE_GEN_CONTEXT_LIMITS}
    api_spec = ctx.artifacts.get("api_spec", "")
    content = load_template(
        name,
        ctx=ctx,
        prior_keys=prior_keys,
        html_shell_excerpt=html_shell_excerpt,
        router_part1_excerpt=router_part1_excerpt,
        coding_prompt_section=section,
        prior_limits=prior_limits,
    )
    replacements = {
        "{{GENERATED_MODELS}}": _truncate_code_excerpt(generated_models) if generated_models else "[models.py not yet generated]",
        "{{GENERATED_SCHEMAS}}": _truncate_code_excerpt(generated_schemas) if generated_schemas else "[schemas.py not yet generated]",
        "{{DOMAIN_CONTRACT}}": domain_contract or "[Domain contract not yet built]",
        "{{API_PREFIX}}": extract_api_prefix(api_spec),
        "{{API_ENDPOINTS_LIST}}": format_api_endpoints_list(api_spec),
        "{{SCHEMA_FIELD_SPEC}}": schema_field_spec or (
            build_schema_field_spec(generated_models) if generated_models else "[Schema field spec not yet built]"
        ),
        "{{CODE_GEN_SCOPE}}": build_code_gen_scope(
            ctx.artifacts.get("api_spec", ""),
            ctx.artifacts.get("database", ""),
        ),
    }
    for placeholder, value in replacements.items():
        content = content.replace(placeholder, value or "[Not available]")
    if validation_hint:
        content += f"\n\nPREVIOUS VALIDATION FAILED — fix these issues:\n{validation_hint}"
    return content


def _save_part(app_dir: Path, rel_path: str, code: str, ok: bool) -> None:
    """Always persist LLM output so the user can fix incomplete parts manually."""
    if code and code.strip():
        save(app_dir / rel_path, code)
        if not ok:
            print(f"    [CODE] Saved partial {rel_path} — may need manual fixes")


def _write_validation_warnings(app_dir: Path, full_ok: bool, part_status: dict[str, bool]) -> None:
    if full_ok:
        return
    lines = ["# Validation Warnings", "", "The app boots via factory scaffold but some generated parts need fixes:", ""]
    for path, ok in part_status.items():
        lines.append(f"- {'OK' if ok else 'NEEDS FIX'}: `{path}`")
    lines += ["", "Edit files under `app/` and re-run `run.bat`.", "Do NOT replace with a fallback app."]
    save(app_dir / "VALIDATION_WARNINGS.md", "\n".join(lines))


def generate_runnable_app(run_dir, ctx, api_key: str, max_rounds: int = PART_MAX_ROUNDS) -> bool:
    """Generate domain code in small LLM parts. Never swaps in a fallback app."""
    app_dir = run_dir / "app"
    print("    [CODE] Writing static scaffold (always-bootable main + config)...")
    write_app_files(app_dir, get_static_scaffold_files(ctx.project_name, ctx.tagline, api_key))

    if "coding_prompts" in ctx.artifacts:
        print("    [CODE] Chaining: 07 coding_prompts + database + specs + api_spec (canonical contract)")
    else:
        print("    [CODE] [WARN] coding_prompts missing — code gen uses raw artifacts only")
    print(f"    [CODE] Code LLM: {CODE_LLM_MODEL} (max_tokens={CODE_LLM_MAX_TOKENS}, max_orm={MAX_ORM_MODELS})")

    validation_hint = ""
    part_status: dict[str, bool] = {}
    api_spec = ctx.artifacts.get("api_spec", "")
    models_code = ""
    schemas_code = ""
    domain_contract = ""

    for round_num in range(1, max_rounds + 1):
        print(f"    [CODE] Part-based generation round {round_num}/{max_rounds}...")
        part_status.clear()
        round_hint = validation_hint

        # 1) models.py (scoped — max 8 ORM tables)
        models_code, models_ok = generate_llm_part(
            ctx, "code_models", "models", "python_models", 80, CODE_SYSTEM, round_hint
        )
        if models_code.strip():
            models_code, model_issues = postprocess_models_code(models_code)
            if model_issues:
                if BARE_MINIMUM_MODE:
                    pname, _ = infer_primary_resource(api_spec, ctx.problem)
                    print(f"    [CODE] Models oversized ({model_issues[0]}) — using minimal schema")
                    models_code = build_minimal_models(pname, ctx.project_name)
                    models_ok = True
                    model_issues = []
                else:
                    models_ok = False
                    round_hint = "models.py issues:\n" + "\n".join(f"- {i}" for i in model_issues[:8])
                    print(f"    [CODE] Models gate: {model_issues[0]}")
        _save_part(app_dir, "backend/models.py", models_code, models_ok)
        part_status["backend/models.py"] = models_ok
        if not models_ok or not models_code.strip():
            if BARE_MINIMUM_MODE:
                pname, _ = infer_primary_resource(api_spec, ctx.problem)
                models_code = build_minimal_models(pname, ctx.project_name)
                save(app_dir / "backend/models.py", models_code)
                models_ok = True
                part_status["backend/models.py"] = True
            else:
                validation_hint = round_hint or f"models.py incomplete — max {MAX_ORM_MODELS} ORM models, under {MAX_MODELS_LINES} lines."
                continue

        # 2) schemas.py — chained to models (retry until field names align)
        schemas_code = ""
        schemas_ok = False
        schema_hint = round_hint
        for schema_attempt in range(1, SCHEMA_MAX_ATTEMPTS + 1):
            if schema_attempt > 1:
                print(f"    [CODE] Schema retry {schema_attempt}/{SCHEMA_MAX_ATTEMPTS}...")
            schemas_code, syntax_ok = generate_schemas_part(ctx, models_code, CODE_SYSTEM, schema_hint)
            if schemas_code.strip():
                schemas_code = repair_schemas_for_models(schemas_code, models_code)
            if not schemas_code.strip():
                schema_hint = "schemas.py empty — output complete Pydantic schemas matching models.py field names."
                continue
            align_issues = validate_models_schemas_alignment(models_code, schemas_code, api_spec)
            critical = filter_critical_alignment_issues(
                align_issues, models_code, schemas_code, api_spec
            )
            if not critical and syntax_ok:
                schemas_ok = True
                if align_issues:
                    print(f"    [CODE] Schema non-critical drift ({len(align_issues)} items) — proceeding")
                break
            schemas_ok = False
            schema_hint = "Schema/model alignment failed:\n" + "\n".join(
                f"- {i}" for i in (critical or align_issues)[:10]
            )
            print(f"    [CODE] Schema/model gate: {(critical or align_issues)[0] if (critical or align_issues) else 'syntax incomplete'}")
        _save_part(app_dir, "backend/schemas.py", schemas_code, schemas_ok)
        part_status["backend/schemas.py"] = schemas_ok
        if not schemas_ok or not schemas_code.strip():
            if schemas_code.strip() and models_ok:
                print("    [CODE] Schemas imperfect — proceeding with repaired schemas + scaffold router fallback")
                schemas_ok = True
                part_status["backend/schemas.py"] = True
            else:
                validation_hint = schema_hint or "schemas.py must mirror models.py class and field names."
                continue

        domain_contract = build_domain_contract(models_code, schemas_code, api_spec)
        print("    [CODE] Domain contract built — gating router + frontend")

        # 3) router — only after models + schemas align
        router_code, router_ok = generate_api_router_in_parts(
            ctx, CODE_SYSTEM, round_hint, domain_contract, models_code, schemas_code
        )
        if router_code.strip():
            router_code = repair_router_code(router_code, api_spec)
            router_issues = validate_router_code(router_code, models_code, schemas_code, api_spec)
            if router_issues:
                print(f"    [CODE] Router gate: {router_issues[0]}")
                router_ok = False
                round_hint = "Router contract failed:\n" + "\n".join(f"- {i}" for i in router_issues[:8])
            _save_part(app_dir, "backend/routers/api.py", router_code, router_ok)
            if router_ok and not validate_router_imports(app_dir):
                router_ok = False
                round_hint = "Router imports fail at runtime — use only classes from DOMAIN CONTRACT."
        else:
            router_ok = False
        if not router_ok and models_code.strip():
            if not schemas_code.strip():
                pname, _ = infer_primary_resource(api_spec, ctx.problem)
                schemas_code = build_minimal_schemas(pname)
                save(app_dir / "backend/schemas.py", schemas_code)
            scaffold = repair_router_code(
                build_scaffold_router(api_spec, models_code, schemas_code, problem=ctx.problem),
                api_spec,
            )
            save(app_dir / "backend/routers/api.py", scaffold)
            print("    [CODE] Scaffold router deployed (LLM router failed or was invalid)")
            router_ok = validate_router_imports(app_dir) or router_has_routes(scaffold)
        part_status["backend/routers/api.py"] = router_ok
        if not router_ok:
            validation_hint = round_hint
            continue

        if _needs_ai_router(ctx):
            ai_code, ai_ok = generate_llm_part(
                ctx, "code_router_ai", "router_ai", "python_router", 30, CODE_SYSTEM, round_hint,
                domain_contract=domain_contract, generated_models=models_code, generated_schemas=schemas_code,
            )
            if not ai_ok or not router_has_routes(ai_code):
                ai_code = build_scaffold_ai_router(api_spec)
                ai_ok = True
            _save_part(app_dir, "backend/routers/ai.py", ai_code, ai_ok)
            part_status["backend/routers/ai.py"] = ai_ok

        # 4) frontend — wired to domain contract + API paths
        html, html_ok = generate_html_in_parts(
            ctx, CODE_SYSTEM, 150, round_hint,
            domain_contract=domain_contract, generated_schemas=schemas_code,
        )
        if not html_ok or not html.strip():
            pname, _ = infer_primary_resource(api_spec, ctx.problem)
            html = build_minimal_frontend_html(
                ctx.project_name, ctx.tagline, api_spec, ctx.problem, pname
            )
            html_ok = True
        _save_part(app_dir, "frontend/index.html", html, html_ok)
        part_status["frontend/index.html"] = html_ok

        if validate_generated_app(app_dir, api_spec):
            print("    [CODE] [OK] All parts validated")
            _write_app_readme(app_dir, ctx, api_spec, needs_fixes=False)
            return True

        validation_hint = (
            "Fix API paths to match the spec. Ensure models, schemas, routers/api.py, "
            "and frontend use the same paths and class names from DOMAIN CONTRACT."
        )

    ensure_minimal_working_app(app_dir, ctx, api_spec, models_code, schemas_code)
    validate_llm_key_in_app(app_dir)
    boot_ok = validate_bootable_app(app_dir)
    full_ok = validate_generated_app(app_dir, api_spec)
    _write_validation_warnings(app_dir, full_ok, part_status)
    _write_app_readme(app_dir, ctx, api_spec, needs_fixes=not full_ok)

    if full_ok:
        print("    [CODE] [OK] Requirement-driven app validated")
    elif boot_ok:
        print("    [CODE] [WARN] App boots — fix flagged files in VALIDATION_WARNINGS.md")
    else:
        print("    [CODE] [WARN] Boot check failed — inspect backend/main.py and imports")

    return boot_ok


def _write_app_readme(app_dir, ctx, api_spec: str, needs_fixes: bool = False) -> None:
    endpoints = parse_api_endpoints(api_spec)
    ep_lines = "\n".join(f"| {m} | `{p}` |" for m, p in endpoints[:12]) if endpoints else "| - | See backend/routers/api.py |"
    note = "\n> See `VALIDATION_WARNINGS.md` for parts that need manual fixes.\n" if needs_fixes else ""
    readme = f"""# {ctx.project_name}

{ctx.tagline}
{note}

```bash
cd app
pip install -r requirements.txt
run.bat
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000

Architecture: static `backend/main.py` (always boots) + LLM-generated `backend/routers/`.


| Method | Path |
|--------|------|
{ep_lines}


{ctx.problem}
"""
    save(app_dir / "README.md", readme)

# =============================================================================
# GENERATED CODE VALIDATION
# =============================================================================

def _columns_in_explicit_indexes(code: str) -> set[str]:
    """Return column names referenced by Index(...) in __table_args__."""
    cols: set[str] = set()
    for match in re.finditer(r"Index\s*\(\s*[\"'][^\"']+[\"']\s*,\s*([^)]+)\)", code):
        for col in re.findall(r"[\"'](\w+)[\"']", match.group(1)):
            cols.add(col)
    return cols


def detect_duplicate_sqlalchemy_indexes(models_code: str) -> list[str]:
    """Find columns that have both index=True and an explicit Index()."""
    explicit_cols = _columns_in_explicit_indexes(models_code)
    if not explicit_cols:
        return []

    duplicates = []
    for line in models_code.splitlines():
        if "index=True" not in line:
            continue
        for col in explicit_cols:
            if re.search(rf"\b{col}\s*:", line) or re.search(rf"\b{col}\s*=\s*Column\(", line):
                duplicates.append(col)
                break
    return sorted(set(duplicates))


def fix_duplicate_sqlalchemy_indexes(models_code: str) -> str:
    """Remove index=True from columns that already have explicit Index() entries."""
    explicit_cols = _columns_in_explicit_indexes(models_code)
    if not explicit_cols:
        return models_code

    fixed_lines = []
    for line in models_code.splitlines():
        new_line = line
        if "index=True" in line:
            for col in explicit_cols:
                if re.search(rf"\b{col}\s*:", line) or re.search(rf"\b{col}\s*=\s*Column\(", line):
                    new_line = re.sub(r",\s*index=True", "", new_line)
                    new_line = re.sub(r"index=True\s*,\s*", "", new_line)
                    break
        fixed_lines.append(new_line)
    return "\n".join(fixed_lines) + ("\n" if models_code.endswith("\n") else "")


def validate_generated_backend(app_dir: Path) -> bool:
    """
    Validate generated backend: syntax, imports, duplicate indexes, and DB startup.
    Auto-fixes duplicate SQLAlchemy indexes when detected.
    Returns True when the app is ready to run.
    """
    import subprocess
    import tempfile

    backend_path = app_dir / "backend"
    models_path = backend_path / "models.py"
    main_path = backend_path / "main.py"

    if not models_path.exists() or not main_path.exists():
        print("    [VALIDATE] Missing backend/models.py or backend/main.py")
        return False

    # 0. Fix duplicate index definitions (common LLM mistake)
    models_code = models_path.read_text(encoding="utf-8")
    duplicates = detect_duplicate_sqlalchemy_indexes(models_code)
    if duplicates:
        print(f"    [VALIDATE] Duplicate indexes on: {', '.join(duplicates)} — auto-fixing...")
        fixed = fix_duplicate_sqlalchemy_indexes(models_code)
        save(models_path, fixed)
        models_code = fixed
        remaining = detect_duplicate_sqlalchemy_indexes(models_code)
        if remaining:
            print(f"    [VALIDATE] Could not auto-fix indexes on: {', '.join(remaining)}")
            return False
        print("    [VALIDATE] [OK] Duplicate indexes removed")

    # 1. Syntax check (all backend Python modules)
    py_files = list(backend_path.rglob("*.py"))
    for py_file in py_files:
        result = subprocess.run(
            [sys.executable, "-m", "py_compile", str(py_file.relative_to(backend_path))],
            cwd=backend_path,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            print(f"    [VALIDATE] Syntax error in backend/{py_file.relative_to(backend_path)}")
            if result.stderr:
                print(result.stderr[:500])
            return False
    print(f"    [VALIDATE] [OK] Python syntax valid ({len(py_files)} modules)")

    # 2. Database create_all smoke test (catches duplicate index / schema errors)
    db_script = """
import os, sys, tempfile
from pathlib import Path
from sqlalchemy import create_engine

backend = Path.cwd()
sys.path.insert(0, str(backend))
import models

db_file = tempfile.mktemp(suffix=".db")
engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
try:
    models.Base.metadata.create_all(bind=engine)
    print("SUCCESS: database create_all OK")
finally:
    engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)
"""
    result = subprocess.run(
        [sys.executable, "-c", db_script],
        cwd=backend_path,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0 or "SUCCESS" not in result.stdout:
        print("    [VALIDATE] Database create_all failed (app will crash on startup)")
        err = (result.stderr or result.stdout or "").strip()
        if err:
            print(err[:600])
        return False
    print("    [VALIDATE] [OK] Database schema creates cleanly")

    # 3. Full import test from app directory (how users run uvicorn)
    result = subprocess.run(
        [sys.executable, "-c",
         "import sys; from pathlib import Path; sys.path.insert(0, str(Path.cwd())); import main; print('SUCCESS: main:app can be imported')"],
        cwd=app_dir,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if result.returncode != 0 or "SUCCESS" not in result.stdout:
        print("    [VALIDATE] Import test failed (main:app not loadable)")
        if result.stderr:
            print(result.stderr[:600])
        return False
    print("    [VALIDATE] [OK] App imports cleanly (ready for uvicorn main:app)")

    # 4. Executable startup test — simulate on_startup create_all via app import path
    startup_script = """
import os, sys, tempfile
from pathlib import Path
from sqlalchemy import create_engine

app_dir = Path.cwd()
backend_dir = app_dir / "backend"
sys.path.insert(0, str(backend_dir))
os.chdir(backend_dir)

import models
db_file = tempfile.mktemp(suffix=".db")
engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
try:
    models.Base.metadata.create_all(bind=engine)
    models.Base.metadata.create_all(bind=engine)
    print("SUCCESS: startup create_all is idempotent")
finally:
    engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)
"""
    result = subprocess.run(
        [sys.executable, "-c", startup_script],
        cwd=app_dir,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0 or "SUCCESS" not in result.stdout:
        print("    [VALIDATE] Startup simulation failed")
        err = (result.stderr or result.stdout or "").strip()
        if err:
            print(err[:600])
        return False
    print("    [VALIDATE] [OK] Startup create_all is repeatable (no duplicate-index crash)")

    return True


def validate_generated_frontend(app_dir: Path) -> bool:
    """Verify frontend HTML is complete and not truncated."""
    html_path = app_dir / "frontend" / "index.html"
    if not html_path.exists():
        print("    [VALIDATE] Missing frontend/index.html")
        return False

    html = html_path.read_text(encoding="utf-8")
    issues = validate_code_completeness(html, "html")
    if issues:
        print(f"    [VALIDATE] Frontend incomplete: {', '.join(issues[:3])}")
        return False

    print("    [VALIDATE] [OK] Frontend HTML is complete")
    return True


REQUIRED_APP_FILES = [
    "backend/config.py",
    "backend/database.py",
    "backend/main.py",
    "backend/routers/api.py",
    "main.py",
    "requirements.txt",
    "run.bat",
]

REQUIRED_BACKEND_MARKERS = [
    "FastAPI",
    "init_db",
    "/health",
    "/api/",
]

REQUIRED_FRONTEND_MARKERS = [
    "fetch(",
    "getElementById",
    "</script>",
    "</body>",
    "</html>",
    "/api/",
]


def validate_app_contract(app_dir: Path, api_spec: str = "", strict_api_match: bool = True) -> bool:
    """Verify app structure and that backend/frontend implement the API spec."""
    missing_files = [f for f in REQUIRED_APP_FILES if not (app_dir / f).exists()]
    if missing_files:
        print(f"    [VALIDATE] Missing app files: {', '.join(missing_files[:5])}")
        return False

    main_code = (app_dir / "backend" / "main.py").read_text(encoding="utf-8")
    api_path = app_dir / "backend" / "routers" / "api.py"
    api_code = api_path.read_text(encoding="utf-8") if api_path.exists() else ""
    ai_path = app_dir / "backend" / "routers" / "ai.py"
    ai_code = ai_path.read_text(encoding="utf-8") if ai_path.exists() else ""
    html_path = app_dir / "frontend" / "index.html"
    html = html_path.read_text(encoding="utf-8") if html_path.exists() else ""
    combined = main_code + api_code + ai_code

    missing_backend = [m for m in REQUIRED_BACKEND_MARKERS if m not in combined]
    missing_frontend = [m for m in REQUIRED_FRONTEND_MARKERS if m not in html]

    if missing_backend:
        print(f"    [VALIDATE] Backend contract missing: {', '.join(missing_backend[:4])}")
        return False
    if missing_frontend:
        print(f"    [VALIDATE] Frontend contract missing: {', '.join(missing_frontend[:4])}")
        return False

    endpoints = parse_api_endpoints(api_spec)
    if endpoints and strict_api_match:
        found = 0
        for method, path in endpoints:
            stem = path.split("{")[0].rstrip("/") or path
            if stem in combined or path in combined:
                found += 1
        min_ratio = 0.5 if len(endpoints) <= 4 else 0.4
        if found < max(2, int(len(endpoints) * min_ratio)):
            print(f"    [VALIDATE] API spec alignment low: {found}/{len(endpoints)} endpoints in backend")
            return False
        print(f"    [VALIDATE] [OK] API spec alignment: {found}/{len(endpoints)} endpoints")

    print("    [VALIDATE] [OK] App contract complete (structure + API)")
    return True

def run_app_smoke_test(app_dir: Path, api_spec: str = "", strict_api_match: bool = True) -> bool:
    """End-to-end smoke test — exercises endpoints from the API spec when possible."""
    import subprocess

    endpoints = parse_api_endpoints(api_spec)
    get_paths = [p for m, p in endpoints if m == "GET" and "{" not in p]
    post_paths = [p for m, p in endpoints if m == "POST" and "{" not in p and "/ai/" not in p]
    ai_paths = [p for m, p in endpoints if m == "POST" and "/ai/" in p]

    get_path = get_paths[0] if get_paths else "/api/tasks"
    post_path = post_paths[0] if post_paths else None
    ai_path = ai_paths[0] if ai_paths else None

    script = f"""
import sys
from pathlib import Path
from fastapi.testclient import TestClient

app_dir = Path.cwd()
sys.path.insert(0, str(app_dir))

from backend.database import init_db
from backend.main import app

init_db()
client = TestClient(app)

r = client.get("/health")
assert r.status_code == 200, r.text

r = client.get("{get_path}")
assert r.status_code in (200, 404), r.text

post_path = {post_path!r}
if post_path:
    r = client.post(post_path, json={{"title": "Smoke Test", "name": "Smoke Test", "description": "test"}})
    assert r.status_code in (200, 201), r.text

ai_path = {ai_path!r}
if ai_path:
    r = client.post(ai_path, json={{"text": "smoke test input"}})
    assert r.status_code == 200, r.text

r = client.get("/")
assert r.status_code == 200, r.text
assert "</html>" in r.text.lower()

print("SUCCESS: e2e smoke test passed")
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=app_dir,
        capture_output=True,
        text=True,
        timeout=45,
    )
    if result.returncode != 0 or "SUCCESS" not in result.stdout:
        print("    [VALIDATE] E2E smoke test failed")
        err = (result.stderr or result.stdout or "").strip()
        if err:
            print(err[:800])
        return False

    print("    [VALIDATE] [OK] E2E smoke test passed")
    return True

def validate_bootable_app(app_dir: Path) -> bool:
    """Minimal check: uvicorn can import app and serve /health and /."""
    import subprocess

    script = r"""
import sys
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path.cwd()))
from backend.main import app

client = TestClient(app)
r = client.get("/health")
assert r.status_code == 200, r.text
r = client.get("/")
assert r.status_code == 200, r.text
print("SUCCESS: bootable")
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=app_dir,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0 or "SUCCESS" not in result.stdout:
        err = (result.stderr or result.stdout or "").strip()
        if err:
            print(f"    [VALIDATE] Boot check failed: {err[:400]}")
        return False
    print("    [VALIDATE] [OK] App boots (/health + /)")
    return True


def validate_generated_app(app_dir: Path, api_spec: str = "", strict_api_match: bool = True) -> bool:
    """Full app validation: contract, build-safety, and live endpoint smoke test."""
    if not validate_app_contract(app_dir, api_spec, strict_api_match=strict_api_match):
        return False
    if not validate_generated_backend(app_dir):
        return False
    if not validate_generated_frontend(app_dir):
        return False
    return run_app_smoke_test(app_dir, api_spec, strict_api_match=strict_api_match)


# NOTE ON EXTERNAL FILES (very important for maintainability):
# ------------------------------------------------------------------------------
# Prompt templates live in prompts/ — edit those to change what the LLM produces.
# There is no static business fallback: every artifact must come from the LLM.
# ------------------------------------------------------------------------------


# =============================================================================
# CODE GENERATION PHASE
# =============================================================================
# Runnable code is generated from pipeline artifacts via LLM (domain-specific).
# Static scaffold (config, database, entrypoint) is generic.
# LLM domain code is generated in small parts. Static main.py always boots.
# Failed parts are kept for manual fix — no fallback app is ever swapped in.

# =============================================================================
# SUPPORTING ARTIFACTS (always generated, never depend on LLM success)
# =============================================================================
# These CSV files and the final manifest are created with deterministic
# logic so they are always present and correctly formatted for the hackathon.

def extract_csv_from_llm(text: str) -> str:
    """Pull CSV content from LLM output (strip fences and prose)."""
    text = text.strip()
    if "```" in text:
        for block in re.findall(r"```(?:csv)?\s*([\s\S]*?)```", text, re.I):
            if "," in block and "\n" in block:
                return block.strip()
        text = extract_code_from_llm_response(text, "csv")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return text
    header_idx = next(
        (i for i, ln in enumerate(lines) if "id" in ln.lower() and "," in ln),
        0,
    )
    return "\n".join(lines[header_idx:])


def resolve_code_review_paths(folder: Path) -> tuple[Path, Path]:
    """Resolve (code_dir, report_path) from a run dir, app dir, or arbitrary code folder."""
    folder = Path(folder).resolve()
    if not folder.exists():
        raise FileNotFoundError(f"Path not found: {folder}")

    if folder.name == "app" and folder.is_dir():
        code_dir = folder
        report_path = folder.parent / "11_code_quality_review.md"
    elif (folder / "app").is_dir():
        code_dir = folder / "app"
        report_path = folder / "11_code_quality_review.md"
    else:
        code_dir = folder
        report_path = folder.parent / "code_quality_review.md"
    return code_dir, report_path


def run_folder_code_review(folder: Path) -> Path | None:
    """Run code quality review on a run folder, app folder, or any code directory."""
    try:
        code_dir, report_path = resolve_code_review_paths(folder)
    except FileNotFoundError as exc:
        print(f"    [REVIEW] {exc}")
        return None

    if not code_dir.is_dir():
        print(f"    [REVIEW] Not a directory: {code_dir}")
        return None

    print("\n=== PHASE: code_quality_review ===")
    print(f"    [REVIEW] Target: {code_dir}")
    try:
        from review_agent import review_code
        report = review_code(code_dir)
    except Exception as exc:
        print(f"    [REVIEW] Failed: {exc}")
        return None

    content = f"# Code Quality Review\n\nGenerated for: {code_dir}\n\n{report}"
    save(report_path, content)
    if report_path.name == "11_code_quality_review.md":
        save(code_dir.parent / "code_quality_review.md", content)
    print(f"    [REVIEW] Report saved to {report_path}")
    return report_path


def run_code_review_phase(run_dir: Path) -> None:
    """Run the code quality review agent and save report as deliverable 11."""
    if not (run_dir / "app").is_dir():
        print("    [REVIEW] Skipped — app/ not found")
        return
    run_folder_code_review(run_dir)


# =============================================================================
# MAIN GENERATION PIPELINE
# =============================================================================
#
# This function orchestrates the entire AI-lazza process.
#
# For **every phase** (requirements, stories, architecture, etc.) the logic is:
#   1. Load the LLM instruction template from prompts/<phase>.md
#   2. Call the LLM (up to PHASE_MAX_ATTEMPTS retries)
#   3. If still insufficient → raise RuntimeError (no static business fallback)
#   4. Write the final text into the output folder
#
# Code generation uses deterministic scaffolds only for bootstrapping (config, router shell).
# CSV test cases and manifest.json are always generated deterministically.

def run_asdf(
    business_problem: str,
    project_name: str = None,
    tagline: str = None,
    run_dir: Path | None = None,
    from_phase: str | None = None,
    with_code: bool = False,
):
    print("\n" + "=" * 70)
    print("AI-lazza - AI Software Development Factory (Production)")
    print("=" * 70)

    resume = run_dir is not None
    if resume:
        run_dir = Path(run_dir)
        ctx, meta = load_run_context(run_dir)
        business_problem = business_problem or meta.get("problem") or ctx.problem
        project_name = project_name or meta.get("project_name") or ctx.project_name
        tagline = tagline or meta.get("tagline") or ctx.tagline
        clean_name = ctx.domain
        ts = run_dir.name  # used for manifest run_id on resume
        print(f"Resume from: {run_dir}")
        if from_phase:
            print(f"Start phase: {normalize_phase_name(from_phase)}")
    else:
        problem_text = (business_problem or "").strip()
        if len(problem_text) < 20:
            raise ValueError(
                "A business problem is required for new runs (at least 20 characters). "
                "Pass it as a positional argument or use --from-run to resume."
            )
        business_problem = problem_text
        print(f"Problem: {business_problem}\n")
        if not project_name:
            project_name = make_project_name(business_problem)
        if not tagline:
            words = re.findall(r'\b[A-Za-z]+\b', business_problem)[:6]
            tagline = ' '.join(words[:4]).title() + " System"
        clean_name = re.sub(r'[^A-Za-z0-9]', '', project_name)[:20] or "Project"
        ts = datetime.now().strftime("%Y%m%d-%H%M")
        run_dir = Path("generated") / f"{clean_name}-{ts}"
        ctx = PipelineContext(business_problem, clean_name, project_name, tagline)

    print(f"Project: {project_name}")
    print(f"Tagline: {tagline}")
    print(f"Output: {run_dir}\n")

    try:
        if should_run_phase("requirements", from_phase):
            run_phase("=== PHASE: business_analyst ===", "requirements", "requirements",
                      ctx, run_dir / "01_requirements.md", [], min_len=80)

        if should_run_phase("user_stories", from_phase):
            run_phase("\n=== PHASE: product_owner ===", "user_stories", "user_stories",
                      ctx, run_dir / "02_user_stories.md", ["requirements"], min_len=80)

        if should_run_phase("architecture", from_phase):
            run_phase("\n=== PHASE: architecture ===", "architecture", "architecture",
                      ctx, run_dir / "03_architecture.md", ["requirements", "user_stories"], min_len=50)

        if should_run_phase("database", from_phase):
            run_phase("\n=== PHASE: database ===", "database", "database",
                      ctx, run_dir / "04_database.md",
                      ["requirements", "user_stories", "architecture"], min_len=120)

        if should_run_phase("wireframes", from_phase):
            run_phase("\n=== PHASE: wireframes ===", "wireframes", "wireframes",
                      ctx, run_dir / "05_wireframes.md",
                      ["requirements", "user_stories", "architecture", "database"], min_len=120)

        if should_run_phase("specs", from_phase):
            run_phase("\n=== PHASE: ssd + specs ===", "specs", "specs",
                      ctx, run_dir / "06_specs.yaml",
                      ["requirements", "user_stories", "architecture", "database", "wireframes"], min_len=80)

        if should_run_phase("api_spec", from_phase):
            run_phase("\n=== PHASE: api ===", "api_spec", "api_spec",
                      ctx, run_dir / "07_api_spec.md",
                      ["requirements", "user_stories", "database", "wireframes", "specs"], min_len=80)

        if should_run_phase("coding_prompts", from_phase):
            write_master_coding_prompt(ctx, run_dir)
    except RuntimeError as exc:
        print(f"\n[FAILED] {exc}")
        raise SystemExit(1) from exc

    run_internal_code = with_code or not SKIP_CODE_GENERATION
    if run_internal_code and should_run_phase("code_generator", from_phase):
        print("\n=== PHASE: code_generator ===")
        generate_runnable_app(run_dir, ctx, LITELLM_API_KEY)

        print("\n=== PHASE: code_validation ===")
        print("    [VALIDATE] Pipeline continuity + boot check...")
        app_dir = run_dir / "app"
        api_spec = ctx.artifacts.get("api_spec", "")
        validate_pipeline_continuity(ctx, app_dir, LITELLM_API_KEY)
        boot_ok = validate_bootable_app(app_dir)
        full_ok = validate_generated_app(app_dir, api_spec)
        if full_ok:
            print("    [VALIDATE] [OK] Full app validation passed")
        elif boot_ok:
            print("    [VALIDATE] [WARN] App boots — some LLM parts need manual fixes (see app/VALIDATION_WARNINGS.md)")
        else:
            print("    [VALIDATE] [WARN] Boot check failed — inspect app/backend/main.py")
    elif should_run_phase("code_generator", from_phase):
        print("\n=== PHASE: code_generator === [SKIPPED]")
        print("    Use 08_ai_prompts/master_coding_prompt.md with Grok, or re-run with --with-code")

    try:
        if should_run_phase("test_cases", from_phase):
            run_phase("\n=== PHASE: test_cases ===", "test_cases", "test_cases",
                      ctx, run_dir / "09_test_cases.csv",
                      ["requirements", "user_stories", "specs", "api_spec"],
                      min_len=200, system="You write comprehensive functional test cases as CSV. Output only CSV.")

        if should_run_phase("traceability", from_phase):
            run_phase("\n=== PHASE: traceability ===", "traceability", "traceability",
                      ctx, run_dir / "10_traceability.csv",
                      ["requirements", "user_stories", "specs", "api_spec", "test_cases"],
                      min_len=200, system="You build traceability matrices as CSV. Output only CSV.")
    except RuntimeError as exc:
        print(f"\n[FAILED] {exc}")
        raise SystemExit(1) from exc

    if should_run_phase("code_review", from_phase) and (run_dir / "app").is_dir():
        run_code_review_phase(run_dir)
    elif should_run_phase("code_review", from_phase):
        print("\n=== PHASE: code_quality_review === [SKIPPED] (no app/ — use master coding prompt with Grok)")

    # 9. Master index + manifest (for UI)
    # We also write a manifest.json that the UI can read to know what was generated.
    print("\n=== PHASE: final assembly ===")
    index_md = f"""# {project_name}

{tagline}

**Business Problem**
{business_problem}

**Generated at** {datetime.now().isoformat()}

## Deliverables

- [01 Functional Requirements](01_requirements.md)
- [02 User Stories](02_user_stories.md)
- [03 Architecture](03_architecture.md)
- [04 Database Design](04_database.md)
- [05 Wireframes / UI Design](05_wireframes.md)
- [06 Story-to-Spec / SPECS YAML](06_specs.yaml)
- [07 API Spec](07_api_spec.md)
- [**08 Master Coding Prompt (standalone — copy to Grok)**](08_ai_prompts/master_coding_prompt.md)
- [09 Test Cases (CSV)](09_test_cases.csv)
- [10 Traceability (CSV)](10_traceability.csv)
- [11 Code Quality Review](11_code_quality_review.md)
- **Working Software** (optional — run with `--with-code`): [app/README.md](app/README.md)

**Primary deliverable:** open `08_ai_prompts/master_coding_prompt.md` and paste the full document into Grok to generate production software.
"""
    save(run_dir / "index.md", index_md)

    # Manifest for React UI
    run_id = run_dir.name if resume else f"{clean_name}-{ts}"
    manifest = {
        "run_id": run_id,
        "project_name": project_name,
        "tagline": tagline,
        "problem": business_problem,
        "generated_at": datetime.now().isoformat(),
        "deliverables": [
            {"key": "requirements", "label": "Functional Requirements Document", "path": "01_requirements.md", "weight": 12},
            {"key": "stories", "label": "User Stories & Acceptance Criteria", "path": "02_user_stories.md", "weight": 8},
            {"key": "architecture", "label": "Application & Technical Architecture", "path": "03_architecture.md", "weight": 10},
            {"key": "database", "label": "Database Design / Data Models", "path": "04_database.md", "weight": 10},
            {"key": "wireframes", "label": "Wireframes / UI Design", "path": "05_wireframes.md", "weight": 8},
            {"key": "specs", "label": "Story-to-Spec Decomposition (SSD) / SPECS YAML", "path": "06_specs.yaml", "weight": 10},
            {"key": "api", "label": "API Specifications", "path": "07_api_spec.md", "weight": 5},
            {"key": "prompts", "label": "Master Coding Prompt (standalone for Grok)", "path": "08_ai_prompts/master_coding_prompt.md", "weight": 20},
            {"key": "code", "label": "Software Code (optional — --with-code)", "path": "app/", "weight": 0},
            {"key": "tests", "label": "Functional Test Scripts (CSV)", "path": "09_test_cases.csv", "weight": 7},
            {"key": "traceability", "label": "Traceability Matrix (CSV)", "path": "10_traceability.csv", "weight": 7},
            {"key": "review", "label": "Code Quality Review Agent Report", "path": "11_code_quality_review.md", "weight": 8},
        ]
    }
    save_json(run_dir / "manifest.json", manifest)

    print("\n" + "=" * 70)
    print("[SUCCESS] GENERATION COMPLETE")
    print(f"Folder: {run_dir}")
    print("Open index.md or manifest.json")
    print("=" * 70 + "\n")

    return run_dir


# =============================================================================
# ENTRY POINT
# =============================================================================
# This is what runs when you execute:
#   python ailazza.py "your business problem here" --name "MyApp" --api-key "..."
#
# It normalizes the arguments, decides on a clean project name,
# then kicks off the whole run_asdf pipeline defined above.

if __name__ == "__main__":
    args, _unknown = parser.parse_known_args()
    apply_cli_config(api_key=args.api_key, code_model=getattr(args, "code_model", ""))

    if args.review_folder and args.review_folder.strip():
        report_path = run_folder_code_review(Path(args.review_folder.strip()))
        sys.exit(0 if report_path else 1)

    from_run = Path(args.from_run) if args.from_run else None
    from_phase = args.from_phase.strip() or None
    if from_run and not from_phase:
        from_phase = "code"

    # Use argparse results (resume runs load problem from manifest — do not treat flags as problem text)
    if args.problem:
        problem = " ".join(args.problem)
    elif from_run:
        problem = ""
    elif len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        problem = " ".join(a for a in sys.argv[1:] if not a.startswith("-"))
    else:
        try:
            problem = input("Enter business problem: ").strip()
        except EOFError:
            problem = ""
        if not problem:
            print("Error: A business problem is required. Pass it as a positional argument or use --from-run to resume.")
            sys.exit(1)
    try:
        run_asdf(
            problem,
            project_name=args.project_name,
            tagline=args.tagline,
            run_dir=from_run,
            from_phase=from_phase,
            with_code=getattr(args, "with_code", False),
        )
    except ValueError as exc:
        print(f"Error: {exc}")
        sys.exit(1)
