# Functional Requirements

1. **Loan Application Intake**
   - The system shall allow a Loan Officer to create a retail loan application record capturing applicant details, loan product, requested amount, employment type, contact information, and intake date.
   - The system shall generate a unique application reference number for each loan application at creation.

2. **Document Checklist Classification**
   - The system shall automatically determine the required document checklist for a loan application based on loan type, applicant profile, and employment category.
   - The system shall classify submitted documents into document types such as KYC, salary slips, bank statements, address proof, income proof, and other configurable categories.

3. **Document Upload and Registration**
   - The system shall allow users to register received documents with metadata including document type, file name, received date, source, uploader, version, and validation status.
   - The system shall support upload of one or more files per document type and maintain document version history without overwriting prior submissions.

4. **Missing Document Identification**
   - The system shall compare the required document checklist with the received document register and automatically identify missing, partially received, expired, invalid, or pending-verification documents.
   - The system shall display a real-time completeness indicator at both application level and document category level.

5. **Document Validation**
   - The system shall enable authorized users to validate submitted documents against business rules such as legibility, document recency, applicant name match, mandatory field presence, and acceptable file format.
   - The system shall allow a document to be marked as Valid, Invalid, Pending Review, or Re-Submission Required, with mandatory capture of validation remarks for non-valid outcomes.

6. **Application Triage and Prioritization**
   - The system shall provide a triage queue showing newly created and in-progress applications with filters for product, branch, owner, age, status, and completeness level.
   - The system shall prioritize applications requiring action based on pending document count, aging thresholds, and approaching service-level deadlines.

7. **Ownership Assignment**
   - The system shall allow Operations Users or authorized supervisors to assign or reassign each application to an owner and optionally to a secondary relationship manager.
   - The system shall record assignment history including assigned by, assigned to, assignment timestamp, and reassignment reason.

8. **Status Tracking Workflow**
   - The system shall maintain application statuses including Draft, Documents Pending, Under Validation, Awaiting Customer Response, Ready for Review, Sent for Review, Closed, and Cancelled.
   - The system shall restrict status transitions to approved workflow paths and record all status changes in an audit trail.

9. **Task and Reminder Management**
   - The system shall create actionable follow-up items for missing or invalid documents and associate each item with an owner, due date, and priority.
   - The system shall support manual and scheduled reminders to customers for pending submissions and reminders to internal owners for overdue actions.

10. **AI-Assisted Customer Communication Drafting**
    - The system shall generate AI-assisted reminder drafts for customers summarizing pending documents, submission instructions, and due dates in a professional banking tone for user review before sending.
    - The system shall support AI-powered features via LiteLLM, with the API key declared in a dedicated `LITELLM_API_KEY` placeholder at the top of the generated application source code.

11. **AI-Assisted Readiness Summary**
    - The system shall generate an LLM-assisted summary of application completeness, validation outcomes, risks, pending items, and recommendation on whether the file is Ready for Review.
    - The system shall require a human user to review and explicitly confirm any AI-generated summary before the application status is updated based on that summary.

12. **Reporting and Operational Visibility**
    - The system shall provide reporting views for application volume, completeness percentage, aging, owner workload, overdue items, reminder activity, and readiness distribution.
    - The system shall support filtering and export of reports by date range, branch, product, status, owner, and document completeness state.

13. **Closure and Readiness Update**
    - The system shall allow authorized users to mark an application as Ready for Review only when all mandatory documents are present and all required validations are completed or explicitly waived by authorized personnel.
    - The system shall allow closure outcomes such as Ready for Review, Cancelled by Customer, Rejected at Pre-Screen, or Incomplete-Closed, with mandatory capture of closure reason and closure date.

14. **Exception and Waiver Handling**
    - The system shall allow authorized users to record business-approved document waivers or exceptions with approver identity, reason, scope, and validity period.
    - The system shall include waived documents in completeness logic as conditionally satisfied and clearly display them in summaries and reports.

15. **Audit and Traceability**
    - The system shall maintain end-to-end traceability across application creation, document receipt, validation decisions, ownership changes, reminder generation, AI outputs, status changes, and closure actions.
    - The system shall store references needed for downstream traceability from requirements to stories, specifications, database entities, APIs, code modules, test cases, prompts, and demo evidence.

16. **Role-Based Access and Visibility**
    - The system shall enforce role-based access control so that Loan Officers, Operations Users, Relationship Managers, and Reviewers see only the screens, records, and actions permitted for their role.
    - The system shall restrict sensitive customer data exposure to authorized users and mask non-essential personal data in summary and reporting views where full visibility is not required.

---

## Non-Functional Requirements

- The system shall support up to 500 concurrent active users and return standard screen queries within 3 seconds for 95% of requests under normal operating load.
- The system shall process document status recalculation and completeness refresh within 5 seconds of document upload, validation, or waiver update.
- The system shall secure all application access via authenticated sessions and role-based authorization, with encryption for data in transit and at rest.
- The system shall maintain an immutable audit trail for all create, update, validate, assign, reminder, AI-generation, and closure events.
- The system shall achieve 99.5% monthly availability excluding planned maintenance windows.
- The system shall support usability standards appropriate for back-office banking users, including consistent navigation, searchable lists, and low-click completion of core tasks.
- The system shall be maintainable through modular services for intake, document management, workflow, reminders, AI assist, reporting, and audit logging.
- The system shall store operational data in an RDBMS with referential integrity, normalized core entities, and recoverable backup/restore procedures.
- The system shall log AI prompt inputs, model identifiers, timestamps, and user approvals while excluding unnecessary sensitive data from prompt payloads.
- The system shall support configurable business rules, document checklists, reminder templates, and status workflows without requiring source-code changes for every minor policy adjustment.

---

## Personas

### 1. Loan Officer
- **Role:** Frontline retail banking user responsible for creating applications and collecting customer documents.
- **Goals:**
  - Create loan applications quickly and accurately.
  - Track received versus pending documents.
  - Move complete applications to review without delay.
- **Pain Points:**
  - Manual checklist tracking in spreadsheets or email.
  - Difficulty knowing what is still missing.
  - Repeated customer follow-ups without a standard format.
- **Success Criteria:**
  - Application created in a few minutes.
  - Missing documents automatically flagged.
  - Clear readiness status visible at all times.

### 2. Operations User
- **Role:** Back-office operations coordinator managing queue triage, assignments, and process compliance.
- **Goals:**
  - Assign applications to the correct owners.
  - Balance workload and monitor aging.
  - Ensure process adherence before review.
- **Pain Points:**
  - No centralized queue view.
  - Reassignments happen outside the system.
  - Incomplete audit history for ownership and status changes.
- **Success Criteria:**
  - Queue sorted by urgency and completeness.
  - Assignment and reassignment fully tracked.
  - Overdue cases visible with actionable alerts.

