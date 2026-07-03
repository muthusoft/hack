# Loan Document Validation & Processing Tracker

Full implementation for the loanapp-20260703-1104 specification run.

## Features

- Loan application intake with auto-generated reference numbers
- Configurable document checklist (KYC, Salary Slips, Bank Statements, Address Proof)
- Document upload with version tracking
- **LLM document evaluation** (LiteLLM) with rule-based fallback
- Assignment, workflow status transitions, completeness calculation
- AI customer reminder drafts and readiness summaries (human review required)
- Operational dashboard and audit trail

## Run

```bash
cd app
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8080
```

Or double-click `run.bat`, then open http://127.0.0.1:8080

Local only — binds to `127.0.0.1` (no SSL, no public exposure). Default port **8080** to avoid clashes with other tools on 8000.

## Environment

- `LITELLM_API_KEY` — LiteLLM API key (default embedded in config.py)
- `LITELLM_MODEL` — model id
- `LITELLM_API_BASE` — API base URL

## API

Base path: `/api/v1`

Key endpoints:
- `POST /applications` — create application
- `POST /applications/{id}/documents` — upload document (multipart)
- `POST /documents/{submission_id}/validations` — validate (`{"use_llm": true}`)
- `POST /ai/applications/{id}/reminder-drafts`
- `POST /ai/applications/{id}/readiness-summaries`

Pass `X-User-Id` header to simulate RBAC (seeded users 1–5).

## Demo flow (Rajesh Kumar)

1. Intake → **Fill Rajesh Kumar Demo** → Create Application
2. Derive Checklist
3. Upload KYC + Salary Slips PDFs
4. Run **Evaluate with LLM** on each submission
5. Upload Bank Statements + Address Proof, validate
6. Generate Readiness Summary → transition to Ready for Review