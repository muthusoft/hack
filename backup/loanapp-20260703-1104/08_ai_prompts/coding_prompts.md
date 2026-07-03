### PROMPT-01: Project Structure & Backend Setup
```text
Build a production-quality hackathon MVP for: **AI-Assisted Retail Banking Loan Document Validation & Processing Tracker**.

You are implementing the initial project structure and backend foundation in a way that future prompts can extend cleanly without refactoring.

## Tech Stack Mandate
- Backend: **FastAPI**
- Persistence: **SQLAlchemy + SQLite**
- Templates/UI support: Jinja2 templates may be included, but frontend prompt will later require a single-file HTML UI
- Validation: Pydantic
- Migrations: lightweight bootstrap via SQLAlchemy create_all is acceptable for hackathon, but structure code so Alembic can be added later
- AI integration abstraction: LiteLLM client wrapper
- Auth: simple session or bearer token mock auth suitable for demo, but structured for RBAC
- File storage: local filesystem abstraction for uploaded docs
- Testing: pytest scaffolding
- Config: environment-based settings
- Logging: structured app logging + audit logging hooks

## Critical Requirements To Embed
This application supports retail banking loan document intake, document checklist derivation, document upload/versioning, missing document identification, validation, triage, assignment, workflow/status tracking, tasks/reminders, AI reminder drafting, AI readiness summaries, reporting, closure, waivers, audit, and RBAC.

Use the Rajesh Kumar case as seeded demo data and acceptance scenario:
- Applicant: Rajesh Kumar
- Loan Product: Home Loan
- Requested Amount: ₹50,00,000
- Employment Type: SALARIED
- Initially received docs: KYC and Salary Slips
- Missing docs: Bank Statements and Address Proof
- Final target state: Ready for Review after missing docs are uploaded and validated

## Prior Artifact Alignment
Implement code structure aligned to these named modules from the SSD:
- `application-intake`
- `checklist-and-document-registration`
- `validation-triage-and-assignment`
- `workflow-tasks-and-status-tracking`
- `ai-assisted-communications-and-readiness`
- `reporting-closure-and-governance`

Preserve traceability comments/docstrings so future work can map:
- Requirements: `REQ-001` to `REQ-016`
- Stories: `US-001` to `US-016`
- Business Rules: `BR-001` to `BR-025`

## Required Config
At the very top of the generated application config/source, include explicit placeholders:
- `LITELLM_API_KEY = os.getenv("LITELLM_API_KEY", "REPLACE_ME")`
- `LITELLM_MODEL = os.getenv("LITELLM_MODEL", "gpt-4o-mini")`

Also include:
- `DATABASE_URL` defaulting to SQLite
- `APP_SECRET`
- `FILE_STORAGE_PATH`

## Required Project Structure
Generate a clean, implementation-ready structure like:

- `app/main.py`
- `app/config.py`
- `app/db.py`
- `app/models/`
- `app/schemas/`
- `app/services/`
- `app/api/`
- `app/core/`
- `app/templates/`
- `app/static/`
- `app/uploads/`
- `tests/`
- `seed_data.py`
- `requirements.txt`
- `README.md`

Within backend modules include placeholders/stubs for:
- application service
- checklist/rules service
- document registry service
- validation service
- workflow/status service
- assignment service
- task/reminder service
- reporting service
- AI assist service
- auth/RBAC service
- audit/traceability service

## Deliverables
Produce complete code for:
1. `requirements.txt`
2. `README.md`
3. `app/config.py`
4. `app/db.py`
5. `app/main.py`
6. `app/core/logging.py`
7. `app/core/security.py`
8. `app/core/auth.py`
9. `app/core/audit.py`
10. `app/services/ai_client.py`
11. package `__init__.py` files
12. base API router structure under `app/api/`
13. startup DB initialization
14. local upload directory bootstrap
15. health endpoint and basic index endpoint
16. seed script skeleton

## API Foundation Requirements
Create FastAPI router placeholders for these endpoint groups from the API spec:
- `/api/v1/applications`
- `/api/v1/documents`
- `/api/v1/ai`
- `/api/v1/reports`

Add stub routers/files for:
- applications
- checklist
- documents
- validations
- assignments
- statuses
- tasks
- reminders
- ai
- reports
- closure

## Auth/RBAC Foundation
Implement a simple demo auth model with seeded users and roles:
Roles:
- `LoanOfficer`
- `OperationsUser`
- `RelationshipManager`
- `Reviewer`
- `Supervisor`
- `Admin`

Seed sample users:
- Asha / Loan Officer
- Vikram / Operations User
- Neha / Relationship Manager
- Arun / Reviewer
- Admin User

Provide dependency helpers like:
- `get_current_user`
- `require_roles(...)`

Use request headers or a simple bearer token map for demo access, but structure code so JWT/session can replace later.

## Audit Foundation
Create an audit logging utility interface that can later persist immutable events for:
- create
- update
- validate
- assign
- reminder generation
- AI output generation
- AI output approval
- status transition
- waiver
- closure

For now, wire structured logging and a DB-ready service interface.

## LiteLLM Integration Foundation
Implement `app/services/ai_client.py` with:
- a wrapper around LiteLLM
- safe fallback mock mode when API key is absent or placeholder
- methods:
  - `generate_reminder_draft(prompt: str) -> dict`
  - `generate_readiness_summary(prompt: str) -> dict`

The wrapper must log:
- model id
- timestamp
- prompt purpose
- no unnecessary PII in logs

## Logging and Error Handling
Implement:
- consistent JSON-style logging where practical
- global exception handlers for validation and generic server errors
- standard response helpers for success/error envelopes matching API spec shape:
```json
{
  "data": {},
  "meta": {
    "correlationId": "...",
    "timestamp": "..."
  }
}
```
and
```json
{
  "error": {
    "code": "...",
    "message": "...",
    "details": []
  },
  "meta": {
    "correlationId": "...",
    "timestamp": "..."
  }
}
```

## Health/Smoke Endpoints
Implement:
- `GET /health`
- `GET /`
- `GET /api/v1/ping`

## Seed Data Skeleton
Prepare `seed_data.py` to later insert:
- branches
- loan products
- document types
- checklist rules
- users
- roles
- Rajesh Kumar sample application scenario

If DB models are not fully defined yet, still scaffold the script with TODO sections and clear signatures.

## Code Quality
- Use type hints everywhere
- Organize imports cleanly
- Production-style comments/docstrings
- No pseudocode
- Code should run after `pip install -r requirements.txt`
- Use SQLite and SQLAlchemy session management properly
- Keep structure extendable for later prompts

## Output Format
Return the full file contents for all created files, with clear file path headings before each file.

Do not skip any required file. Do not summarize. Generate real code.
```

