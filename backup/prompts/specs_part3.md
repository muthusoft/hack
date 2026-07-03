Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts (align with these — do not contradict)
{{PRIOR_ARTIFACTS}}
---

Output ONLY Part 3 of the SSD / SPECS YAML. Do NOT repeat Parts 1-2.

Continue YAML with:

```yaml
workflows:
  - name: ...
    trigger: ...
    steps: []
screen_behaviors:
  - screen: Intake|Triage|Assignment|...
    fields: []
    actions: []
    validations: []
api_endpoints:
  - method: GET|POST|PATCH
    path: /api/...
    description: ...
    request_schema: ...
    response_schema: ...
validation_rules:
  - id: VR-001
    target: ...
    rule: ...
file_tree:
  app/:
    backend/: []
    frontend/: []
```

Include 10-16 API endpoints covering intake, assignment, status, AI summary, communication, closure.
Complete all sections — close all YAML structures properly.