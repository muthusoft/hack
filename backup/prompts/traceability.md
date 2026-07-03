Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts (align with these — do not contradict)
{{PRIOR_ARTIFACTS}}
---

Output ONLY valid CSV (no markdown, no prose). First line must be the header.

Required columns:
Requirement,Story,Spec_Module,DB_Table,API_Endpoint,Code_Module,Test_ID,AI_Prompt,Demo_Evidence,Notes

Generate 20-30 rows mapping end-to-end traceability:
requirements → user stories → specs → database tables → API endpoints → code modules → test cases → coding prompts → demo evidence.

Use IDs from prior artifacts (REQ-*, US-*, TC-*, EPIC-*, BR-*).
Complete every row — do NOT truncate the CSV.