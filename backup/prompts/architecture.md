Business Problem:
{{BUSINESS_PROBLEM}}

{{DELIVERABLE_STANDARDS}}

---
## Prior Pipeline Artifacts
{{PRIOR_ARTIFACTS}}
---

Produce a **production-ready** architecture document (Markdown only).

## Architecture Overview
Executive summary of system purpose, major components, and deployment model.

## Context Diagram
```mermaid
graph TB
  ...
```

## Component Diagram
```mermaid
graph LR
  ...
```

## Logical Architecture
Layers, modules, responsibilities, boundaries.

## Technical Architecture
Stack: FastAPI, SQLAlchemy, Pydantic, LiteLLM, frontend approach.

## Data Flow
How data moves between UI, API, database, and AI services.

## Integration Architecture
External systems, webhooks, email/notifications if applicable.

## Security Architecture
Authentication, authorization (RBAC matrix), secrets management, audit logging, data protection.

## AI Architecture
LiteLLM usage patterns, prompt boundaries, fallback behavior, PII handling.

## Deployment Architecture
Environments, configuration, health checks.

## Scalability & Reliability
Caching, connection pooling, failure modes.

Include mermaid diagrams where helpful. Complete every section — do NOT truncate.