### PROMPT-02: Core Domain Models & Database
```text
Extend the FastAPI project for the **AI-Assisted Retail Banking Loan Document Validation & Processing Tracker** by implementing the complete core SQLAlchemy data model, SQLite persistence, constraints, seed data, and DB-oriented traceability aligned to the prior requirements, SSD, API spec, and database design.

## Non-Negotiable Technical Constraints
- Use **SQLAlchemy + SQLite**
- Keep code compatible with the project structure from Prompt-01
- Continue using FastAPI/Pydantic
- Include `LITELLM_API_KEY = os.getenv("LITELLM_API_KEY", "REPLACE_ME")` and `LITELLM_MODEL = os.getenv("LITELLM_MODEL", "gpt-4o-mini")` in config if not already present
- Preserve clean modular structure under `app/models`, `app/schemas`, `app/services`

## Scope
Implement the logical + physical database layer for these concrete entities from the prior database specification, with normalized relationships, foreign keys, indexes, enums or constrained strings, and timestamps.

### Required Entities
1. `Applicant`
2. `LoanProduct`
3. `Branch`
4. `User`
5. `Role`
6. `UserRoleAssignment`
7. `LoanApplication`
8. `DocumentType`
9. `ApplicationChecklistRule`
10. `ApplicationChecklistItem`
11. `DocumentSubmission`
12. `DocumentFileVersion`
13. `DocumentValidation`
14. `ValidationRuleResult`
15. `ApplicationAssignmentHistory`
16. `ApplicationStatusHistory`
17. `StatusTransitionRule`
18. `FollowUpTask`
19. `CustomerReminder`
20. `WaiverException`
21. `AIOutputLog`
22. `AuditEvent`

If any names differ from your conventions, preserve these exact business names in comments/docstrings and use close code names consistently.

## Business Semantics To Encode
Use the prior artifacts as source of truth. Important behavior-driving fields include:

### LoanApplication fields
- `application_id`
- `application_ref_no` unique
- `applicant_id`
- `loan_product_id`
- `employment_type_code`
- `applicant_profile_code`
- `branch_id`
- `requested_amount`
- `currency_code`
- `intake_date`
- `current_status_code`
- `current_owner_user_id`
- `current_rm_user_id`
- `completeness_percent`
- `pending_document_count`
- `ready_for_review_flag`
- `closure_outcome_code`
- `closure_reason`
- `closure_date`
- `created_by_user_id`
- timestamps

### Document checklist and docs
- `ApplicationChecklistRule` derives requirements from product + employment type + applicant profile
- `ApplicationChecklistItem` stores snapshot per application
- `DocumentSubmission` stores registration event
- `DocumentFileVersion` stores uploaded file versions without overwrite
- `DocumentValidation` stores validation decisions
- `ValidationRuleResult` stores criterion-level outcomes

### Assignment / status / tasks / reminders / AI / audit
- immutable-style history tables
- current owner fields on `LoanApplication`
- status history with AI output reference
- tasks for missing/invalid docs
- reminder records
- AI output logs with prompt purpose, model id, approval status
- audit events with traceability refs

## Enumerations / Controlled Codes
Define constrained values for key code fields, either via SQLAlchemy Enum or checked strings:
- application status:
  - `Draft`
  - `DocumentsPending`
  - `UnderValidation`
  - `AwaitingCustomerResponse`
  - `ReadyForReview`
  - `SentForReview`
  - `Closed`
  - `Cancelled`
- validation status:
  - `Valid`
  - `Invalid`
  - `PendingReview`
  - `ReSubmissionRequired`
- checklist requirement status:
  - `Pending`
  - `Received`
  - `Valid`
  - `Invalid`
  - `Waived`
  - `NotRequired`
  - `Partial`
  - `PendingReview`
  - `Missing`
- task status:
  - `Open`
  - `InProgress`
  - `Resolved`
  - `Closed`
  - `Overdue`
- task type:
  - `MissingDocument`
  - `InvalidDocument`
  - `ValidationPending`
  - `ReminderFollowUp`
- priority:
  - `High`
  - `Medium`
  - `Low`
- assignment role context:
  - `PrimaryOwner`
  - `RelationshipManager`
  - `Reviewer`
- AI output type:
  - `ReminderDraft`
  - `ReadinessSummary`
- AI approval status:
  - `PendingUserReview`
  - `Approved`
  - `Rejected`
- closure outcomes:
  - `ReadyForReview`
  - `CancelledByCustomer`
  - `RejectedAtPreScreen`
  - `IncompleteClosed`

## Constraints To Enforce
Encode as much as SQLite/SQLAlchemy practically allows:
- unique `application_ref_no`
- unique role codes
- unique branch codes
- unique product codes
- unique document type codes
- file version uniqueness per submission (`document_submission_id`, `version_no`)
- one current assignment flag per role/application where practical
- one latest validation flag per submission where practical
- numeric requested amount > 0
- product min/max amount consistency
- mandatory remarks for non-valid document validation outcomes (enforce in service layer and schema comments if DB check is too rigid)
- reassignment reason required when reassignment flag true (service-level if needed)
- closure reason/date required when closure outcome present
- no overwrite semantics for document files

## Relationships
Model complete SQLAlchemy relationships, including:
- Applicant -> LoanApplication
- LoanProduct -> LoanApplication
- Branch -> LoanApplication and User
- User -> many authored records
- User <-> Role via UserRoleAssignment
- LoanApplication -> checklist items, submissions, assignments, status history, tasks, reminders, waivers, AI outputs, audit events
- ApplicationChecklistItem -> document submissions, tasks, waivers
- DocumentSubmission -> file versions, validations
- DocumentValidation -> validation rule results
- ApplicationStatusHistory -> AIOutputLog optional FK
- FollowUpTask -> CustomerReminder optional FK linkage
- AIOutputLog -> approvals metadata and originating application

## Required Files
Generate/replace complete code for:
- `app/models/base.py`
- `app/models/__init__.py`
- individual model files or a well-organized grouped model module set
- `app/schemas/common.py`
- `app/schemas/reference.py`
- `app/schemas/application.py`
- `app/schemas/document.py`
- `app/schemas/workflow.py`
- `app/schemas/ai.py`
- `app/schemas/reporting.py`
- `app/services/reference_data_service.py`
- `seed_data.py`

If needed, also update:
- `app/db.py`
- `app/config.py`

## Pydantic Schemas
Create implementation-ready schemas for:
- create/read models for core reference entities
- application create/read/detail
- checklist item read
- document registration request/response
- document validation request/response
- assignment request/response
- status transition request/response
- AI output read/approval
- closure request/response
- report summary rows

Use field aliases/camelCase where useful for API compatibility.

## Seed Data Requirements
Seed the following realistic demo/reference data:
### Branches
- Mumbai Main Branch
- Pune Central Branch

### Loan Products
- Home Loan
- Personal Loan

### Roles
- LoanOfficer
- OperationsUser
- RelationshipManager
- Reviewer
- Supervisor
- Admin

### Users
- Asha (Loan Officer)
- Vikram (Operations User)
- Neha (Relationship Manager)
- Arun (Reviewer)
- Admin User

### Document Types
At minimum:
- KYC
- SalarySlips
- BankStatements
- AddressProof
- IncomeProof

Include:
- allowed file formats
- max file size
- recency requirements where applicable
- multiple file flags

### Checklist Rules
For `Home Loan + SALARIED + INDIVIDUAL`, derive mandatory docs:
- KYC
- Salary Slips
- Bank Statements
- Address Proof

### Status Transition Rules
Include transitions consistent with workflow:
- Draft -> DocumentsPending
- DocumentsPending -> UnderValidation
- UnderValidation -> AwaitingCustomerResponse
- UnderValidation -> ReadyForReview
- ReadyForReview -> SentForReview
- SentForReview -> Closed
- DocumentsPending -> Cancelled
- AwaitingCustomerResponse -> UnderValidation
- AwaitingCustomerResponse -> Cancelled

### Demo Application Scenario
Seed Rajesh Kumar application with:
- Home Loan
- amount 5000000 INR
- SALARIED
- INDIVIDUAL
- KYC and Salary Slips already submitted
- Bank Statements and Address Proof still pending
- completeness reflecting partial progress
- status = `DocumentsPending`

Also seed:
- checklist items derived for that app
- initial document submissions and file versions
- pending tasks for missing docs
- assignment to Neha as RM and/or a primary owner as appropriate
- initial audit events

## Traceability Hooks
Include fields and comments to support mapping across:
- requirement IDs
- story IDs
- business rule IDs
- API endpoints
- code module ownership
- test references

At minimum, add optional fields on `AuditEvent` and/or `AIOutputLog` such as:
- `trace_requirement_ids`
- `trace_story_ids`
- `trace_rule_ids`
- `trace_api_path`
- `trace_code_module`
- `trace_test_case_ids`

SQLite can store these as strings/JSON text.

## Nice-to-Have But Strongly Preferred
- helper methods or mixins for timestamp columns
- naming conventions for constraints
- indexes on application status, owner, branch, pending count, created_at
- indexes on tasks due_date/status
- indexes on AI output type/status
- indexes on audit event timestamps/entity refs

## Output Expectations
Return complete code for all required files with file path headers.
Also include:
1. a Mermaid ER diagram based on the implemented entities
2. a compact data dictionary table for each entity with column, type, key, nullability, and purpose
3. sample SQL/ORM query snippets for:
   - list triage queue
   - derive checklist for Rajesh Kumar
   - find missing documents
   - get latest validation status
   - fetch AI outputs pending approval

Do not give partials. Generate complete implementation-ready code and documentation.
```

