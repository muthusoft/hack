Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts (align with these — do not contradict)
{{PRIOR_ARTIFACTS}}
---

Output ONLY Part 2 of the SSD / SPECS YAML. Do NOT repeat Part 1.

Continue YAML with ALL domain entities and fields:

```yaml
entities:
  - name: EntityName
    description: ...
    fields:
      - name: field
        type: string|integer|decimal|datetime|boolean|enum
        required: true|false
        description: ...
        validation: ...
```

Include every core entity from the database design. Complete every entity — do NOT truncate mid-entity.