### 3. Relationship Manager
- **Role:** Customer-facing bank representative responsible for follow-up and communication.
- **Goals:**
  - Send clear and timely reminders to customers.
  - Improve turnaround for missing documents.
  - Maintain professional communication quality.
- **Pain Points:**
  - Drafting reminders manually each time.
  - Inconsistent language across customers and branches.
  - Difficulty seeing latest pending documents before calling a customer.
- **Success Criteria:**
  - AI drafts reminders in seconds.
  - Reminders reflect current pending items accurately.
  - Customer submissions improve after standardized outreach.

### 4. Reviewer
- **Role:** Credit or pre-review user deciding whether an application is ready to enter formal loan review.
- **Goals:**
  - Receive only complete and validated cases.
  - Understand open risks and document sufficiency quickly.
  - Reduce review delays caused by incomplete files.
- **Pain Points:**
  - Time wasted reopening incomplete applications.
  - No concise pre-review summary.
  - Missing context on waivers, invalid documents, or recent resubmissions.
- **Success Criteria:**
  - AI-assisted readiness summary available.
  - Clear indication of complete, waived, and pending items.
  - Fewer applications returned for missing documentation.

---

## User Journeys

### 1. Loan Officer Journey: Intake to Readiness
1. Loan Officer logs into the system and selects **Create New Application**.
2. The officer enters applicant details for Rajesh Kumar, selects **Home Loan**, and records requested amount of **₹50,00,000**.
3. The system generates an application reference number and derives the required checklist for a salaried home-loan applicant.
4. The officer uploads received documents: KYC and salary slips.
5. The system classifies the uploaded files, marks those document types as received, and identifies bank statements and address proof as pending.
6. The application status moves from **Draft** to **Documents Pending**.
7. The officer reviews the completeness indicator and confirms the case should enter triage.
8. After missing documents are received later, the officer uploads additional files.
9. The officer or validator reviews each document, marks them valid, and resolves any exceptions.
10. The system recalculates completeness and shows all mandatory documents satisfied.
11. The officer requests an AI-generated readiness summary.
12. After reviewing the summary, the officer marks the application **Ready for Review**.

### 2. Operations User Journey: Triage to Assignment and Monitoring
1. Operations User opens the **Triage Queue** and filters for new Home Loan applications.
2. The system displays Rajesh Kumar’s application with pending document count, age, branch, and completeness percentage.
3. The user opens the application details and reviews document checklist status.
4. Based on branch and workload, the user assigns the application to a Relationship Manager and a primary internal owner.
5. The system stores assignment history and updates the owner dashboard.
6. The application appears in the **Status Tracker** with owner, pending items, due dates, and SLA aging.
7. The user monitors applications that are overdue or have had no recent customer response.
8. If ownership changes are needed, the user reassigns the case with a mandatory reason.
9. Once all documents are validated, the user confirms the case has met workflow conditions for readiness.
10. The system reflects the updated operational state in reporting and audit logs.

### 3. Relationship Manager / Reviewer Journey: AI Assist to Closure
1. Relationship Manager opens the assigned application and reviews pending documents.
2. The user launches **Communication Draft** to create a customer reminder.
3. The system sends current pending document details to the LiteLLM integration and generates a reminder draft.
4. The user reviews, edits if needed, and sends the reminder through approved communication channels outside or within integrated messaging scope.
5. The customer submits bank statements and address proof.
6. The Relationship Manager or Loan Officer registers the new documents and routes them for validation.
7. A Reviewer later opens the application and requests an AI-assisted readiness summary.
8. The system generates a concise summary of received documents, validation outcomes, waivers if any, and residual risks.
9. The Reviewer checks the AI output, confirms all mandatory conditions are met, and accepts the recommendation.
10. The application is updated to **Ready for Review** or alternatively closed with another allowed outcome and reason.
11. The system records closure details, timestamps, responsible user, and final audit evidence.

---

## Business Rules

- **BR-001:** Each loan application must have a unique application reference number generated by the system.
- **BR-002:** A required document checklist must be derived from loan product and applicant profile before the application can move beyond Draft.
- **BR-003:** For a Home Loan salaried applicant, KYC, salary slips, bank statements, and address proof shall be treated as mandatory unless waived by an authorized approver.
- **BR-004:** A document marked Invalid or Re-Submission Required shall not count toward completeness.
- **BR-005:** A waived mandatory document may count as conditionally satisfied only if the waiver is approved by an authorized user and recorded with reason and validity.
- **BR-006:** An application may not be marked Ready for Review while any mandatory document is missing, invalid, pending review, or expired unless an approved waiver exists.
- **BR-007:** Assignment or reassignment of an application must capture assigning user, target owner, timestamp, and reason for reassignment when applicable.
- **BR-008:** Every status transition must follow the configured workflow; direct movement from Draft to Ready for Review is prohibited.
- **BR-009:** Customer reminder drafts generated by AI must be reviewed by a human user before dispatch.
- **BR-010:** AI-generated readiness summaries are advisory only and shall not automatically update application readiness without human confirmation.
- **BR-011:** Validation remarks are mandatory whenever a document is marked Invalid, Pending Review, or Re-Submission Required.
- **BR-012:** Closure of an application requires a final outcome, closure date, and closure reason.
- **BR-013:** Only authorized roles may validate documents, approve waivers, reassign ownership, or close applications.
- **BR-014:** All document uploads must retain version history; newer uploads shall not delete historical versions.
- **BR-015:** Completeness percentage shall be recalculated whenever a required checklist item, document status, waiver, or document version changes.

---

## Screen-Level Requirements

### Intake

**Purpose:** Create and initialize a new loan application.

**Fields**
- Application Reference Number (system-generated, read-only after save)
- Applicant Full Name
- Applicant Customer ID or Prospect ID
- Loan Product
- Requested Loan Amount
- Employment Type
- Mobile Number
- Email Address
- Branch
- Relationship Manager
- Intake Date
- Applicant Address
- Notes / Intake Comments

**Actions**
- Save Draft
- Submit Intake
- Cancel
- Create and Upload Initial Documents

**Validations**
- Applicant Full Name, Loan Product, Requested Loan Amount, Employment Type, Mobile Number, Branch, and Intake Date are mandatory.
- Requested Loan Amount must be numeric and greater than zero.
- Mobile Number must follow valid format and length rules.
- Email Address, if entered, must match valid email pattern.
- Loan Product selection must map to a configured document checklist.
- On submit, the system must generate required document checklist items.

**Role Visibility**
- Visible to Loan Officer, Operations User.
- Editable primarily by Loan Officer before triage submission.
- Reviewer access read-only if application already exists.

---

### Triage Queue

**Purpose:** Review new and in-progress applications requiring operational action.

**Fields**
- Application Reference Number
- Applicant Name
- Loan Product
- Branch
- Current Owner
- Secondary Owner / Relationship Manager
- Application Status
- Completeness Percentage
- Missing Document Count
- Overdue Task Count
- Intake Date
- Aging in Days
- SLA Indicator

