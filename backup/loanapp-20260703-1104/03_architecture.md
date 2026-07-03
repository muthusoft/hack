# Architecture Overview

The AI-Assisted Retail Banking Loan Document Validation & Processing Tracker is a lightweight, modular banking workflow application that supports the full pre-review lifecycle of a retail loan application: intake, checklist derivation, document registration, validation, ownership assignment, status tracking, reminder drafting, readiness summarization, reporting, and closure. The solution is designed around the core business need of ensuring that applications become review-ready only after all mandatory document requirements are satisfied, validated, or formally waived. For the Rajesh Kumar home loan scenario, the system captures the application, derives the required checklist for a salaried home-loan applicant, highlights missing bank statements and address proof, assigns ownership, drafts AI-assisted reminders, validates later submissions, and finally produces a human-reviewed readiness summary before the file is marked Ready for Review.

From an architectural perspective, the solution uses a thin web UI connected to a FastAPI-based backend that exposes application, checklist, document, workflow, assignment, reminder, reporting, and AI-assist APIs. Domain services enforce business rules such as checklist derivation, completeness recalculation, validation outcomes, controlled status transitions, task generation, and role-based access. Operational data is stored in an RDBMS with strong referential integrity and immutable audit logging. AI capabilities are isolated behind an AI Assist service that uses LiteLLM for reminder drafting and readiness summary generation while logging prompts, model metadata, timestamps, and human approval events in compliance with traceability and governance requirements.

The architecture is intentionally implementation-friendly for a hackathon while remaining production-aligned. It supports configurable business rules, document checklists, workflow states, and reminder templates without requiring code changes for every minor policy update. Security controls include authenticated sessions, RBAC, data masking in summary/reporting views, encryption in transit, and controlled prompt payload construction to avoid unnecessary sensitive-data exposure. The design also preserves end-to-end traceability from requirements and stories through services, APIs, database entities, AI prompts, audit evidence, and test coverage, satisfying the stated delivery rubric.

## Logical Architecture
```mermaid
graph TB
    U1[Loan Officer]
    U2[Operations User]
    U3[Relationship Manager]
    U4[Reviewer]

    UI[Web UI / Banking Workbench<br/>Intake, Checklist, Triage, Assignment,<br/>Validation, Tasks, Reminders, Reporting, Closure]

    API[Application API Layer]

    subgraph DS[Domain Services]
        APP[Application Service<br/>create/update application<br/>reference generation]
        CHK[Checklist Service<br/>required docs derivation<br/>rules-based classification]
        DOC[Document Service<br/>upload/register/versioning]
        VAL[Validation Service<br/>document validation outcomes]
        CMP[Completeness Engine<br/>missing/invalid/waived calculation]
        WF[Workflow Service<br/>status transitions & guards]
        ASN[Assignment Service<br/>owner / RM assignment history]
        TASK[Task & Reminder Service<br/>follow-ups, due dates, reminder triggers]
        RPT[Reporting Service<br/>queues, dashboards, exports]
        SEC[Auth & RBAC Service]
        AUD[Audit & Traceability Service]
        CFG[Configuration / Rules Service]
        AI[AI Assist Service<br/>reminder drafting<br/>readiness summary]
    end

    DB[(RDBMS<br/>Applications, Checklists, Documents,<br/>Assignments, Tasks, Audit, AI Logs, Config)]
    LLM[LiteLLM Gateway / LLM Provider]
    AUDB[(Immutable Audit Store / Audit Tables)]

    U1 --> UI
    U2 --> UI
    U3 --> UI
    U4 --> UI

    UI --> API
    API --> SEC
    API --> APP
    API --> CHK
    API --> DOC
    API --> VAL
    API --> CMP
    API --> WF
    API --> ASN
    API --> TASK
    API --> RPT
    API --> AI
    API --> AUD
    API --> CFG

    APP --> DB
    CHK --> CFG
    CHK --> DB
    DOC --> DB
    VAL --> DB
    CMP --> DB
    WF --> DB
    ASN --> DB
    TASK --> DB
    RPT --> DB
    SEC --> DB
    CFG --> DB
    AI --> DB

    AI --> LLM

    APP --> AUD
    CHK --> AUD
    DOC --> AUD
    VAL --> AUD
    CMP --> AUD
    WF --> AUD
    ASN --> AUD
    TASK --> AUD
    AI --> AUD
    SEC --> AUD

    AUD --> AUDB
    AUD --> DB
```

