Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts (align with these — do not contradict)
{{PRIOR_ARTIFACTS}}
---

Output ONLY Part 2 of the architecture document (Markdown). Do NOT repeat Part 1.

## Integration Architecture
```mermaid
sequenceDiagram
...
```
Show integrations between UI, API, database, and LiteLLM.

## Data Flow Architecture
```mermaid
flowchart LR
...
```
Show intake → validation → assignment → status → AI summary → communication → closure.

## Security Architecture
- Authentication/authorization approach, role matrix, data protection, audit logging, API key handling

## AI-Assist Architecture
- Where LiteLLM is invoked (summary, classification, communication drafting)
- Input/output contracts, guardrails, human-in-the-loop, failure handling

## Deployment View
- Runtime topology, config, observability notes

Complete every section. Close all mermaid fences.