**Actions**
- Search
- Filter
- Sort
- Open Application
- Assign Owner
- Reassign Owner
- Export Queue

**Validations**
- Only applications in relevant statuses shall appear in triage.
- Aging and SLA values must be system-derived and non-editable.
- Reassignment must require reason entry.
- Queue filters must support combinations without data inconsistency.

**Role Visibility**
- Visible to Operations User and supervisors.
- Loan Officer may see own applications only if configured.
- Reviewer access optional read-only for monitoring.

---

### Assignment

**Purpose:** Assign accountability for document collection and processing.

**Fields**
- Application Reference Number
- Current Owner
- New Primary Owner
- Secondary Owner / Relationship Manager
- Assignment Effective Date
- Assignment Reason
- Reassignment Reason
- Notes

**Actions**
- Assign
- Reassign
- Remove Secondary Owner
- View Assignment History

**Validations**
- New Primary Owner is mandatory for assignment.
- Effective date cannot be before application intake date.
- Reassignment reason is mandatory when changing an existing owner.
- User cannot assign to an inactive user account.
- Assignment action must create an audit entry.

**Role Visibility**
- Editable by Operations User, Supervisor.
- Read-only to Loan Officer, Relationship Manager, Reviewer.

---

### Status Tracker

**Purpose:** View and manage end-to-end document and application progress.

**Fields**
- Application Reference Number
- Applicant Name
- Current Status
- Required Document Checklist
- Received Documents with version details
- Validation Status per document
- Missing / Invalid / Waived indicators
- Owner and due dates
- Pending Tasks
- Reminder History
- Last Action Timestamp
- Completeness Percentage
- AI Summary Availability flag

**Actions**
- Upload Document
- Validate Document
- Mark for Re-Submission
- Add Waiver Request
- Update Task Due Date
- Trigger Reminder
- Request AI Readiness Summary
- Change Status where permitted

**Validations**
- Status changes must comply with workflow rules.
- A document cannot be marked Valid without required metadata and file association.
- Waiver request must capture reason and approver workflow.
- Ready for Review action must verify all mandatory conditions.
- Completeness percentage is system-calculated and non-editable.

**Role Visibility**
- Loan Officer: upload and monitor.
- Operations User: full tracking and workflow control.
- Relationship Manager: pending items and reminders.
- Reviewer: read-only tracking plus readiness decision rights where authorized.

---

### Communication Draft

**Purpose:** Generate and manage customer reminder drafts for pending items.

**Fields**
- Application Reference Number
- Applicant Name
- Customer Contact Details
- Pending Document List
- Suggested Due Date
- Reminder Channel
- AI Draft Content
- Edited Draft Content
- Draft Status
- Generated Timestamp
- Generated By
- Approval / Review Flag

**Actions**
- Generate AI Draft
- Regenerate Draft
- Edit Draft
- Approve Draft
- Send / Mark as Sent
- Save Without Sending

**Validations**
- AI draft generation requires at least one pending or invalid document.
- Human review flag must be set before Send / Mark as Sent.
- Reminder channel must be from approved options.
- Due date must not be earlier than current date.

**Role Visibility**
- Editable by Relationship Manager, Loan Officer.
- Read-only to Operations User and Reviewer unless granted communication privileges.

---

### Reporting

**Purpose:** Provide operational and management visibility.

**Fields**
- Date Range
- Branch
- Product
- Status
- Owner
- Completeness Band
- Aging Band
- Overdue Count
- Volume Metrics
- Ready for Review Count
- Closure Outcome Metrics
- Reminder Activity Metrics
- Export Format

**Actions**
- Run Report
- Save Filter
- Export Report
- Drill into Application List

**Validations**
- Date range is mandatory for report execution.
- Export must respect user authorization scope.
- Metrics must be derived from transactional data, not manual entry.
- Saved filters must be associated with user profile.

**Role Visibility**
- Operations User and supervisors: full reporting.
- Loan Officer and Relationship Manager: limited to own branch or own portfolio if configured.
- Reviewer: access to readiness and closure metrics.

---

### Closure

**Purpose:** Finalize application readiness or non-readiness outcome.

**Fields**
- Application Reference Number
- Current Status
- Closure Outcome
- Closure Reason
- Closure Date
- Ready for Review Flag
- Reviewer Notes
- Final Completeness Snapshot
- Exception / Waiver Summary
- AI Summary Reference
- Closed By

**Actions**
- Mark Ready for Review
- Close as Cancelled
- Close as Rejected at Pre-Screen
- Close as Incomplete-Closed
- Save Closure
- Reopen where permitted

**Validations**
- Closure outcome is mandatory.
- Closure date is mandatory and cannot be in the future.
- Ready for Review requires all mandatory validations passed or approved waivers recorded.
- Reviewer notes are mandatory for rejection or incomplete closure outcomes.
- Reopen action must be permission-controlled and audited.

**Role Visibility**
- Editable by Reviewer and authorized Operations User.
- Loan Officer and Relationship Manager have read-only visibility after closure unless reopen rights are granted.

---

## Assumptions

- The application is intended for internal bank users, not direct customer self-service.
- Customer communication sending may initially be manual or through a simple integrated outbound channel, while draft generation remains in scope.
- The initial release supports retail banking loan-document pre-review processing only, not full credit underwriting.
- Document checklist rules are configurable by administrators or deployment team based on bank policy.
- AI outputs are assistive and require human review before use in workflow decisions or customer communication.
- The initial solution can support a single-country, INR-denominated retail banking use case.
- Uploaded files are stored in an approved document/file repository, while document metadata and workflow data are stored in the relational database.
- Service-level thresholds and reminder frequencies will be configurable during implementation.
- User identity and role information may be integrated with the bank’s existing authentication mechanism or seeded locally for the first release.

---

## Constraints

- Persistence shall be **RDBMS-only** for primary transactional storage; **no JSON-as-primary-store** is permitted.
- Core entities such as applications, documents, checklist items, assignments, validations, reminders, AI outputs, and audit logs must be modeled relationally with referential integrity.
- The solution must remain lightweight and suitable for hackathon delivery while still following production-quality specification standards.
- AI integration shall be implemented through LiteLLM-compatible interfaces only.
- The generated application source code must include a dedicated `LITELLM_API_KEY` placeholder at the top of the codebase or configuration entry point.
- AI prompts must minimize unnecessary personally identifiable information.
- Status workflow and business rule enforcement must occur server-side, not only in the UI.
- The system shall not auto-approve readiness purely from AI output.
- File storage technology may vary, but metadata linkage to applications and document versions must remain relational and auditable.
- Reporting must be sourced from the same transactional RDBMS or approved relational read models derived from it.

---

## Downstream Development Inputs

