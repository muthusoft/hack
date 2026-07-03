Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts (align with these — do not contradict)
{{PRIOR_ARTIFACTS}}
---

Output ONLY Part 1 of the SSD / SPECS YAML (no markdown wrapper — start with `domain:`).

Include:
```yaml
domain: <short-name>
modules:
  - name: ...
    description: ...
    epics: []
epics:
  - id: EPIC-001
    name: ...
    stories: [US-001, ...]
business_rules:
  - id: BR-001
    rule: ...
```

Complete all modules and epics. Do NOT include entities yet.