## Technical Architecture
```mermaid
graph TB
    BROWSER[Browser-Based HTML UI<br/>Server-rendered templates / lightweight JS]

    subgraph FASTAPI[FastAPI Backend]
        ROUTER[REST Routes / Controllers]
        AUTH[Session/Auth Middleware<br/>RBAC Enforcement]
        SVC1[Application Service]
        SVC2[Checklist & Rules Service]
        SVC3[Document Registry Service]
        SVC4[Validation Service]
        SVC5[Workflow & Status Service]
        SVC6[Assignment Service]
        SVC7[Task / Reminder Service]
        SVC8[Reporting Service]
        SVC9[AI Assist Service]
        SVC10[Audit Service]
        ORM[SQLAlchemy ORM / Repository Layer]
        JOBS[Background Jobs / Scheduler<br/>reminders, SLA checks, recalculation]
    end

    subgraph DATA[Data Layer]
        SQL[(SQLite for local demo<br/>PostgreSQL for production)]
        FILES[File Storage<br/>local filesystem / object storage abstraction]
    end

    subgraph AIEXT[AI Integration]
        PROMPT[Prompt Builder / Redaction Layer]
        LITELLM[LiteLLM Client]
        MODEL[Configured LLM Provider]
    end

    subgraph CONFIG[Configuration]
        ENV[Environment Config<br/>DB URL, APP_SECRET,<br/>LITELLM_API_KEY, model IDs]
        RULES[Config Tables<br/>document checklist rules,<br/>workflow rules, reminder templates]
    end

    subgraph OBS[Operational Controls]
        LOGS[Application Logs]
        TRACE[Audit / Traceability Logs]
    end

    BROWSER --> ROUTER
    ROUTER --> AUTH
    ROUTER --> SVC1
    ROUTER --> SVC2
    ROUTER --> SVC3
    ROUTER --> SVC4
    ROUTER --> SVC5
    ROUTER --> SVC6
    ROUTER --> SVC7
    ROUTER --> SVC8
    ROUTER --> SVC9
    ROUTER --> SVC10

    SVC1 --> ORM
    SVC2 --> ORM
    SVC3 --> ORM
    SVC4 --> ORM
    SVC5 --> ORM
    SVC6 --> ORM
    SVC7 --> ORM
    SVC8 --> ORM
    SVC9 --> ORM
    SVC10 --> ORM

    ORM --> SQL
    SVC3 --> FILES
    JOBS --> SVC5
    JOBS --> SVC7
    JOBS --> SVC10

    SVC9 --> PROMPT
    PROMPT --> LITELLM
    LITELLM --> MODEL

    ENV --> FASTAPI
    ENV --> LITELLM
    RULES --> SQL

    FASTAPI --> LOGS
    FASTAPI --> TRACE
    SVC10 --> TRACE
```

## Container / Component Diagram
```mermaid
graph TB
    USER[Bank User Browser]

    subgraph C1[Frontend Container]
        WEB[HTML/CSS/JS Web App<br/>Intake, Triage, Validation,<br/>Assignment, Tracking, Reporting]
    end

    subgraph C2[Backend Container - FastAPI App]
        API1[Application & Intake Component]
        API2[Checklist / Classification Component]
        API3[Document Registration Component]
        API4[Validation Component]
        API5[Workflow / Status Component]
        API6[Assignment Component]
        API7[Task / Reminder Component]
        API8[Reporting Component]
        API9[AI Assist Component]
        API10[Audit / Traceability Component]
        API11[Auth / RBAC Component]
        API12[Config / Rules Component]
    end

    subgraph C3[Database Container]
        DB1[(Operational RDBMS)]
    end

    subgraph C4[File Storage Container]
        FS[Document File Store]
    end

    subgraph C5[AI Gateway Container]
        LLMGW[LiteLLM Gateway / SDK Client]
    end

    subgraph C6[External AI Provider]
        EXTLLM[LLM Model Endpoint]
    end

    USER --> WEB
    WEB --> API1
    WEB --> API3
    WEB --> API4
    WEB --> API5
    WEB --> API6
    WEB --> API7
    WEB --> API8
    WEB --> API9
    WEB --> API11

    API1 --> API2
    API1 --> API5
    API1 --> API10
    API2 --> API12
    API2 --> API10
    API3 --> FS
    API3 --> API2
    API3 --> API5
    API3 --> API10
    API4 --> API5
    API4 --> API7
    API4 --> API10
    API5 --> API10
    API6 --> API10
    API7 --> API9
    API7 --> API10
    API8 --> API10
    API9 --> LLMGW
    API9 --> API10
    API11 --> API10
    API12 --> API10

    API1 --> DB1
    API2 --> DB1
    API3 --> DB1
    API4 --> DB1
    API5 --> DB1
    API6 --> DB1
    API7 --> DB1
    API8 --> DB1
    API9 --> DB1
    API10 --> DB1
    API11 --> DB1
    API12 --> DB1

    LLMGW --> EXTLLM
```

