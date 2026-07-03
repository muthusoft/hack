Create PART 2 of 2 — append mutation endpoints to the existing `backend/routers/api.py`.

Business Problem: {{BUSINESS_PROBLEM}}

Project: {{PROJECT_NAME}} — {{TAGLINE}}

---
## Prior Pipeline Artifacts (canonical: database + specs + api_spec)
{{PRIOR_ARTIFACTS}}
---

{{DOMAIN_CONTRACT}}
---

## Generated models.py
{{GENERATED_MODELS}}
---

## Generated schemas.py
{{GENERATED_SCHEMAS}}
---

## Implementation brief (from 07 coding prompts — match every endpoint path)
{{CODING_PROMPT_SECTION}}
---

Output PART 2 only:
- Do NOT repeat imports or recreate `router = APIRouter(...)` — only add new endpoint functions
- Implement POST, PATCH, PUT, DELETE endpoints from the API spec
- Reuse models/schemas from part 1. Match paths exactly.
- Keep under 120 lines. NEVER truncate.
- Output ONLY the new Python functions to append. No markdown fences.

---
## Part 1 tail (continue after this)
{{ROUTER_PART1_EXCERPT}}