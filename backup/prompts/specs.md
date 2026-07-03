Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts
{{PRIOR_ARTIFACTS}}
---

Output **complete YAML only** (no markdown wrapper). Cover the full domain — all entities, workflows, and API endpoints from prior artifacts.

domain: <short-name>
modules:
  - name: ...
    description: ...
entities:
  - name: ...
    fields: [...]
    relationships: [...]
workflows:
  - name: ...
    steps: [...]
    states: [...]
api_endpoints:
  - method: GET|POST|PATCH|DELETE
    path: /api/v1/...
    description: ...
    request_schema: ...
    response_schema: ...
validation_rules:
  - id: VR-001
    rule: ...
state_machines:
  - entity: ...
    states: [...]
    transitions: [...]

Align entity names and paths with database and API spec. Complete every block — do NOT truncate.