#!/usr/bin/env python3
"""
Run the 12 standalone factory steps as separate subprocesses (no shared library).

Interactive (no args):
  python factory/orchestrator.py

With args (automation):
  python factory/orchestrator.py --problem "..." --name "LoanApp"
  python factory/orchestrator.py --run-dir generated/LoanApp-... --from-step 6
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS_DIR = Path(__file__).resolve().parent / "steps"

STEPS = [
    ("01_requirements.py", "requirements"),
    ("02_user_stories.py", "user_stories"),
    ("03_architecture.py", "architecture"),
    ("04_database.py", "database"),
    ("05_wireframes.py", "wireframes"),
    ("06_specs.py", "specs"),
    ("07_api_spec.py", "api_spec"),
    ("08_coding_prompts.py", "coding_prompts"),
    ("09_code_generator.py", "code_generator"),
    ("10_test_cases.py", "test_cases"),
    ("11_traceability.py", "traceability"),
    ("12_code_review.py", "code_review"),
]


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


def _run_step(
    script: str,
    step_id: str,
    run_dir: Path | None,
    problem: str,
    name: str,
) -> Path:
    path = STEPS_DIR / script
    if not path.is_file():
        raise FileNotFoundError(path)
    cmd = [sys.executable, str(path)]
    if run_dir is not None:
        cmd.extend(["--run-dir", str(run_dir)])
    else:
        cmd.extend(["--problem", problem, "--name", name])
    print(f"\n>>> {script} ({step_id})")
    print("    " + " ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if proc.stdout:
        print(proc.stdout, end="" if proc.stdout.endswith("\n") else "\n")
    if proc.returncode != 0:
        if proc.stderr:
            print(proc.stderr, file=sys.stderr)
        raise SystemExit(proc.returncode)
    if run_dir is None:
        m = re.search(r"Created run:\s*(.+)", proc.stdout or "")
        if m:
            return Path(m.group(1).strip())
        gen = ROOT / "generated"
        if gen.is_dir():
            dirs = sorted(gen.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
            if dirs:
                return dirs[0]
    assert run_dir is not None
    return run_dir


def main() -> None:
    ap = argparse.ArgumentParser(description="Run standalone factory steps (subprocess chain).")
    ap.add_argument("--problem", default="", help="Business problem (prompted if omitted)")
    ap.add_argument("--name", default="", help="Project name (prompted if omitted)")
    ap.add_argument("--run-dir", default="", help="Existing generated/<run>/ directory")
    ap.add_argument("--from-step", type=int, default=0, metavar="N", help="Start at step N (1-12)")
    ap.add_argument("--to-step", type=int, default=0, metavar="N", help="Stop at step N (1-12)")
    args = ap.parse_args()

    from_step = args.from_step or 1
    to_step = args.to_step or 12
    if from_step < 1 or to_step > 12 or from_step > to_step:
        raise SystemExit("--from-step / --to-step must be in 1..12 and from <= to")

    run_dir_str = args.run_dir.strip()
    problem = args.problem.strip()
    name = args.name.strip() or "App"

    if _is_interactive():
        if not run_dir_str and from_step > 1:
            run_dir_str = _prompt_run_dir()
        elif run_dir_str and from_step == 1:
            use_existing = _prompt_line("Use existing run folder instead of new? (y/N)", default="n").lower()
            if use_existing in ("y", "yes"):
                run_dir_str = _prompt_run_dir()
                if from_step == 1:
                    from_step = int(_prompt_line("Start from step", default="2") or "2")

        if not run_dir_str and from_step == 1:
            if not problem:
                problem = _prompt_problem().strip()
            if len(problem) < 20:
                raise SystemExit("Business problem must be at least 20 characters")
            if not args.name.strip():
                name = _prompt_line("Project name", default="App") or "App"

        if args.from_step == 0 and args.to_step == 0:
            from_step = int(_prompt_line("From step (1-12)", default=str(from_step)) or str(from_step))
            to_step = int(_prompt_line("To step (1-12)", default=str(to_step)) or str(to_step))

    run_dir = Path(run_dir_str).resolve() if run_dir_str else None
    if run_dir is not None and not run_dir.is_dir():
        raise SystemExit(f"Run directory not found: {run_dir}")

    if run_dir is None and from_step == 1 and len(problem) < 20:
        raise SystemExit("Provide a business problem (20+ chars) or --run-dir")

    print(f"\nRunning steps {from_step}–{to_step}")
    for i in range(from_step - 1, to_step):
        script, step_id = STEPS[i]
        run_dir = _run_step(script, step_id, run_dir, problem, name)

    print(f"\nDone. Run directory: {run_dir}")


if __name__ == "__main__":
    main()