## Integration Architecture
```mermaid
sequenceDiagram
    autonumber
    actor U as Bank User
    participant UI as Web UI
    participant API as FastAPI Backend
    participant AUTH as Auth/RBAC
    participant RULES as Rules/Checklist Engine
    participant DB as RDBMS
    participant FS as File Storage
    participant AI as AI Assist Service
    participant LLM as LiteLLM
    participant AUD as Audit/Trace Service

    rect rgb(245,245,255)
        Note over U,DB: 1. Application Intake
        U->>UI: Create loan application
        UI->>API: POST /applications
        API->>AUTH: Validate session + role
        AUTH-->>API: Authorized
        API->>DB: Insert application (Draft)
        API->>RULES: Derive checklist(application profile)
        RULES->>DB: Read checklist configuration
        RULES-->>API: Required document set
        API->>DB: Insert checklist items
        API->>AUD: Log create + checklist derivation
        API-->>UI: Application ref no + Draft + checklist
    end

    rect rgb(245,255,245)
        Note over U,FS: 2. Document Upload and Registration
        U->>UI: Upload KYC / Salary Slip files
        UI->>API: POST /applications/{id}/documents
        API->>AUTH: Validate upload permission
        AUTH-->>API: Authorized
        API->>FS: Store binary file(s)
        FS-->>API: File URI / checksum
        API->>RULES: Classify/confirm document type
        RULES-->>API: Document type / confidence / fallback
        API->>DB: Insert document record + version + metadata
        API->>DB: Update checklist item status
        API->>AUD: Log upload/classification/version event
        API-->>UI: Registered docs + updated completeness
    end

    rect rgb(255,250,240)
        Note over U,DB: 3. Validation and Missing Document Recalculation
        U->>UI: Validate document
        UI->>API: POST /documents/{id}/validate
        API->>AUTH: Validate validator role
        AUTH-->>API: Authorized
        API->>DB: Update validation status + remarks
        API->>DB: Recalculate completeness / pending items
        API->>DB: Upsert follow-up tasks for missing/invalid docs
        API->>AUD: Log validation decision
        API-->>UI: Validation result + task/status updates
    end

    rect rgb(240,255,255)
        Note over U,DB: 4. Assignment and Status Tracking
        U->>UI: Assign / reassign owner
        UI->>API: POST /applications/{id}/assignments
        API->>AUTH: Validate assignment permission
        AUTH-->>API: Authorized
        API->>DB: Update current owner / RM
        API->>DB: Insert assignment history
        API->>AUD: Log assignment event

        U->>UI: Change application status
        UI->>API: POST /applications/{id}/status-transitions
        API->>AUTH: Validate workflow permission
        AUTH-->>API: Authorized
        API->>DB: Read current status + completeness
        API->>RULES: Check transition rules
        RULES-->>API: Allowed/Denied + unmet conditions
        API->>DB: Insert status history when allowed
        API->>AUD: Log status transition
        API-->>UI: Updated application timeline
    end

    rect rgb(255,245,250)
        Note over U,LLM: 5. AI Reminder Drafting
        U->>UI: Generate reminder draft
        UI->>API: POST /applications/{id}/ai/reminder-draft
        API->>AUTH: Validate RM/owner access
        AUTH-->>API: Authorized
        API->>DB: Read pending documents, due dates, customer contact (masked/minimized)
        API->>AI: Build reminder prompt payload
        AI->>LLM: Invoke LiteLLM for reminder generation
        LLM-->>AI: Draft reminder text + metadata
        AI->>DB: Store prompt log, model, response, approval required
        AI->>AUD: Log AI generation event
        API-->>UI: Draft for human review/edit/send
    end

    rect rgb(250,245,255)
        Note over U,LLM: 6. AI Readiness Summary
        U->>UI: Generate readiness summary
        UI->>API: POST /applications/{id}/ai/readiness-summary
        API->>AUTH: Validate reviewer/authorized user
        AUTH-->>API: Authorized
        API->>DB: Read checklist, validations, waivers, tasks, status history
        API->>AI: Build minimized summary payload
        AI->>LLM: Invoke LiteLLM for summary
        LLM-->>AI: Completeness summary + recommendation
        AI->>DB: Store AI output as pending approval
        AI->>AUD: Log AI summary generation
        API-->>UI: Summary with mandatory human approval step

        U->>UI: Approve AI summary
        UI->>API: POST /applications/{id}/ai/readiness-summary/{sid}/approve
        API->>DB: Record approver + approval timestamp
        API->>RULES: Verify all mandatory docs valid/waived
        RULES-->>API: Pass/Fail
        API->>DB: Transition to Ready for Review if pass
        API->>AUD: Log approval + status update
        API-->>UI: Final readiness state
    end
```