- **Requirements 1, 2, 3** drive architecture for intake service, checklist rules engine, document registration module, and database entities for application, applicant, document type, document submission, and document version.
- **Requirements 4 and 5** require database support for checklist-item status, validation results, expiry tracking, remarks, and completeness calculation logic exposed through APIs and UI indicators.
- **Requirements 6, 7, and 8** imply workflow services, queue APIs, assignment tables, status-transition controls, SLA calculation components, and audit event capture.
- **Requirements 9 and 10** require reminder/task modules, AI prompt templates, LiteLLM integration wrappers, prompt/response logging, approval flags, and communication draft UI components.
- **Requirement 11** drives AI-summary generation APIs, reviewer confirmation steps, prompt traceability, and test cases for AI-output review and human override.
- **Requirements 12 and 15** require reporting schemas or relational views, operational dashboards, export APIs, and traceability mappings from business events to evidence artifacts.
- **Requirements 13 and 14** drive closure workflow design, waiver approval entities, authorization checks, and closure validation logic in both API and UI layers.
- **Requirement 16** maps to RBAC design, screen entitlements, API authorization middleware, field masking rules, and security test cases.
- **Business Rules BR-003 through BR-006** should be translated into implementation-ready validation specifications, database constraints where feasible, and automated workflow tests for mandatory-document readiness.
- **Screen-Level Requirements** provide direct input to wireframes, form models, front-end component design, and API contract definitions for each page/action.
- **Non-Functional Requirements** inform deployment architecture, indexing strategy, caching decisions for queues/reports, encryption standards, backup strategy, and audit log retention design.
- **Assumptions and Constraints** must be reflected in the solution architecture, especially RDBMS schema design, file metadata handling, AI integration approach, and prohibition on JSON-as-primary-store.
- **Traceability expectations** require explicit IDs across requirement items, user stories, business rules, screen specs, DB tables, API endpoints, code modules, test cases, prompts, and demo scenarios so implementation teams can maintain requirement-to-deliverable lineage.- **Persona and journey definitions** should be converted into user stories, acceptance criteria, seeded demo data, and role-specific usability tests reflecting Loan Officer, Operations User, Relationship Manager, and Reviewer behaviors.
- **AI-related requirements and business rules** require prompt governance artifacts, safe prompt templates, response disclaimers, fallback handling, and explicit reviewer acknowledgment checkpoints before AI-generated outputs influence decisions.
- **Reporting and audit requirements** imply immutable event capture for status changes, assignments, document validations, reminder generation, AI invocations, reviewer confirmations, and closure actions, all keyed to relational entities.
- **Requirement IDs, business rule IDs, and screen identifiers** should be preserved in backlog tooling, source code annotations, API documentation, test case references, and demo scripts to maintain end-to-end traceability for hackathon judging and future delivery.

--- 

## Traceability Matrix

| FR ID | Summary | Primary Personas | Related Business Rules | Primary Screens | Core Data Entities | Indicative API/Module Areas | Test Focus |
|---|---|---|---|---|---|---|---|
| FR-001 | Create and register loan application intake | Loan Officer | BR-001, BR-002 | Intake | Applicant, LoanApplication, LoanProductType | Application Intake API, Applicant Service | Required-field validation, duplicate prevention |
| FR-002 | Determine required document checklist by product | Loan Officer, Operations User | BR-003, BR-004 | Intake, Status Tracker | DocumentType, ApplicationDocumentRequirement | Checklist Rules Engine | Checklist generation accuracy |
| FR-003 | Capture submitted documents and metadata | Loan Officer | BR-005, BR-006 | Intake, Status Tracker | DocumentSubmission, DocumentVersion | Document Registration Module | Upload metadata integrity, versioning |
| FR-004 | Validate completeness and identify missing documents | Loan Officer, Reviewer | BR-003, BR-005, BR-006 | Triage Queue, Status Tracker | ValidationResult, ChecklistItemStatus | Validation Engine | Missing/incomplete classification |
| FR-005 | Track document-level statuses and remarks | Loan Officer, Operations User | BR-005, BR-007 | Status Tracker | ChecklistItemStatus, ValidationResult, ReviewRemark | Status Tracking Module | Status transitions, remarks persistence |
| FR-006 | Assign applications to owners | Operations User | BR-008 | Assignment, Triage Queue | ApplicationAssignment, User | Assignment Service | Authorization, reassignment audit |
| FR-007 | Manage workflow states across processing lifecycle | Loan Officer, Operations User, Reviewer | BR-009, BR-010 | Triage Queue, Status Tracker, Closure | LoanApplicationStatusHistory | Workflow Service | Valid/invalid transitions |
| FR-008 | Surface queue views by readiness and aging | Operations User, Reviewer | BR-010 | Triage Queue, Reporting | LoanApplication, SLAEvent | Queue/Reporting APIs | Filters, SLA calculations |
| FR-009 | Generate reminders for pending documents | Relationship Manager, Loan Officer | BR-011 | Communication Draft, Status Tracker | ReminderTask, CommunicationDraft | Reminder Module | Reminder eligibility, scheduling |
| FR-010 | Draft customer communications using LiteLLM | Relationship Manager | BR-011, BR-012 | Communication Draft | AIPromptLog, AIResponseLog, CommunicationDraft | LiteLLM Wrapper, Prompt Templates | Prompt safety, output review |
| FR-011 | Generate AI completeness summary for reviewers | Reviewer | BR-012, BR-013 | Status Tracker, Closure | AIPromptLog, AIResponseLog, ReviewDecision | AI Summary Service | Human confirmation, no auto-approval |
| FR-012 | Provide operational dashboard and reports | Operations User, Reviewer | BR-014 | Reporting | ReportingView, AuditEvent | Reporting Module | Accuracy, export correctness |
| FR-013 | Record closure outcome and readiness decision | Reviewer, Loan Officer | BR-013, BR-015 | Closure | ClosureRecord, ReviewDecision | Closure Service | Closure preconditions, auditability |
| FR-014 | Support waivers and exception handling | Reviewer | BR-015, BR-016 | Closure, Status Tracker | DocumentWaiver, ApprovalRecord | Waiver Workflow Module | Authorization, rationale capture |
| FR-015 | Enforce role-based access and audit trail | All personas | BR-008, BR-016 | All screens | UserRole, AuditEvent | AuthN/AuthZ Middleware, Audit Logger | Access control, audit completeness |
| FR-016 | Maintain traceability and relational reporting evidence | All personas | BR-014, BR-016 | Reporting, All screens | AuditEvent, TraceReference | Traceability Support Components | Requirement lineage, evidence retrieval |

---

## Requirement-to-Story Mapping

