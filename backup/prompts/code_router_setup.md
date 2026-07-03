Create PART 1 of 2 for `backend/routers/api.py` — router setup and read-only endpoints.

Business Problem: {{BUSINESS_PROBLEM}}

Project: {{PROJECT_NAME}} — {{TAGLINE}}

---
## Prior Pipeline Artifacts (canonical: database + specs + api_spec)
{{PRIOR_ARTIFACTS}}
---

{{DOMAIN_CONTRACT}}
---

## Generated models.py (import ONLY these ORM classes)
{{GENERATED_MODELS}}
---

## Generated schemas.py (import ONLY these Pydantic classes)
{{GENERATED_SCHEMAS}}
---

## Implementation brief (from 07 coding prompts — match every endpoint path)
{{CODING_PROMPT_SECTION}}
---

Output PART 1 only:
- File: `backend/routers/api.py`
- Import from `backend.database`, `backend.models`, `backend.schemas`
- Import ONLY model/schema classes listed in DOMAIN CONTRACT — exact names
- Use exact ORM column names from models — do not invent fields that are not on the model
- Create `router = APIRouter(prefix="{{API_PREFIX}}", tags=["api"])` — prefix must match spec
- Implement GET/list and GET-by-id endpoints from the API spec
- Use `Depends(get_db)` and proper HTTPException handling
- Do NOT implement POST/PATCH/DELETE yet (part 2 adds mutations)
- Keep under 120 lines. NEVER truncate.
- Output ONLY Python code. No markdown fences.