## Data Flow Architecture
```mermaid
flowchart LR
    A[Intake Application<br/>Applicant + Loan Details] --> B[Generate Application Reference]
    B --> C[Derive Required Checklist<br/>Based on product + profile + employment]
    C --> D[Register Uploaded Documents<br/>Metadata + version + file storage]
    D --> E[Classify/Map Document Type]
    E --> F[Compare Required vs Received]
    F --> G{Completeness Check}

    G -->|Missing / Invalid / Pending| H[Create or Update Follow-up Tasks]
    H --> I[Assign Owner / Relationship Manager]
    I --> J[Set Status:<br/>Documents Pending / Awaiting Customer Response]
    J --> K[Generate AI Reminder Draft]
    K --> L[Human Review / Edit / Send]
    L --> M[Customer Submits More Documents]
    M --> D

    G -->|All Docs Received| N[Document Validation]
    N --> O{Validation Outcome}
    O -->|Valid| P[Recalculate Completeness]
    O -->|Invalid / Resubmission Required| H
    O -->|Pending Review| J

    P --> Q{All Mandatory Docs Valid or Waived?}
    Q -->|No| H
    Q -->|Yes| R[Generate AI Readiness Summary]
    R --> S[Human Review and Approval]
    S --> T{Workflow Gate Passed?}
    T -->|Yes| U[Mark Ready for Review]
    T -->|No| V[Return to Pending / Validation]

    U --> W[Reporting and Operational Visibility]
    V --> W
    W --> X[Closure Outcome<br/>Ready / Cancelled / Rejected / Incomplete-Closed]

    subgraph Persistence
        DB[(RDBMS)]
        FS[(File Storage)]
        AUD[(Audit + Trace Logs)]
    end

    A --> DB
    C --> DB
    D --> FS
    D --> DB
    E --> DB
    F --> DB
    H --> DB
    I --> DB
    J --> DB
    K --> AUD
    N --> DB
    P --> DB
    R --> AUD
    S --> AUD
    U --> AUD
    X --> DB
```

## Security Architecture

### Authentication and Authorization Approach
- Authentication uses server-side authenticated sessions or signed JWT-backed sessions issued after user login.
- Every API request passes through a centralized Auth/RBAC component.
- Authorization is enforced at:
  - screen/menu level in the UI,
  - endpoint level in FastAPI,
  - action level for sensitive operations such as validation, assignment, waiver approval, closure, and AI approval.
- Recommended model:
  - Users
  - Roles
  - Permissions
  - User-to-branch / scope mappings
- Scope-based filtering ensures users only see records for permitted branches, teams, or assigned workloads.

