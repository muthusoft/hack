Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts (align with these — do not contradict)
{{PRIOR_ARTIFACTS}}
---

Output ONLY valid CSV (no markdown, no prose). First line must be the header.

Required columns:
ID,Category,Description,Preconditions,Steps,Expected,Priority,Traces_To

Categories to cover (at least 2 cases each):
Positive, Negative, Boundary, Validation, Workflow, Exception, Security, AI_Output_Review

Generate 24-32 test cases (TC-001 through TC-032) specific to this domain.
Map Traces_To to US-xxx or REQ-xxx from prior artifacts.
Complete every row — do NOT truncate the CSV.