| Requirement ID | Supported User Story Theme |
|---|---|
| FR-001 | As a Loan Officer, I want to create a loan application so that I can track document collection progress. |
| FR-002 | As a Loan Officer, I want the system to identify required documents automatically so that I know what is pending. |
| FR-003 | As a Loan Officer, I want to register received documents so that I can maintain accurate intake records. |
| FR-004 | As a Loan Officer, I want missing and invalid documents flagged automatically so that applications are complete before review. |
| FR-005 | As a Loan Officer, I want to track document validation status so that I know what still needs action. |
| FR-006 | As an Operations User, I want to assign applications to owners so that accountability is maintained. |
| FR-007 | As an Operations User, I want processing statuses governed consistently so that workflow is controlled. |
| FR-008 | As a Reviewer, I want queue visibility into aging and readiness so that I can prioritize review. |
| FR-009 | As a Relationship Manager, I want reminders for missing documents so that customers submit them quickly. |
| FR-010 | As a Relationship Manager, I want AI-generated customer reminders so that communication can be drafted faster. |
| FR-011 | As a Reviewer, I want an AI summary of document completeness so that I can assess readiness efficiently. |
| FR-012 | As an Operations User, I want reports on document and application status so that I can monitor throughput. |
| FR-013 | As a Reviewer, I want to mark an application Ready for Review or Pending Documents so that closure state is explicit. |
| FR-014 | As a Reviewer, I want to record approved waivers so that justified exceptions are traceable. |
| FR-015 | As a system administrator/security stakeholder, I want role-based controls and audit trails so that actions are secure and accountable. |
| FR-016 | As a project team/judge, I want requirement traceability to implementation evidence so that delivery completeness can be verified. |

---

## Acceptance Criteria Summary

### FR-001 Loan Application Intake
- Applicant name, contact details, product type, requested amount, and branch/channel are mandatory.
- Each application receives a unique application reference number.
- Duplicate active applications for the same applicant and loan product within a configurable period are flagged for review.
- Intake action is audit logged with actor and timestamp.

### FR-002 Required Document Checklist
- Required document list is generated based on loan product and configured checklist rules.
- Checklist is visible immediately after intake save.
- Mandatory versus optional documents are clearly indicated.
- Checklist generation is reproducible from relational rules data.

### FR-003 Document Registration
- User can register one or more submitted documents against checklist items.
- Every resubmission creates a new version linked to the same logical requirement.
- Metadata includes received date, source, filename/reference, and uploader.
- Document metadata remains queryable relationally.

### FR-004 Missing/Incomplete Validation
- System marks checklist items as Missing, Received, Under Validation, Valid, Invalid, or Waived according to business rules.
- Completeness percentage updates after each relevant action.
- Missing mandatory documents prevent readiness unless a waiver exists.
- Validation outcomes and reasons are stored with timestamps.

### FR-005 Status and Remarks Tracking
- Users can add structured remarks per document/checklist item.
- Status history is preserved; current status is derivable without losing prior states.
- Invalid documents require a reason code or comment.
- Reviewer-visible remarks are distinguished from internal operational notes if configured.

### FR-006 Assignment
- Authorized users can assign or reassign an application owner.
- Assignment records store previous owner, new owner, timestamp, and reason where required.
- Only authorized roles can modify ownership.
- Unassigned applications are visible in queue filters.

### FR-007 Workflow Control
- Applications progress through configured states such as Draft, In Progress, Pending Documents, Ready for Review, Under Review, Closed.
- Invalid transitions are blocked server-side.
- State changes are audit logged.
- Readiness transition validates mandatory document conditions before completion.

### FR-008 Queue and Aging
- Triage queue supports filtering by status, owner, product, branch, aging, and readiness.
- Aging/SLA metrics are calculated consistently from stored timestamps.
- Queue displays incomplete applications ahead of SLA breach where configured.
- Users see only records permitted by role.

### FR-009 Reminder Management
- Reminder eligibility is based on pending or invalid mandatory documents.
- Users can trigger reminder creation manually, and scheduled reminder logic may be supported if configured.
- Reminder history is linked to the application.
- Closed applications cannot receive new pending-document reminders.

### FR-010 AI Drafted Communication
- Communication draft generation uses LiteLLM integration only.
- Generated application source includes a dedicated `LITELLM_API_KEY` placeholder at the top-level configuration entry point.
- Draft output is editable by the user before sending or copying.
- Prompt and response are logged with minimal necessary applicant context.

### FR-011 AI Readiness Summary
- AI-generated summaries describe received, missing, invalid, waived, and pending validation items.
- Summary is labeled as assistant-generated and requires human review.
- AI output alone cannot mark an application Ready for Review.
- Prompt/response logging supports audit and traceability.

### FR-012 Reporting
- Dashboard includes counts by status, owner, aging bucket, completeness, and product.
- Reports can be filtered by date range and exported.
- Report data aligns with transactional records and audit evidence.
- Metrics refresh within acceptable operational latency.

### FR-013 Closure and Readiness Decision
- Reviewer can record readiness outcome with remarks.
- Ready for Review requires no missing mandatory documents unless waived.
- Closure decision stores actor, timestamp, decision, and rationale.
- Reopened records retain prior closure history.

### FR-014 Waivers and Exceptions
- Waiver creation requires authorized role and mandatory rationale.
- Waivers are tied to specific checklist items.
- Waived items are distinguished from valid submissions in UI and reports.
- Waiver approvals are audit logged and included in summaries.

### FR-015 Security and Audit
- Role-based access controls apply across screens and APIs.
- Sensitive data access and critical actions are audit logged.
- Unauthorized actions return appropriate errors and do not partially commit data.
- Audit logs are searchable by application reference and event type.

### FR-016 Traceability
- Requirement IDs are referenceable in implementation artifacts.
- Business events can be traced to screen actions, DB records, API calls, and tests.
- Demo scenarios can show evidence for intake, validation, assignment, reminder drafting, AI summary, and closure.
- Traceability references are maintained without relying on unstructured JSON as the primary record.

---

## Glossary

| Term | Definition |
|---|---|
| Applicant | The customer applying for a retail banking loan. |
| Application | The loan request record tracked through document collection and readiness processing. |
| Checklist Item | A required or optional document requirement associated with an application. |
| Document Submission | A received artifact registered against a checklist item. |
| Document Version | A versioned instance of a submission for the same checklist item. |
| Validation Result | The recorded outcome of review for a submitted document version or checklist item. |
| Waiver | An authorized exception allowing a checklist requirement to be bypassed with justification. |
| Readiness | The operational determination that an application’s document set is complete enough for review. |
| Reminder | A communication or task prompting follow-up on missing or invalid documents. |
| LiteLLM | The approved abstraction layer/interface through which AI-powered features are invoked. |
| Audit Event | An immutable record of a significant user or system action. |
| Owner | The responsible internal user assigned to progress the application. |

---

## Out of Scope

- Loan underwriting decisioning and credit risk approval logic.
- OCR extraction, automated document fraud detection, or biometric verification.
- Direct customer portal for self-service document upload unless added separately.
- Core banking disbursement processing.
- SMS/email gateway implementation details beyond draft generation and reminder record handling.
- Advanced analytics or machine learning models other than LiteLLM-based drafting and summary assistance.
- Non-relational primary persistence patterns.
- Auto-approval of readiness based solely on AI output.

