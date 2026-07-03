#!/usr/bin/env python3
"""List the 12 standalone factory programs (no shared library)."""
from __future__ import annotations

from pathlib import Path

STEPS_DIR = Path(__file__).resolve().parent / "steps"

STEPS = [
    (1, "requirements", "01_requirements.py", "01_requirements.md"),
    (2, "user_stories", "02_user_stories.py", "02_user_stories.md"),
    (3, "architecture", "03_architecture.py", "03_architecture.md"),
    (4, "database", "04_database.py", "04_database.md"),
    (5, "wireframes", "05_wireframes.py", "05_wireframes.md"),
    (6, "specs", "06_specs.py", "06_specs.yaml"),
    (7, "api_spec", "07_api_spec.py", "07_api_spec.md"),
    (8, "coding_prompts", "08_coding_prompts.py", "08_ai_prompts/master_coding_prompt.md"),
    (9, "code_generator", "09_code_generator.py", "app/"),
    (10, "test_cases", "10_test_cases.py", "09_test_cases.csv"),
    (11, "traceability", "11_traceability.py", "10_traceability.csv"),
    (12, "code_review", "12_code_review.py", "11_code_quality_review.md"),
]


def main() -> None:
    print("Standalone factory steps (each file is a complete program):\n")
    for num, step_id, script, artifact in STEPS:
        path = STEPS_DIR / script
        ok = "ok" if path.is_file() else "MISSING"
        print(f"  {num:2d}  {step_id:16s}  factory/steps/{script:28s}  -> {artifact}  [{ok}]")
    print("\nRun one step (interactive prompts):")
    print("  python factory/steps/01_requirements.py")
    print("  python factory/steps/06_specs.py")
    print("\nRun chain:")
    print("  python factory/orchestrator.py")


if __name__ == "__main__":
    main()