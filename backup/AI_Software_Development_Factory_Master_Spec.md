# AI Software Development Factory (ASDF)

## Vision

Build an **AI Software Development Factory** that transforms a business problem into a complete, production-ready software project using AI agents.

The factory should orchestrate specialized AI agents that collaboratively produce all SDLC artifacts before implementation. The generated artifacts can then be consumed by AI coding assistants such as Cursor, Claude Code, GitHub Copilot, Gemini CLI, or Codex to generate the application.

---

# Primary Goal

Input:

> Business problem written in natural language.

Output:

- Functional Requirements
- Non-functional Requirements
- User Stories
- Acceptance Criteria
- Story-to-Spec Decomposition (SSD)
- DSL/YAML Specifications
- UI/Wireframes
- Database Design
- ER Diagram
- API Specifications
- Architecture Diagrams
- Folder Structure
- Cursor/AI Coding Prompts
- Test Cases
- Traceability Matrix
- Documentation
- AI Code Review Report

---

# Technology Stack

## Backend

- Python 3.12+
- FastAPI
- Pydantic
- SQLAlchemy
- SQLite (MVP)
- PostgreSQL (Production)

## AI

- LiteLLM
- LangGraph
- Jinja2

## Frontend

- React
- TailwindCSS
- shadcn/ui

## Documentation

- Markdown
- Mermaid

---

# High Level Architecture

```text
Business Problem
        │
        ▼
AI Workflow Orchestrator
        │
 ├── Business Analyst Agent
 ├── Product Owner Agent
 ├── Story Agent
 ├── SSD Agent
 ├── DSL Agent
 ├── UI Agent
 ├── Architecture Agent
 ├── Database Agent
 ├── API Agent
 ├── Prompt Generator Agent
 ├── Test Agent
 ├── Documentation Agent
 ├── Traceability Agent
 └── Code Review Agent
```

---

# Agent Responsibilities

## Business Analyst Agent

Input:
- Business Problem

Output:
- Functional Requirements
- Non-functional Requirements
- Business Rules
- Personas
- Constraints
- Assumptions

---

## Product Owner Agent

Output:
- Epics
- User Stories
- Acceptance Criteria
- Priorities
- BDD Scenarios

---

## SSD Agent

Convert stories into:

- Modules
- Components
- Screens
- APIs
- Database Entities
- Validation Rules

---

## DSL Agent

Generate structured YAML specifications.

Example:

```yaml
story: US001

screen:
  CreateCustomer

fields:
  customerName:
    type: string
    required: true
```

---

## UI Agent

Generate

- Navigation
- Wireframes
- Component hierarchy
- Responsive layouts

---

## Architecture Agent

Generate

- Context Diagram
- Container Diagram
- Component Diagram
- Sequence Diagram
- Deployment Diagram

Prefer Mermaid syntax.

---

## Database Agent

Generate

- Logical Model
- Physical Model
- SQL
- Prisma Schema
- ER Diagram

---

## API Agent

Generate

- REST APIs
- DTOs
- OpenAPI Specification
- Validation Rules

---

## Prompt Generator Agent

Generate AI coding prompts instead of application code.

Example output:

001_project_setup.md

002_database.md

003_authentication.md

004_customer_module.md

005_order_module.md

...

---

## Test Agent

Generate

- Functional Test Cases
- Regression Tests
- Negative Tests
- Edge Cases
- CSV
- Excel

---

## Traceability Agent

Generate Requirement → Story → Spec → API → Code → Test mappings.

---

## Documentation Agent

Generate

- README
- Deployment Guide
- Developer Guide
- User Guide
- Operations Guide

---

## Code Review Agent

Python + Streamlit application.

Capabilities

- Scan repository
- Review source code
- Maintainability score
- Security score
- Complexity score
- Documentation score
- AI Recommendations
- Export PDF

---

# Folder Structure

```text
software-factory/

app/
    agents/
    api/
    orchestrator/
    prompts/
    templates/
    services/
    models/
    utils/

generated/
    requirements/
    stories/
    specs/
    dsl/
    architecture/
    wireframes/
    database/
    api/
    prompts/
    tests/
    traceability/
    docs/
```

---

# Orchestrator Workflow

```text
Business Problem
      ↓
Business Analyst
      ↓
Product Owner
      ↓
Stories
      ↓
SSD
      ↓
Architecture
      ↓
Database
      ↓
API
      ↓
DSL
      ↓
Wireframes
      ↓
Prompt Generation
      ↓
Testing
      ↓
Documentation
      ↓
Quality Review
```

Use LangGraph to orchestrate all agents.

---

# Engineering Principles

- SOLID
- Clean Architecture
- Dependency Injection
- Thin Controllers
- Reusable Services
- Strong Typing
- Structured Outputs (Pydantic)
- Prompt Versioning
- Template Driven Generation

---

# Deliverables

Each generated artifact should include:

- Unique ID
- Version
- Generated Timestamp
- Source Agent
- Dependencies

---

# AI Prompt Management

Store prompts in:

```
prompts/
```

Every prompt must be version-controlled and reusable.

---

# Final Objective

The AI Software Development Factory should generate all SDLC artifacts for any business problem. It should **not** directly generate the full application source code. Instead, it should generate high-quality specifications, prompts, and engineering assets that can be executed by AI coding assistants like Cursor, Claude Code, GitHub Copilot, Gemini CLI, or Codex to build the final application.