### Role Matrix
| Capability | Loan Officer | Operations User | Relationship Manager | Reviewer | Admin/Supervisor |
|---|---|---:|---:|---:|---:|
| Create application | Yes | Optional | No | No | Yes |
| Upload/register documents | Yes | Yes | Yes | Optional | Yes |
| Validate documents | No | Yes | Optional if authorized | Yes | Yes |
| Assign/reassign owners | No | Yes | No | No | Yes |
| Generate reminder draft | Yes | Yes | Yes | No | Yes |
| Send/edit reminder | Yes | Yes | Yes | No | Yes |
| Generate readiness summary | Optional | Optional | No | Yes | Yes |
| Approve AI readiness summary | No | Optional | No | Yes | Yes |
| Mark Ready for Review | No | Optional | No | Yes | Yes |
| Record waiver/exception | No | Optional | No | Optional | Yes |
| Close/cancel application | Limited | Yes | No | Yes | Yes |
| View audit/trace data | Limited | Limited | Limited | Limited | Yes |

### Data Protection
- Data in transit: HTTPS/TLS for all browser-to-API and API-to-LiteLLM communication.
- Data at rest:
  - RDBMS encryption at rest.
  - File storage encryption at rest for uploaded documents.
- Sensitive fields:
  - Mask customer mobile/email/PAN-like identifiers in list/report screens unless full access is required.
  - Minimize PII in AI prompt payloads.
- File upload protections:
  - whitelist allowed MIME types/extensions,
  - size limits,
  - checksum capture,
  - malware scan hook if available,
  - no direct public access to stored files.
- Database protections:
  - foreign keys and constraints to prevent orphaned data,
  - soft delete for business records where audit retention is required,
  - immutable audit events stored separately from mutable operational rows.

### Audit Logging
- Immutable audit trail for:
  - application creation,
  - checklist derivation,
  - document upload/versioning,
  - validation decisions,
  - assignment/reassignment,
  - status transitions,
  - task generation/resolution,
  - reminder generation and send action,
  - AI prompt/response metadata and approval,
  - waiver/exception actions,
  - closure actions.
- Each audit record should capture:
  - event type,
  - entity type/id,
  - actor user id,
  - actor role,
  - timestamp,
  - before/after summary where applicable,
  - correlation/trace id,
  - source screen/API.
- Audit logs must be append-only from the application perspective.

### API Key Handling
- `LITELLM_API_KEY` must be supplied through environment configuration or secret manager, never hardcoded.
- The source code includes only a placeholder declaration as required by the specification.
- Access to AI secrets is limited to the backend AI Assist component.
- Keys are excluded from logs, trace dumps, and client payloads.
- Rotate keys via deployment configuration without code change.

## AI-Assist Architecture

### LiteLLM Invocation Points
LiteLLM is invoked in three controlled use cases:

1. **Document classification assist**
   - Used to assist mapping uploaded files or filenames/labels to configured document types when deterministic rules are insufficient.
   - Rules-first approach; AI used as fallback or confidence enhancer.
   - Final mapped type remains system-controlled and user-correctable.

2. **Customer communication drafting**
   - Generates reminder drafts listing pending or invalid documents, due dates, and instructions.
   - Output is always draft-only until a human reviews it.

3. **Readiness summary generation**
   - Produces a concise summary of completeness, validations, waivers, open risks, and recommendation.
   - Cannot directly change workflow status without explicit human approval and business-rule recheck.

### Input Contracts
#### A. Classification Assist Input
- Application reference
- Loan product
- Employment type
- Uploaded file metadata:
  - file name
  - user-selected source
  - optionally OCR-extracted label/snippet if available
- Configured allowable document types

#### B. Reminder Draft Input
- Application reference
- Applicant first/last name or preferred display name
- Loan product
- Pending/invalid/resubmission-required documents
- Due dates
- Branch/owner contact instructions
- Tone template identifier

#### C. Readiness Summary Input
- Application reference
- Product and requested amount band
- Checklist items with statuses
- Validation outcomes and remarks summary
- Active waivers/exceptions
- Open tasks
- Current workflow status
- Recent status/assignment activity summary

### Output Contracts
#### Classification Assist Output
- Suggested document type
- Confidence score
- Reason/explanation
- Optional alternate suggestions

#### Reminder Draft Output
- Subject
- Greeting
- Pending items bullet list
- Submission instructions
- Due date statement
- Professional closing
- Model metadata

#### Readiness Summary Output
- Overall completeness summary
- Mandatory documents received/validated summary
- Pending risks/issues
- Waivers/exceptions summary
- Recommendation:
  - Ready for Review
  - Not Ready for Review
