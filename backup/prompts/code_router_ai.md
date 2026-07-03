Create `backend/routers/ai.py` — a small AI analysis router.

Business Problem: {{BUSINESS_PROBLEM}}

---
## Prior Pipeline Artifacts
{{PRIOR_ARTIFACTS}}
---

## Implementation brief (from 07 coding prompts)
{{CODING_PROMPT_SECTION}}
---

Requirements:
- `router = APIRouter(prefix="/api/ai", tags=["ai"])`
- `POST /analyze` accepting `{"text": "..."}` 
- Use `LITELLM_API_KEY`, `LITELLM_MODEL`, `LITELLM_API_BASE` from `backend.config`
- try/except with sensible stub response if LLM fails
- Under 80 lines. Output ONLY Python. No markdown fences.