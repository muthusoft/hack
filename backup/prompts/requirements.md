Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts
{{PRIOR_ARTIFACTS}}
---

Produce **production-quality** functional requirements (Markdown only). Be comprehensive and implementation-ready.

## Functional Requirements
- Number each requirement REQ-001, REQ-002, ...
- Cover the **full** business workflow: intake, validation, triage/classification, assignment, status tracking, notifications, AI-assisted summary, communication drafting, reporting, audit, admin, and closure
- Include: "The system shall support AI features via LiteLLM with `LITELLM_API_KEY` read from environment configuration (never hardcoded)."
- Include RBAC, data validation, and audit trail requirements where applicable

## Non-Functional Requirements
- Security, performance, availability, maintainability, usability, compliance, observability
- Number NFR-001, NFR-002, ...

## Personas
- 4-6 detailed personas with goals, pain points, and primary tasks

## User Journeys
- 2-3 journeys with 8-12 numbered steps each, referencing REQ IDs

## Business Rules
- Numbered BR-001, BR-002, ... (validation, assignment, status transitions, escalation, closure)

## Constraints
- RDBMS persistence (PostgreSQL-ready; SQLite acceptable for dev)
- REST API + web UI
- LiteLLM for AI features
- Production-quality error handling and logging

## Assumptions & Dependencies
- Bullet list

Complete every section. Do NOT truncate.