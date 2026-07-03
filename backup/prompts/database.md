Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts
{{PRIOR_ARTIFACTS}}
---

Produce a **production-ready** database design (Markdown only). Include all entities needed for the full workflow.

## Logical Data Model
- All entities, attributes, relationships, cardinality
- Reference REQ/US IDs where relevant

## Physical Schema (SQL)
```sql
-- Complete CREATE TABLE statements for every entity
-- Include PKs, FKs, UNIQUE, CHECK, indexes
```

## ER Diagram
```mermaid
erDiagram
  ...
```

## Data Dictionary
Table documenting each table and column (name, type, nullable, description).

## Sample Data
```sql
-- Realistic INSERT statements for core tables (3-5 rows each)
```

## Migration & Integrity Notes
- Alembic/migration approach
- Soft-delete vs hard-delete policy
- Audit/history tables if required by architecture

Complete all SQL — do NOT truncate mid-statement.