---

## Suggested Demo Scenario Coverage

1. Create a Home Loan application for Rajesh Kumar requesting ₹50 Lakhs.
2. System generates required checklist including KYC, salary slips, bank statements, and address proof.
3. Register KYC and salary slips as received.
4. Show bank statements and address proof as missing.
5. Assign application to a Loan Officer/owner.
6. Generate AI-assisted reminder draft for pending documents via LiteLLM.
7. Receive and register bank statements; mark address proof still pending.
8. Generate AI completeness summary showing one mandatory item still missing.
9. Register address proof and validate all mandatory documents.
10. Reviewer marks application Ready for Review and records closure/readiness decision.
11. Display audit trail and reporting counts reflecting the completed lifecycle.

---

## Deliverable Quality Checklist

- [ ] 12-18 functional requirements are uniquely identified and implementation-ready.
- [ ] Non-functional requirements cover performance, security, availability, auditability, usability, and maintainability.
- [ ] Personas include goals, pain points, and measurable success criteria.
- [ ] User journeys cover intake through closure, including AI-assisted steps.
- [ ] Business rules are explicit, numbered, and testable.
- [ ] Screen-level requirements define fields, actions, validations, and role visibility.
- [ ] Assumptions and constraints explicitly enforce RDBMS-first persistence and no JSON-as-primary-store.
- [ ] LiteLLM usage and `LITELLM_API_KEY` placeholder requirement are explicitly documented.
- [ ] Traceability hooks connect requirements to stories, screens, data entities, APIs, and tests.
- [ ] Content is specific to retail banking loan document validation and processing tracking.## Functional Requirements

FR-001. The system shall allow authorized users to create a retail loan application capturing at minimum applicant name, loan type, requested loan amount, source channel, application date, and initial intake remarks.

FR-002. The system shall generate a document checklist for each application based on loan type and configured document rules, including mandatory and optional checklist items.

FR-003. The system shall allow users to register receipt of documents against checklist items, including submission date, received channel, document reference, and submitting party.

FR-004. The system shall maintain version history for repeated submissions of the same checklist item and preserve prior document versions and validation outcomes.

FR-005. The system shall allow reviewers or operations users to record validation outcomes for each submitted document version using statuses such as Pending Review, Valid, Invalid, Expired, or Requires Clarification, along with comments and reviewer identity.

FR-006. The system shall automatically derive checklist-level and application-level document completeness status by evaluating mandatory items, validation outcomes, waivers, and missing submissions.

FR-007. The system shall identify and display missing, invalid, expired, waived, and pending-review checklist items for each application.

FR-008. The system shall support assignment and reassignment of an application to an internal owner, while recording assignment history, assigning user, assignee, timestamp, and optional remarks.

FR-009. The system shall provide a triage and status-tracking view that enables users to filter and prioritize applications by loan type, owner, readiness state, aging, missing document count, and last activity date.

FR-010. The system shall generate AI-assisted reminder drafts for outstanding or invalid checklist items, tailored to the application context and pending documents, and present the generated content for human review before use.

FR-011. The system shall generate an AI-assisted readiness or completeness summary for an application that explains which mandatory items are complete, which are pending, and whether the application appears ready for review, with the final decision remaining user-controlled.

FR-012. The system shall support AI-powered features via LiteLLM, with the API key declared in a dedicated `LITELLM_API_KEY` placeholder at the top of the generated application source code.

FR-013. The system shall allow authorized users to record waivers for checklist items with mandatory capture of approver, justification, waiver date, and scope, and the system shall exclude approved waivers from missing-document counts where applicable.

FR-014. The system shall allow a reviewer to mark an application as Ready for Review only when all mandatory checklist items are either validated as acceptable or formally waived in accordance with business rules.

FR-015. The system shall allow users to move an application through operational statuses including Draft, In Progress, Pending Documents, Pending Review, Ready for Review, and Closed, with status transitions validated and audited.

FR-016. The system shall maintain an immutable audit trail of significant user and system actions, including application creation, checklist generation, submission registration, validation updates, assignment changes, waiver actions, AI generation requests, readiness decisions, and closure updates.

## Non-Functional Requirements

- The system should return application detail pages, including checklist and status summary, within 3 seconds for at least 95% of requests under normal operating load.
- The system should support concurrent use by operational teams without loss of data integrity, including safe handling of simultaneous checklist updates and assignment changes.
- The system shall enforce role-based access control so that only authorized users can create, assign, validate, waive, or close applications.
- The system shall protect sensitive applicant and document-tracking data in transit and at rest using organization-approved encryption standards.
- The system shall record audit events in a tamper-evident and append-only manner sufficient for internal compliance review.
- The system should be available during defined business hours with a target monthly availability of 99.5% or higher for the application service excluding planned maintenance.
- The system should provide usable, low-training operational screens with clear labels, visible required fields, and explicit validation messages suitable for back-office users.
- The system shall be maintainable through modular separation of UI, service, persistence, and LiteLLM integration layers to simplify future change.
- The system shall persist operational data in a relational database management system, with normalized schema and enforced keys/constraints for core business entities.
- The system should log AI prompt requests, model responses, and human acceptance or rejection outcomes in a controlled manner without allowing AI output to directly finalize readiness.

## Personas

### Persona 1: Loan Officer

- **Role:** Primary operational user responsible for capturing applications and tracking receipt of customer documents.
- **Goals:**
  - Create applications quickly and accurately.
  - Know which required documents are still missing.
  - Send timely reminders to customers.
  - Progress applications toward review readiness.
- **Pain Points:**
  - Tracking missing documents across multiple applications manually.
  - Inconsistent reminder wording and follow-up timing.
  - Poor visibility into document version history and validation status.
- **Success Criteria:**
  - Can create and triage a new application in under 5 minutes.
  - Can identify missing mandatory items in one screen without manual calculation.
  - Can generate a reminder draft in under 30 seconds.
  - Reduces applications stalled due to unnoticed missing documents.

### Persona 2: Operations User

- **Role:** Back-office coordinator responsible for workload balancing, assignment, and queue monitoring.
- **Goals:**
  - Assign ownership clearly.
  - Monitor aging and bottlenecks.
  - Ensure operational accountability.
- **Pain Points:**
  - Unclear ownership leading to delayed follow-up.
  - Lack of queue-level visibility into pending documents and aging.
  - Difficulty reassigning work during absence or overload.
- **Success Criteria:**
  - Can assign or reassign applications with full audit trace.
  - Can filter queue by owner and aging in seconds.
  - Can identify overdue applications needing intervention.

### Persona 3: Reviewer

- **Role:** User responsible for assessing whether document collection is complete enough for downstream loan review.
- **Goals:**
  - Make consistent readiness decisions.
  - Review validation outcomes and exceptions efficiently.
  - Understand the state of mandatory documents at a glance.
