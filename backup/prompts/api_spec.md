Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts
{{PRIOR_ARTIFACTS}}
---

Produce a **production-ready** API specification (Markdown only).

**CRITICAL:** Endpoints MUST appear in this markdown table format:

## REST API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/...` | ... |

Include **all** endpoints for the full workflow:
- CRUD for every core resource
- Workflow actions (assign, transition status, close, escalate)
- Search/list with pagination and filters
- Auth endpoints if required
- `POST /api/v1/ai/summarize` and `POST /api/v1/ai/draft` (or domain-specific AI routes)
- Health check

Use `/api/v1` prefix. Add sections below the table:

## Authentication & Authorization
How clients authenticate; role requirements per endpoint group.

## Request / Response Schemas
Pydantic-style JSON examples for create, update, list response, error response.

## Validation Rules
Per-endpoint validation referencing VR-xxx from specs.

## Error Responses
Standard 400/401/403/404/422/500 JSON shapes.

## Pagination & Filtering
Query params for list endpoints.

Complete every endpoint — do NOT truncate.