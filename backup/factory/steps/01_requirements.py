#!/usr/bin/env python3
"""
Step 01 — Functional Requirements
Self-contained program (no factory/lib). Engine: ailazza.py + prompts/.

Usage:
  python factory/steps/01_requirements.py
  python factory/steps/01_requirements.py --problem "..." --name MyApp
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import ailazza

STEP_NUMBER = 1
STEP_ID = "requirements"
STEP_LABEL = "Functional Requirements"
SCRIPT = "01_requirements.py"
OUTPUT_PATH = "01_requirements.md"
ARTIFACT_KEY = 'requirements'
PRIOR_PATHS = []
PRIOR_KEYS = []
MIN_LEN = 80
PHASE_LABEL = "=== PHASE: business_analyst ==="
SYSTEM = 'You are an expert software engineer and business analyst. Produce production-quality, complete deliverables.'

LITELLM_API_KEY = "sk-Tv5KWhn6rVDJ6y6y9VOdpg"
PIPELINE = "factory-standalone-v1"

def _sha256_file(path: Path):
    if not path.is_file():
        return None
    import hashlib
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return "sha256:" + h.hexdigest()


def _file_stats(path: Path) -> dict:
    if not path.exists():
        return {"exists": False}
    if path.is_dir():
        n = sum(1 for f in path.rglob("*") if f.is_file())
        return {"exists": True, "type": "directory", "files": n}
    text = path.read_text(encoding="utf-8", errors="replace")
    return {
        "exists": True, "type": "file", "bytes": path.stat().st_size,
        "lines": len(text.splitlines()), "sha256": _sha256_file(path),
    }


def _resolve_run_dir(run_dir: str) -> Path:
    p = Path(run_dir)
    return p if p.is_absolute() else ROOT / p


def _ensure_priors(run_dir: Path, priors: list[str]) -> None:
    missing = []
    for rel in priors:
        p = run_dir / rel
        if rel.endswith("/"):
            if not p.is_dir():
                missing.append(rel)
        elif not p.exists() or p.stat().st_size < 10:
            missing.append(rel)
    if missing:
        raise FileNotFoundError("Missing prior artifacts:\n  - " + "\n  - ".join(missing))


def _load_manifest(run_dir: Path) -> dict:
    p = run_dir / "manifest.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _save_manifest(run_dir: Path, manifest: dict) -> None:
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def _default_deliverables():
    return [
        {"key": "requirements", "label": "Functional Requirements Document", "path": "01_requirements.md", "weight": 12},
        {"key": "stories", "label": "User Stories & Acceptance Criteria", "path": "02_user_stories.md", "weight": 8},
        {"key": "architecture", "label": "Application & Technical Architecture", "path": "03_architecture.md", "weight": 10},
        {"key": "database", "label": "Database Design / Data Models", "path": "04_database.md", "weight": 10},
        {"key": "wireframes", "label": "Wireframes / UI Design", "path": "05_wireframes.md", "weight": 8},
        {"key": "specs", "label": "Story-to-Spec / SPECS YAML", "path": "06_specs.yaml", "weight": 10},
        {"key": "api", "label": "API Specifications", "path": "07_api_spec.md", "weight": 5},
        {"key": "prompts", "label": "AI Coding Prompts", "path": "08_ai_prompts/coding_prompts.md", "weight": 5},
        {"key": "code", "label": "Software Code & Working Application", "path": "app/", "weight": 20},
        {"key": "tests", "label": "Functional Test Scripts (CSV)", "path": "09_test_cases.csv", "weight": 7},
        {"key": "traceability", "label": "Traceability Matrix (CSV)", "path": "10_traceability.csv", "weight": 7},
        {"key": "review", "label": "Code Quality Review Agent Report", "path": "11_code_quality_review.md", "weight": 8},
    ]


def _init_manifest(run_dir: Path, project_name: str, tagline: str, problem: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    _save_manifest(run_dir, {
        "run_id": run_dir.name, "project_name": project_name, "tagline": tagline,
        "problem": problem, "pipeline": PIPELINE, "created_at": now, "generated_at": now,
        "steps_completed": [], "last_step": None, "deliverables": _default_deliverables(),
    })


def _update_manifest(run_dir: Path, status: str, receipt_rel: str) -> None:
    manifest = _load_manifest(run_dir)
    if not manifest:
        return
    entry = {
        "id": STEP_ID, "number": STEP_NUMBER, "status": status,
        "receipt": receipt_rel, "at": datetime.now(timezone.utc).isoformat(),
    }
    completed = [c for c in (manifest.get("steps_completed") or []) if c.get("id") != STEP_ID]
    if status == "success":
        completed.append(entry)
    completed.sort(key=lambda x: x.get("number", 0))
    manifest["steps_completed"] = completed
    manifest["last_step"] = entry
    manifest["generated_at"] = entry["at"]
    _save_manifest(run_dir, manifest)


def _write_receipt(run_dir: Path, *, status: str, started, finished, cli: str,
                   input_paths: list, output_path: str | None, validation=None, error=None, extra=None) -> Path:
    (run_dir / "steps").mkdir(parents=True, exist_ok=True)
    hashes = {}
    for rel in input_paths:
        d = _sha256_file(run_dir / rel)
        if d:
            hashes[rel] = d
    out = _file_stats(run_dir / output_path) if output_path else {}
    receipt = {
        "step_id": STEP_ID, "step_number": STEP_NUMBER, "label": STEP_LABEL,
        "program": f"factory/steps/{SCRIPT}", "status": status,
        "started_at": started.isoformat(), "finished_at": finished.isoformat(),
        "duration_sec": round((finished - started).total_seconds(), 2),
        "inputs": {"run_dir": str(run_dir).replace("\\", "/"), "required_artifacts": input_paths, "input_hashes": hashes},
        "outputs": {"primary": output_path, **out},
        "validation": validation or {}, "error": error, "cli_echo": cli,
        **(extra or {}),
    }
    path = run_dir / "steps" / f"{STEP_NUMBER:02d}_{STEP_ID}.json"
    path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return path


def _write_index(run_dir: Path) -> None:
    m = _load_manifest(run_dir)
    if not m:
        return
    body = f"""# {m.get('project_name', 'Project')}