- Confidence/disclaimer metadata

### Guardrails
- Prompt templates are system-owned and versioned.
- Only minimum necessary data is sent to the model.
- No raw full-document content is sent unless explicitly enabled and governed.
- Prompts include instruction boundaries:
  - do not invent missing facts,
  - reflect only supplied status data,
  - if uncertain, state uncertainty,
  - recommendation is advisory only.
- Output validation layer checks:
  - required sections present,
  - no unsupported status recommendation,
  - no prohibited content,
  - no accidental leakage of masked fields.
- If AI output fails validation, the system marks generation as failed and prompts the user to retry or use manual drafting.

### Human-in-the-Loop Controls
- Reminder drafts require user review/edit before send.
- Readiness summaries require explicit human approval.
- Status transition to `Ready for Review` requires:
  1. approved AI summary if used,
  2. deterministic rule validation confirming all mandatory docs are valid or properly waived,
  3. authorized role.
- Users can override AI wording, but system-calculated checklist/completeness remains the source of truth.

### Failure Handling
- If LiteLLM or provider is unavailable:
  - classification falls back to manual document type selection,
  - reminder drafting falls back to standard rule-based template,
  - readiness summary falls back to deterministic completeness snapshot.
- Failures are logged with:
  - request id,
  - model/provider,
  - timestamp,
  - error category,
  - retry count.
- AI timeouts should not block core intake or document registration workflows.
- Circuit breaker / retry with backoff is recommended for provider instability.

## Deployment View

### Runtime Topology
Recommended lightweight production topology:

- **Client Tier**
  - Browser-based internal web application

- **Application Tier**
  - FastAPI application served behind a reverse proxy/load balancer
  - Modular services within the same deployable unit for hackathon simplicity:
    - intake,
    - checklist/classification,
    - document registration,
    - validation,
    - workflow,
    - assignment,
    - tasks/reminders,
    - reporting,
    - AI assist,
    - audit/trace,
    - auth/RBAC

- **Data Tier**
  - PostgreSQL or equivalent RDBMS
  - Encrypted object/file storage for documents

- **External Integration Tier**
  - LiteLLM SDK/gateway
  - Upstream LLM provider endpoint

### Example Environment Layout
- **Web/App Node(s)**
  - 1–2 instances for lightweight deployment
- **Database**
  - Managed PostgreSQL preferred
- **File Store**
  - Local persistent volume for demo or object storage for production
- **Secrets**
  - environment variables or secret vault
- **Background Jobs**
  - optional scheduler/worker for overdue reminders, SLA recalculation, and report materialization

### Configuration
Externalized configuration should include:
- database connection string,
- file storage path/bucket,
- session secret / JWT secret,
- `LITELLM_API_KEY`,
- LiteLLM model name,
- allowed file types and size limits,
- checklist rules version,
- status workflow configuration,
- reminder template settings,
- logging level,
- masking/privacy flags.

### Observability Notes
- Structured application logs with correlation id / trace id.
- Metrics to capture:
  - request latency,
  - error rate,
  - queue/report response time,
  - document upload success/failure,
  - completeness recalculation duration,
  - AI generation latency/failure rate,
  - status transition failures,
  - overdue task counts.
- Tracing should connect:
  - UI action,
  - API endpoint,
  - DB transaction,
  - AI call,
  - audit event.
- Health endpoints:
  - app health,
  - DB connectivity,
  - file store availability,
  - LiteLLM connectivity status.
- Alerting recommendations:
  - repeated AI failures,
  - DB connection exhaustion,
  - rising upload errors,
  - SLA recalculation delays,
  - audit write failures.

### Deployment Security Notes
- Reverse proxy terminates TLS.
- Backend not directly exposed to public internet unless necessary.
- DB accessible only from app tier.
- File store access restricted to backend service account.
- Principle of least privilege applied to service accounts and database roles.

### Scalability Notes
- Stateless FastAPI instances allow horizontal scaling.
- RDBMS remains primary transactional store with indexing on:
  - application reference,
  - status,
  - owner,
  - branch,
  - due date,
  - created date,
  - document/application foreign keys.
- AI features are isolated so they can degrade gracefully without affecting core processing.
- If concurrency approaches the NFR threshold, move scheduled reminders and heavy reporting to async workers.