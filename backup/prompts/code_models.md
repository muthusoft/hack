Create a **minimal** SQLAlchemy models file for this business problem.

Business Problem: {{BUSINESS_PROBLEM}}
Project: {{PROJECT_NAME}}

{{CODE_GEN_SCOPE}}

Rules (strict):
- **Maximum 4 ORM tables** — typically User + 1-2 core entities + optional lookup
- **Under 180 lines** — complete file, no truncation
- Omit: audit logs, history tables, assignment logs, readiness snapshots, config masters
- SQLAlchemy 2.0 (`DeclarativeBase`, `Mapped`, `mapped_column`)
- File: `backend/models.py` only
- Output ONLY valid Python, no markdown fences

Prior artifacts (pick the smallest viable subset):
{{PRIOR_ARTIFACTS}}