{m.get('tagline', '')}

**Business Problem**
{m.get('problem', '')}

**Pipeline** {PIPELINE}
See steps/ for receipts.
"""
    (run_dir / "index.md").write_text(body, encoding="utf-8")


def _is_interactive() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def _prompt_line(label: str, *, default: str = "", required: bool = False) -> str:
    hint = f" [{default}]" if default else ""
    while True:
        try:
            raw = input(f"{label}{hint}: ").strip()
        except EOFError:
            raw = ""
        val = raw or default
        if val or not required:
            return val
        print("  Required — please enter a value.")


def _prompt_problem() -> str:
    print("\nDescribe your business problem (20+ characters).")
    print("Enter text; blank line when finished:\n")
    lines: list[str] = []
    while True:
        try:
            line = input("> " if not lines else "  ")
        except EOFError:
            break
        if not line.strip() and lines:
            break
        if line.strip():
            lines.append(line.strip())
    return " ".join(lines)


def _list_run_dirs() -> list[Path]:
    gen = ROOT / "generated"
    if not gen.is_dir():
        return []
    dirs = [p for p in gen.iterdir() if p.is_dir() and not p.name.startswith("_")]
    return sorted(dirs, key=lambda p: p.stat().st_mtime, reverse=True)


def _prompt_run_dir() -> str:
    runs = _list_run_dirs()
    if runs:
        print("\nRecent runs:")
        for i, p in enumerate(runs[:10], 1):
            print(f"  {i}. {p.relative_to(ROOT)}")
    while True:
        val = _prompt_line("Run folder (path or number)", required=True)
        if val.isdigit() and runs:
            idx = int(val) - 1
            if 0 <= idx < min(len(runs), 10):
                return str(runs[idx].relative_to(ROOT)).replace("\\", "/")
        if val:
            return val



def main() -> int:
    parser = argparse.ArgumentParser(description=f"Step {STEP_NUMBER}: {STEP_LABEL}")
    parser.add_argument("--run-dir", help="Generated run folder")
    parser.add_argument("--problem", help="Business problem (optional if interactive)")
    parser.add_argument("--name", "--project-name", dest="project_name")
    parser.add_argument("--tagline")
    parser.add_argument("--code-model")
    args = parser.parse_args()

    problem = (args.problem or "").strip()
    if not problem and _is_interactive():
        problem = _prompt_problem().strip()
    if len(problem) < 20:
        parser.error("Business problem is required (min 20 characters)")

    project_name = args.project_name
    if not project_name and _is_interactive():
        auto = ailazza.make_project_name(problem)
        project_name = _prompt_line("Project name", default=auto) or auto

    tagline = args.tagline
    if not tagline and _is_interactive():
        import re
        auto_tag = " ".join(re.findall(r"\b[A-Za-z]+\b", problem)[:4]).title() + " System"
        tagline = _prompt_line("Tagline", default=auto_tag) or auto_tag

    ailazza.apply_cli_config(api_key=LITELLM_API_KEY, code_model=args.code_model)

    started = datetime.now(timezone.utc)
    cli = f"python factory/steps/{SCRIPT}"

    run_dir = None
    validation = {}
    try:

        import re
        project_name = project_name or ailazza.make_project_name(problem)
        tagline = tagline or (" ".join(re.findall(r"\b[A-Za-z]+\b", problem)[:4]).title() + " System")
        clean = re.sub(r"[^A-Za-z0-9]", "", project_name)[:20] or "Project"
        ts = datetime.now().strftime("%Y%m%d-%H%M")
        run_dir = ROOT / "generated" / f"{clean}-{ts}"
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "steps").mkdir(exist_ok=True)
        ctx = ailazza.PipelineContext(problem, clean, project_name, tagline)
        _init_manifest(run_dir, project_name, tagline, problem)
        print(f"Created run: {run_dir}")

        ailazza.run_phase(
            PHASE_LABEL, STEP_ID, ARTIFACT_KEY, ctx, run_dir / OUTPUT_PATH,
            list(PRIOR_KEYS), min_len=MIN_LEN, system=SYSTEM,
        )
        validation = {}

        finished = datetime.now(timezone.utc)
        receipt = _write_receipt(
            run_dir, status="success", started=started, finished=finished, cli=cli,
            input_paths=PRIOR_PATHS, output_path=OUTPUT_PATH, validation=validation,
        )
        rel = str(receipt.relative_to(run_dir)).replace("\\", "/")
        _update_manifest(run_dir, "success", rel)
        print(f"\n[SUCCESS] Step {STEP_NUMBER} ({STEP_ID})")
        print(f"  Run: {run_dir}")
        print(f"  Receipt: {receipt}")
        return 0
    except Exception as exc:
        finished = datetime.now(timezone.utc)
        if run_dir is None:
            run_dir = ROOT / "generated" / "_failed"
            run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "steps").mkdir(exist_ok=True)
        receipt = _write_receipt(
            run_dir, status="failed", started=started, finished=finished, cli=cli,
            input_paths=PRIOR_PATHS, output_path=OUTPUT_PATH, error=str(exc),
            extra={"traceback": traceback.format_exc()},
        )
        rel = str(receipt.relative_to(run_dir)).replace("\\", "/")
        _update_manifest(run_dir, "failed", rel)
        print(f"[FAILED] Step {STEP_NUMBER}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