### PROMPT-03: Main API Endpoints & Business Logic
```text
Implement the main REST API endpoints and business logic for the **AI-Assisted Retail Banking Loan Document Validation & Processing Tracker** using the existing FastAPI + SQLAlchemy + SQLite project.

This prompt must produce working backend features for:
- intake
- checklist derivation
- document registration/classification
- missing document identification
- validation
- triage queue
- assignment
- status tracking
- tasks/reminders
- AI communication drafting
- AI readiness summary
- AI approval
- reporting
- closure

## Absolute Technical Requirements
- Use **FastAPI**
- Use **SQLAlchemy + SQLite**
- Use existing seeded entities and DB models from prior prompt
- Include/retain `LITELLM_API_KEY = os.getenv("LITELLM_API_KEY", "REPLACE_ME")` and `LITELLM_MODEL = os.getenv("LITELLM_MODEL", "gpt-4o-mini")`
- Implement business services cleanly in `app/services`
- Implement routers in `app/api`
- Use Pydantic schemas
- All mutating endpoints must create audit events
- All AI-generated outputs must require human approval before workflow-impacting action
- Do not overwrite document versions; create new `DocumentFileVersion` rows

## Core Use Case To Fully Support
Rajesh Kumar applies for a Home Loan of ₹50 Lakhs.
During intake, only KYC and salary slips are received.
Bank statements and address proof are pending.
The loan officer tracks missing documents, sends reminders, validates submissions, and marks the application as Ready for Review only after all mandatory docs are valid or waived and an AI readiness summary is human reviewed.

## Endpoints To Implement
Implement these API spec aligned endpoints with full request/response handling, validation, and service logic.

### Application Intake and Retrieval
1. `POST /api/v1/applications`
2. `GET /api/v1/applications/{applicationId}`
3. `GET /api/v1/applications`

### Checklist
4. `POST /api/v1/applications/{applicationId}/checklist/derive`
5. `GET /api/v1/applications/{applicationId}/checklist`

### Document Registration / Classification
6. `POST /api/v1/applications/{applicationId}/documents`
7. `POST /api/v1/applications/{applicationId}/documents/classify`

### Validation
8. `POST /api/v1/documents/{documentSubmissionId}/validations`

### Tasks / Assignments / Status
9. `GET /api/v1/applications/{applicationId}/tasks`
10. `POST /api/v1/applications/{applicationId}/assignments`
11. `GET /api/v1/applications/{applicationId}/assignments`
12. `POST /api/v1/applications/{applicationId}/status-transitions`
13. `GET /api/v1/applications/{applicationId}/status-history`

### AI
14. `POST /api/v1/ai/applications/{applicationId}/reminder-drafts`
15. `POST /api/v1/ai/applications/{applicationId}/readiness-summaries`
16. `POST /api/v1/ai/outputs/{aiOutputId}/approvals`

### Reporting / Readiness / Closure
17. `GET /api/v1/reports/applications`
18. `GET /api/v1/reports/applications/{applicationId}/readiness`
19. `POST /api/v1/applications/{applicationId}/closure`

## Business Rules To Enforce
Implement and explicitly encode these:
- `BR-001`: unique application reference number generated on create
- `BR-002`: derive checklist from configurable rules using loan product + employment type + applicant profile
- `BR-003`: document registration captures metadata including doc type, file name, source, received date, uploader, version, validation status
- `BR-004`: completeness recalculated on upload, validation, waiver, expiry, checklist refresh
- `BR-005`: validation statuses limited to Valid, Invalid, PendingReview, ReSubmissionRequired; remarks required for non-valid
- `BR-006`: triage prioritization considers pending count, age, SLA urgency
- `BR-007`: assignment/reassignment stores history; reassignment reason mandatory
- `BR-008`: status transitions only through allowed configured rules
- `BR-009`: missing/invalid/expired/resubmission docs create or update follow-up tasks
- `BR-010`: reminder draft summarizes pending docs and due dates; user review required before send
- `BR-011`: readiness summary cannot directly change status; human review/approval required
- `BR-012`: reports support filtering and mask sensitive data where reasonable
- `BR-013`: Ready for Review only when all mandatory docs are satisfied by valid doc or active waiver and required validations are complete
- `BR-014`: waivers count only if authorized/active
- `BR-015`: create/update/validate/assign/reminder/AI/status/closure actions audit logged
- `BR-016`: RBAC enforced
- `BR-017`: minimize PII in AI prompt payloads
- `BR-018`: file uploads create new versioned records, never overwrite
- `BR-019`: reject unsupported formats / oversized files / missing metadata
- `BR-020`: closure outcomes restricted and require reason/date
- `BR-022`: completeness at application and checklist item level
- `BR-023`: expired documents not satisfied unless waived
- `BR-024`: reminders traceable to application context
- `BR-025`: assignment/reminder/AI approval/closure attributable to authenticated users

## Service Layer To Implement
Create or complete these service modules:
- `application_service.py`
- `checklist_service.py`
- `document_service.py`
- `validation_service.py`
- `assignment_service.py`
- `workflow_service.py`
- `task_service.py`
- `reminder_service.py`
- `reporting_service.py`
- `ai_assist_service.py`
- `audit_service.py`

## Key Functional Details

### 1. Create Application
Accept request fields aligned to API spec:
```json
{
  "branchId": 101,
  "loanProductId": 1,
  "requestedAmount": 5000000,
  "currencyCode": "INR",
  "employmentTypeCode": "SALARIED",
  "applicantProfileCode": "INDIVIDUAL",
  "intakeDate": "2026-07-03",
  "applicant": {
    "fullName": "Rajesh Kumar",
    "mobileNumber": "9876543210",
    "emailAddress": "rajesh.kumar@email.com",
    "customerIdentifier": "CIF102938",
    "dateOfBirth": "1988-08-12",
    "residentialAddressLine1": "Flat 12, Green Residency",
    "residentialAddressLine2": "Andheri East",
    "city": "Mumbai",
    "state": "Maharashtra",
    "postalCode": "400069",
    "countryCode": "IN"
  }
}
```
Generate `applicationRefNo`, set status `Draft`, persist applicant and application, audit event.

### 2. Derive Checklist
Use `ApplicationChecklistRule` to create/update `ApplicationChecklistItem` rows.
For Home Loan + SALARIED + INDIVIDUAL, required docs include:
- KYC
- Salary Slips
- Bank Statements
- Address Proof

Do not duplicate checklist rows on repeated derive; update intelligently.

### 3. Register Documents
Accept metadata and optional file metadata array.
Store:
- document type
- source
- received date
- uploader
- version
- initial validation status
- file metadata
Reject unsupported formats and oversize files.
Create new `DocumentSubmission` and `DocumentFileVersion`.
Update relevant checklist item counts/status.
Recalculate completeness.
Create/update follow-up tasks.

### 4. Document Classification
Implement lightweight rule/manual classification endpoint.
If document type is provided, confirm mapping.
If omitted, infer from file name heuristics.
Return confidence and classification method.

### 5. Missing Document Identification
At checklist retrieval and after every relevant mutation, identify:
- Missing
- Pending
- Received but not yet valid
- Invalid
- PendingReview
- ReSubmissionRequired
- Waived
- Expired

Update `LoanApplication.completeness_percent` and `pending_document_count`.

### 6. Validation
Record validation against latest version or specified version.
Statuses allowed:
- Valid
- Invalid
- PendingReview
- ReSubmissionRequired

Require remarks unless status = Valid.
Store criterion-level rule results:
- legibility
- recency
- applicant name match
- mandatory fields
- format

Mark latest validation flags correctly.
Update checklist item operational status and tasks.

### 7. Triage Queue
`GET /api/v1/applications` must support filters:
- product
- branch
- owner
- status
- age
- completeness
- pendingDocs
- SLA risk
- search by applicant/ref no

Return columns suitable for wireframe:
- applicationRefNo
- applicantName
- product
- branch
- owner
- ageDays
- status
- pendingDocumentCount
- completenessPercent
- slaRisk
- priorityRank

Implement a simple configurable prioritization formula.

### 8. Assignment
Support assigning:
- primary owner
- optional relationship manager

Store `ApplicationAssignmentHistory`.
Require reassignment reason if changing an existing owner/RM.
Update current owner fields on `LoanApplication`.

### 9. Status Transitions
Validate against `StatusTransitionRule`.
Record `ApplicationStatusHistory`.
Block invalid transitions and unmet gating conditions.
Examples:
- cannot mark `ReadyForReview` unless all mandatory docs satisfied and validations complete
- if AI readiness summary is expected, require approved AI output reference before closure to ready state if your model supports it

### 10. Tasks
Auto-create/update `FollowUpTask` rows for:
- missing docs
- invalid docs
- pending validation
- resubmission needed

Resolve tasks automatically when issue is fixed or waived.

### 11. AI Reminder Draft
Use LiteLLM wrapper with fallback mock mode.
Prompt must minimize PII.
Include:
- application ref
- loan product
- pending document names
- due date
- professional banking tone
- submission guidance
Do not include full unnecessary address or DOB in prompt.
Store output in `AIOutputLog` with type `ReminderDraft`, status `PendingUserReview`.

### 12. AI Readiness Summary
Generate concise summary covering:
- completeness
- validation outcomes
- waivers
- risks
- pending items
- recommendation

Store output as `AIOutputLog` type `ReadinessSummary`, status `PendingUserReview`.
This output must not itself change application status.

### 13. AI Approval
Approve/reject AI output.
Persist reviewer identity, timestamp, comments.
Only approved readiness summaries may be referenced for readiness closure if your closure logic requires it.

### 14. Reporting
Implement:
- aggregated and detailed applications report
- readiness report for single application

Support filters:
- date range
- branch
- product
- status
- owner
- completeness state

Single application readiness report should include:
- checklist resolution
- validation outcomes
- waivers
- AI summary references
- final recommendation context

### 15. Closure
Implement closure outcomes:
- `ReadyForReview`
- `CancelledByCustomer`
- `RejectedAtPreScreen`
- `IncompleteClosed`

Require reason and closure date.
When closure outcome is `ReadyForReview`, enforce all readiness gating rules.
Update current status appropriately and audit everything.

## RBAC
Enforce roles roughly per API spec:
- create application: LoanOfficer, Supervisor, Admin
- triage list: OperationsUser, Supervisor, Admin
- assignments: OperationsUser, Supervisor, Admin
- validation: OperationsUser, Reviewer, Supervisor, Admin
- reminder draft: RelationshipManager, LoanOfficer, OperationsUser, Supervisor, Admin
- readiness summary: Reviewer, OperationsUser, Supervisor, Admin
- closure: Reviewer, OperationsUser, Supervisor, Admin

## Response Format
Use the common success/error envelope from the API spec.

## Testing Requirement
Also generate pytest test files covering:
- positive flow for Rajesh Kumar
- invalid amount
- duplicate/invalid status transition
- invalid document upload format
- missing remarks for invalid validation
- reassignment without reason
- ready for review blocked when docs missing
- AI output approval required before readiness-based closure path if enforced
- role-based access denial
- completeness recalculation after validation

## Required Files To Output
Return full code for all changed/new files, including at minimum:
- all router files under `app/api/`
- all service files under `app/services/`
- any updated schemas
- any helper utilities
- tests under `tests/`

## Implementation Notes
- Keep code executable
- Prefer straightforward hackathon-ready logic over over-engineering
- Use transaction-safe commits/rollbacks
- Include comments citing relevant requirement/story/rule IDs near major logic blocks
- Ensure SQLite-compatible behavior
- If file upload binary transport is too much for one pass, support metadata-driven registration now but structure endpoint to accept multipart later

Output complete code only, with file path headings. No summaries.
```