- **Pain Points:**
  - Time spent piecing together checklist status across multiple submissions.
  - Ambiguity around waivers and unresolved invalid items.
  - Risk of marking incomplete files as ready.
- **Success Criteria:**
  - Can review an application’s completeness summary in under 2 minutes.
  - Can verify all mandatory items or waivers before readiness marking.
  - Can close review readiness decisions with documented rationale.

### Persona 4: Relationship Manager

- **Role:** Customer-facing user coordinating with applicants to obtain pending documents.
- **Goals:**
  - Communicate clearly and professionally with customers.
  - Know exactly what is pending before contacting the applicant.
  - Speed up customer response times.
- **Pain Points:**
  - Manually drafting repetitive reminders.
  - Receiving incomplete information from operations teams.
  - Missing follow-ups because of fragmented tracking.
- **Success Criteria:**
  - Can generate a usable reminder draft from current application status.
  - Can see pending items and latest updates without separate coordination.
  - Improves turnaround time for pending customer submissions.

## User Journeys

### Journey 1: Loan Officer - Intake to Ready for Review

1. Loan Officer opens the Intake screen and creates a new Home Loan application for Rajesh Kumar with requested amount ₹50 Lakhs.
2. System saves the application and generates the default document checklist for the selected loan type.
3. Loan Officer registers KYC and salary slips as received against their respective checklist items.
4. System shows bank statements and address proof as pending mandatory items and sets application status to Pending Documents or In Progress per rule.
5. Loan Officer reviews checklist state and adds intake remarks.
6. Application is assigned to the responsible owner.
7. Loan Officer requests an AI-assisted reminder draft for the missing documents.
8. System generates a draft via LiteLLM and displays it for user review and optional editing.
9. Later, Loan Officer registers bank statements as received and validation proceeds.
10. System still shows address proof as pending and AI completeness summary indicates not ready.
11. After address proof is received and validated, system recalculates readiness indicators.
12. Reviewer marks the application Ready for Review and the audit trail records the decision.

### Journey 2: Operations User - Triage, Assignment, and Follow-up Control

1. Operations User opens the Triage Queue and filters applications by status Pending Documents.
2. System displays applications with missing item count, owner, aging, and last activity date.
3. Operations User identifies an unassigned Rajesh Kumar application and opens assignment controls.
4. Operations User assigns the case to a Loan Officer and records optional remarks.
5. System logs the assignment event and updates queue ownership.
6. Operations User monitors aging and sees that address proof remains pending.
7. Operations User opens the Communication Draft screen to prepare a follow-up reminder.
8. System generates or displays the latest reminder draft and tracks the reminder record.
9. Once final documents arrive, Operations User confirms queue status has changed and aging risk is reduced.
10. Operations User uses Reporting to confirm counts for pending, ready, and recently completed applications.

### Journey 3: Reviewer - Validation, AI Summary, and Closure

1. Reviewer opens an application with document submissions and validation history.
2. Reviewer examines each mandatory checklist item and associated latest document version.
3. Reviewer records validation outcomes for KYC, salary slips, bank statements, and address proof.
4. If a document is invalid or expired, system marks the checklist item accordingly and excludes the application from readiness.
5. Reviewer requests AI-assisted completeness summary.
6. System generates a concise summary of complete, pending, invalid, and waived items using LiteLLM.
7. Reviewer verifies the AI output against actual checklist data and ignores any unsupported recommendation.
8. If all mandatory items are valid or waived, Reviewer marks the application Ready for Review.
9. If closure of the document collection stage is required, Reviewer records closure remarks and final readiness decision.
10. System records the readiness update, closure timestamp, user identity, and audit event.

## Business Rules

BR-001. Every application shall have exactly one current operational status at any point in time.

BR-002. Every application shall have at most one current owner, but may have multiple historical assignment records.

BR-003. A generated checklist item shall be classified as mandatory or optional based on configured rules for the selected loan type.

BR-004. A mandatory checklist item shall be considered satisfied only when its latest effective state is either Valid or Waived.

BR-005. A checklist item with no document submission and no approved waiver shall be treated as Missing.

BR-006. If a newer document version is submitted for the same checklist item, the latest version shall be the active version for readiness evaluation, while older versions remain historically visible.

BR-007. A validation status of Invalid, Expired, or Requires Clarification shall prevent the related mandatory checklist item from being counted as complete.

BR-008. Only authorized roles may create or approve waivers, and each waiver shall include documented justification.

BR-009. AI-generated reminders and summaries are advisory outputs only and shall require human review before operational use or decisioning.

BR-010. An application shall not be marked Ready for Review if any mandatory checklist item is Missing, Invalid, Expired, Pending Review, or Requires Clarification, unless an approved waiver exists where allowed.

BR-011. All significant actions affecting application state, checklist state, ownership, reminders, waivers, validation, readiness, or closure shall produce an audit event.

BR-012. Closure of the document collection stage shall require a recorded readiness outcome and the identity of the closing user.

BR-013. Reminder generation shall reference the current checklist state at the time of generation and shall not include checklist items already validated or waived as satisfied.

BR-014. Reporting counts shall be derived from persisted relational data and shall not depend on manually maintained summary spreadsheets or JSON documents.

## Screen-Level Requirements

### Intake Screen

**Fields**
- Application ID (system-generated, read-only after save)
- Applicant Name
- Loan Type
- Requested Loan Amount
- Application Date
- Source Channel
- Applicant Contact Reference
- Intake Remarks
- Initial Owner (optional, if permitted)
- Status (system-derived or defaulted per workflow)

**Actions**
- Create application
- Save draft
- Submit/create checklist
- Cancel

**Validations**
- Applicant Name is required.
- Loan Type is required.
- Requested Loan Amount is required and must be greater than zero.
- Application Date is required.
- Source Channel is required if configured as mandatory.
- System shall prevent final creation without minimum mandatory intake fields.
- Duplicate detection warning may be shown based on applicant name and date, but should not block unless configured.

**Role Visibility**
- Loan Officer: full create/edit before submission.
- Operations User: create/edit if permitted.
- Reviewer: read-only unless explicitly granted operational permissions.
- Relationship Manager: limited read access if permitted.

### Triage Queue Screen

**Fields**
- Application ID
- Applicant Name
- Loan Type
- Requested Amount
- Current Owner
- Current Status
- Missing Mandatory Count
- Pending Review Count
- Invalid/Expired Count
- Last Activity Date
- Aging in Days

**Actions**
- Search
- Filter
- Sort
- Open application
- Bulk assign or reassign if authorized
- Export queue results if permitted

**Validations**
- Filters shall support combinations without losing default security scope.
- Aging shall be calculated from configured business date/reference date.
- Counts shall reflect latest persisted checklist state.

