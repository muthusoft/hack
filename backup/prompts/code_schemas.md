Create COMPLETE Pydantic v2 schemas for this exact business problem.

Business Problem: {{BUSINESS_PROBLEM}}

Project: {{PROJECT_NAME}} — {{TAGLINE}}

Implement request/response schemas that match the database design, specs, and API below.

---
## Prior Pipeline Artifacts (implement exactly — do not contradict)
{{PRIOR_ARTIFACTS}}
---

{{CODE_GEN_SCOPE}}

## Generated models.py (schemas MUST use these exact ORM class and column names)
{{GENERATED_MODELS}}
---

## Required field names (NON-NEGOTIABLE — copy exactly)
{{SCHEMA_FIELD_SPEC}}
---

## Implementation brief (from 07 coding prompts — primary guide)
{{CODING_PROMPT_SECTION}}
---

Strict requirements:
- File: `backend/schemas.py` only
- Mirror every ORM model above with matching class and field names (do not rename entities in schemas)
- Out/Response schemas must use the same field names as ORM columns (`employee_id` not `submitted_by_id` unless models use that)
- Enum classes shared with models must use identical values
- Use `from pydantic import BaseModel, Field, ConfigDict` (Pydantic v2)
- Define Create, Update (if needed), and Out/Response models for each domain entity in the API spec
- Use appropriate types (Decimal for money, datetime where needed, enums matching models.py)
- Include any action/review payloads the API spec defines
- Do NOT import FastAPI or SQLAlchemy here
- NEVER truncate — file must end with valid Python
- Output ONLY the complete schemas.py file. No markdown fences. No explanations.