### PROMPT-04: Frontend (Single File HTML UI)
```text
Build the frontend for the **AI-Assisted Retail Banking Loan Document Validation & Processing Tracker** as a **single-file HTML UI** that works with the FastAPI backend implemented in previous prompts.

## Hard Requirements
- Deliver a single self-contained frontend file, e.g. `app/templates/index.html` or `app/static/index.html`
- Plain HTML + CSS + vanilla JavaScript only
- It must call real backend endpoints from the API spec
- It must implement the wireframe-aligned screens in one-page app style with sections/tabs/panels
- Must be production-quality for hackathon judging: polished layout, clear tables/forms, validation messaging, role switching for demo, traceability labels, audit visibility hints
- Keep `LITELLM_API_KEY = os.getenv("LITELLM_API_KEY", "REPLACE_ME")` placeholder in backend config untouched; frontend should expose AI actions but not secrets
- Use the persisted **SQLite + SQLAlchemy** backend APIs only

## Screen Coverage Required
Implement these wireframe-aligned sections:
1. Intake
2. Triage Queue
3. Application Detail / Checklist
4. Assignment
5. Status Tracking / Timeline
6. Document Registration + Validation
7. Communication Drafting
8. Readiness Summary
9. Reporting
10. Closure

You may implement this as tabs across the top or a left navigation rail with dynamic content panels.

## UX Theme
Back-office banking workbench:
- professional banking visual tone
- responsive desktop-first layout
- summary KPI cards
- sticky top bar
- compact forms and data grids
- status chips / badges
- completeness progress bars
- role badge and application reference prominently visible

## Required Demo Roles
Provide an in-UI role switcher for demo purposes matching seeded users:
- Asha / Loan Officer
- Vikram / Operations User
- Neha / Relationship Manager
- Arun / Reviewer
- Admin User

The role switcher should change the Authorization header or demo auth token used by API calls.

## API Endpoints The UI Must Integrate
Use these concrete backend paths:
- `POST /api/v1/applications`
- `GET /api/v1/applications`
- `GET /api/v1/applications/{applicationId}`
- `POST /api/v1/applications/{applicationId}/checklist/derive`
- `GET /api/v1/applications/{applicationId}/checklist`
- `POST /api/v1/applications/{applicationId}/documents`
- `POST /api/v1/applications/{applicationId}/documents/classify`
- `POST /api/v1/documents/{documentSubmissionId}/validations`
- `GET /api/v1/applications/{applicationId}/tasks`
- `POST /api/v1/applications/{applicationId}/assignments`
- `GET /api/v1/applications/{applicationId}/assignments`
- `POST /api/v1/applications/{applicationId}/status-transitions`
- `GET /api/v1/applications/{applicationId}/status-history`
- `POST /api/v1/ai/applications/{applicationId}/reminder-drafts`
- `POST /api/v1/ai/applications/{applicationId}/readiness-summaries`
- `POST /api/v1/ai/outputs/{aiOutputId}/approvals`
- `GET /api/v1/reports/applications`
- `GET /api/v1/reports/applications/{applicationId}/readiness`
- `POST /api/v1/applications/{applicationId}/closure`

## Core Frontend Flows To Support

### 1. Intake View
Implement a form aligned to the wireframe with fields:
- Application Ref No (read-only after save)
- Status
- Intake Date
- Branch
- Loan Product
- Requested Amount
- Currency
- Employment Type
- Applicant Profile
- Full Name
- Mobile Number
- Email Address
- Customer ID / CIF
- DOB
- Address Line 1
- Address Line 2
- City
- State
- Postal Code

Buttons:
- Save Draft
- Save & Derive Checklist
- Submit to Triage
- Reset

Client-side validations:
- required fields
- 10-digit mobile
- 6-digit postal code
- positive amount
- visible validation messages

After create:
- store selected application id
- refresh application detail
- load checklist panel

### 2. Triage Queue
Implement filters:
- product
- branch
- owner
- status
- completeness range
- age
- pending docs
- search by Rajesh/ref no

Show a table with:
- applicationRefNo
- applicantName
- product
- branch
- owner
- ageDays
- status
- pendingDocumentCount
- completenessPercent
- slaRisk
- priorityRank

Include:
- refresh button
- export-to-CSV client-side
- clicking row loads application detail

### 3. Application Detail / Checklist
Show:
- core applicant/application summary
- completeness %
- pending document count
- current owner and RM
- current status
- derived checklist table with:
  - document type
  - mandatory
  - required count
  - received count
  - requirement status
  - notes
- task list preview
- AI insight panel placeholder text if no AI output yet

### 4. Document Registration
Implement a compact form:
- document type
- source
- received date
- file name
- mime type
- file size bytes
- document date
- expiry date
- optional classification method/manual override

Buttons:
- Register Document
- Classify Last Submission

Show registered submissions list with:
- documentSubmissionId
- document type
- file name
- version
- validation status
- received date
- source

If backend supports only metadata upload, mirror that; do not require actual binary upload.

### 5. Validation Panel
Allow validator roles to submit validation for a selected document submission:
- validation status
- remarks
- legibility result
- recency result
- name match result
- mandatory fields result
- format result

Enforce client-side:
- remarks mandatory for Invalid, PendingReview, ReSubmissionRequired

After save:
- refresh checklist
- refresh tasks
- refresh application summary

### 6. Assignment Panel
Implement:
- primary owner dropdown
- relationship manager dropdown
- assignment reason
- reassignment reason

Buttons:
- Assign / Update Ownership
- Refresh Assignment History

Show assignment history table:
- assigned role
- assigned to
- assigned by
- timestamp
- reason
- reassignment flag

### 7. Status Tracking
Implement:
- current status card
- dropdown for target status
- reason field
- transition button
- status history timeline/table

Show blocked transition errors prominently.

### 8. Communication Drafting
Implement reminder drafting panel:
- channel
- preferred language
- due date
- tone
- custom instructions

Button:
- Generate Reminder Draft

Show:
- AI draft text
- model metadata
- approval status
- reviewer comments
- approve/reject controls for AI output

This must map to `ReminderDraft` outputs.

### 9. Readiness Summary
Implement summary panel:
- summary focus
- reviewer instructions
- include-sections checkboxes
- generate button

Show:
- AI readiness summary text
- recommendation
- checklist snapshot
- approval status
- approve/reject controls

This must map to `ReadinessSummary` outputs.

### 10. Reporting
Implement:
- filter bar
- KPI summary cards
- table of report rows
- button to load application readiness report

At minimum show:
- application volume
- average completeness
- overdue tasks
- readiness distribution
- owner workload hints

### 11. Closure
Implement closure panel:
- closure outcome
- closure reason
- closure date
- notes
- optional approved AI summary reference display

Button:
- Submit Closure

When outcome is `ReadyForReview`, show readiness gating checklist in UI:
- all mandatory docs satisfied?
- all validations complete?
- approved readiness summary present? (if backend requires)
- no pending unresolved tasks?

## Wireframe Details To Reflect
Use the provided wireframe concepts:
- intake table for initial docs
- derived required checklist
- triage queue with urgency legend
- assignment and status areas
- communication drafting
- reporting and closure

Do not build a toy UI. Build a polished, functional operations dashboard.

## Required Frontend Structure
Inside the single file, include:
- semantic layout
- CSS variables for theme
- reusable JS API helper with auth header injection
- global app state object
- notification/toast system
- loading indicators
- modal or side drawer for application detail if helpful
- utility functions for:
  - formatting currency INR
  - formatting dates
  - rendering badges
  - rendering completeness progress
  - exporting CSV

## Demo Data Awareness
The UI should highlight the Rajesh Kumar seeded scenario on load if present:
- auto-load applications
- if Rajesh Kumar exists, select it by default
- clearly show missing Bank Statements and Address Proof initially

## Accessibility / Usability
- labels tied to inputs
- keyboard-friendly buttons/forms
- visible error states
- no dependency on external CDNs if avoidable
- keep all code in the one file except backend API calls

## Required Output
Return the full contents of the single HTML file and any tiny backend change needed to serve it from FastAPI, such as:
- `app/templates/index.html`
- optional small `app/main.py` update to return template/static file

If you need to adjust backend root route to serve the HTML file, include that updated file too.

## Implementation Expectations
- Real code only
- No pseudocode
- No placeholders like “TODO build table”
- Include enough CSS/JS for a polished demo
- Must be directly runnable against the backend

Output complete file contents with file path headings only.
```