**Role Visibility**
- Operations User: full queue management.
- Loan Officer: own or permitted team queue.
- Reviewer: review-oriented view with readiness filters.
- Relationship Manager: restricted queue focused on follow-up items if permitted.

### Assignment Screen

**Fields**
- Application ID
- Current Owner
- New Owner
- Assignment Effective Timestamp
- Assignment Remarks
- Assigned By

**Actions**
- Assign
- Reassign
- View assignment history

**Validations**
- New Owner is required for assign/reassign action.
- User cannot assign to an inactive owner.
- Assignment action shall record timestamp and actor.
- Reassignment shall update only the current owner while preserving prior history.

**Role Visibility**
- Operations User: full access.
- Loan Officer: may reassign if policy permits.
- Reviewer: read-only unless permitted.
- Relationship Manager: typically no access.

### Status Tracker Screen

**Fields**
- Application summary header
- Checklist items with mandatory/optional flag
- Submission status per item
- Latest document version reference
- Validation status
- Waiver status
- Missing reason or reviewer comments
- Last updated timestamp
- Current owner
- Current application status

**Actions**
- Register submission
- Add new document version
- Record validation result
- Request waiver
- Approve waiver if authorized
- Generate AI completeness summary
- Generate reminder draft
- Change application status where allowed

**Validations**
- A submission shall be linked to a valid checklist item.
- Validation result entry shall require a status and reviewer identity.
- Waiver approval shall require justification and authorized approver.
- Ready for Review transition shall be blocked if business rule conditions are not met.

**Role Visibility**
- Loan Officer: register submissions, view status, request AI outputs.
- Operations User: operational tracking and follow-up support.
- Reviewer: validation, waiver review, readiness actions.
- Relationship Manager: view pending items and reminder context only as permitted.

### Communication Draft Screen

**Fields**
- Application ID
- Applicant Name
- Pending or invalid checklist items
- Draft message subject/title
- Draft message body
- Draft generation timestamp
- Generated by
- Customer contact reference
- Reminder status/history

**Actions**
- Generate draft via AI
- Refresh draft
- Edit draft
- Save draft
- Mark reminder as prepared/sent if integrated process requires record tracking

**Validations**
- AI generation shall require at least one pending or invalid item.
- Generated text shall be editable by the user before downstream use.
- Reminder record shall store generation metadata.
- System shall not auto-send communications unless separately implemented and authorized.

**Role Visibility**
- Loan Officer: full use.
- Relationship Manager: full use for customer follow-up.
- Operations User: use if permitted.
- Reviewer: generally read-only.

### Reporting Screen

**Fields**
- Count of applications by status
- Count by owner
- Count by loan type
- Pending mandatory item totals
- Aging buckets
- Ready for Review counts
- Recently closed/readiness-completed applications
- Date range filters

**Actions**
- Filter metrics
- Drill into applications
- Export report data if permitted

**Validations**
- Report totals shall reconcile to underlying relational records.
- Date filters shall validate start date <= end date.
- Role-based data access shall apply to reporting outputs.

**Role Visibility**
- Operations User: full reporting.
- Reviewer: readiness and validation-focused reporting.
- Loan Officer: own/team reporting as permitted.
- Relationship Manager: limited follow-up reporting if permitted.

### Closure Screen

**Fields**
- Application ID
- Final readiness decision
- Closure status/date-time
- Closed by
- Closure remarks
- Outstanding exceptions summary
- Linked audit references

**Actions**
- Mark Ready for Review
- Close document collection stage
- Reopen if authorized and justified
- View final audit trail

**Validations**
- Final readiness decision is required.
- Ready for Review action shall enforce BR-010.
- Closure remarks shall be required when closing with unresolved exceptions or non-ready outcome.
- Reopen action shall require reason and authorized role.

**Role Visibility**
- Reviewer: full closure authority.
- Operations User: limited closure actions if policy permits.
- Loan Officer: read-only or limited proposal capability.
- Relationship Manager: no closure authority.

## Assumptions

- The solution is intended for internal banking operations users rather than end customers.
- Loan product document requirements can be configured for at least the initial supported retail loan types.
- Physical document binaries may be stored in a separate controlled repository, while this application must at minimum track metadata, status, and references.
- Human users remain accountable for all validation, waiver, and readiness decisions.
- AI-generated content is used only for assistance in drafting and summarization.
- Applicant identity verification and fraud controls are handled by adjacent systems or manual processes unless explicitly added later.
- Business roles and access policies are available from the organization or can be configured locally.
- The primary demo flow will use the Rajesh Kumar Home Loan scenario and equivalent variants.

## Constraints

- The solution must use an RDBMS as the system of record for transactional business data.
- JSON, document stores, or blob payloads shall not be used as the primary persistence model for core application, checklist, validation, assignment, waiver, reminder, or audit data.
- Core entities shall be modeled with relational tables, primary keys, foreign keys, and enforceable constraints.
- AI features shall be invoked through LiteLLM only, not through direct ad hoc model integrations.
- Generated application source code shall include a dedicated `LITELLM_API_KEY` placeholder at the top of the codebase configuration or entry point.
- AI outputs shall not directly update readiness, validation, or closure decisions without explicit human action.
- The application must support auditability for compliance-sensitive operations.
- Scope excludes underwriting decisioning, disbursement, and customer self-service upload capabilities unless separately approved.

## Downstream Development Inputs

- **Architecture:** Separate modules are required for application intake, checklist management, document submission/versioning, validation, assignment, reminder management, AI assistance via LiteLLM, reporting, and audit logging.
- **Database:** Relational tables are required for Applicant, Application, Checklist_Item, Document_Submission, Document_Version, Validation_Result, Waiver, Assignment_History, Reminder, Audit_Event, User, Role, and status/reference masters.
- **API:** Service endpoints will be needed for create application, generate checklist, list queue items, assign owner, register submission, add document version, record validation, manage waivers, request AI summary, request AI reminder draft, update readiness, close stage, and fetch audit trail.
- **UI:** Screen implementations shall map directly to Intake, Triage Queue, Assignment, Status Tracker, Communication Draft, Reporting, and Closure screens with role-aware actions and validations.
- **Testing:** Test coverage shall include positive, negative, boundary, workflow, authorization, audit, concurrency, and AI-assist review scenarios derived from FRs and BRs.
- **Traceability:** Each functional requirement should map forward to user stories, API contracts, database entities, UI components, test cases, and demo evidence.
- **Security Design:** Authorization rules, audit logging, and protection of applicant-related data must be designed as first-class implementation concerns.
- **Prompt/AI Design:** Prompt templates for reminders and completeness summaries should be versioned and traceable to FR-010, FR-011, FR-012, and BR-009.
- **Reporting Design:** Queue and summary metrics should be computed from normalized transactional tables and exposed consistently across UI and exports.
- **Operational Readiness:** Configuration is needed for checklist rules by loan type, status catalogs, validation statuses, waiver permissions, and role mappings.