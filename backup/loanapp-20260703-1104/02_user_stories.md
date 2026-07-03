# User Stories

## Epic 1: Application Intake & Document Checklist
Covers loan application creation, checklist derivation, document registration, and completeness tracking.

### US-001 - Create Loan Application
**As a** Loan Officer  
**I want** to create a retail loan application with applicant and loan details  
**So that** I can begin tracking document collection and readiness for review

**Acceptance Criteria:**
- **Given** I am logged in as a Loan Officer, **when** I open Create New Application, **then** I can enter applicant name, loan product, requested amount, employment type, contact information, branch, and intake date.
- **Given** required intake fields are missing or invalid, **when** I submit the application, **then** the system shall prevent save and display field-level validation errors.
- **Given** the requested amount is entered, **when** I save the application, **then** the amount shall accept only valid positive numeric values within configured retail lending limits.
- **Given** the application is successfully created, **when** the save completes, **then** the system shall generate a unique application reference number and store the record in Draft status.
- **Given** I do not have permission to create applications, **when** I attempt to access the intake screen or submit a record, **then** the system shall deny the action based on my role.

**Priority:** High  
**Traces to:** REQ-001, REQ-016, BR-001

### US-002 - Derive Required Document Checklist
**As a** Loan Officer  
**I want** the system to determine the required documents automatically based on the application profile  
**So that** I know exactly what must be collected before review

**Acceptance Criteria:**
- **Given** a new or updated application exists, **when** loan type, applicant profile, and employment category are saved, **then** the system shall derive the required document checklist from configured business rules.
- **Given** Rajesh Kumar is a salaried Home Loan applicant, **when** the checklist is generated, **then** the system shall include mandatory items such as KYC, salary slips, bank statements, and address proof as per the configured rule set.
- **Given** checklist rules are updated by authorized administrators, **when** a new application is created after the update, **then** the latest configured rules shall be applied without code changes.
- **Given** an unauthorized user attempts to modify the derived checklist manually, **when** they save changes, **then** the system shall restrict the action according to role permissions.
- **Given** the checklist is generated, **when** the application details page is opened, **then** each required document shall display its status as Pending, Received, Valid, Invalid, Waived, or Not Required.

**Priority:** High  
**Traces to:** REQ-002, REQ-004, REQ-016, BR-002

### US-003 - Register and Version Submitted Documents
**As a** Loan Officer  
**I want** to upload and register documents with metadata and version history  
**So that** all customer submissions are tracked without losing prior records

**Acceptance Criteria:**
- **Given** I have access to an application, **when** I upload one or more files for a document type, **then** the system shall capture document type, file name, received date, source, uploader, version, and initial validation status.
- **Given** a document for the same type already exists, **when** I upload a newer file, **then** the system shall create a new version instead of overwriting the prior submission.
- **Given** an uploaded file has an unsupported format, missing mandatory metadata, or exceeds configured limits, **when** I attempt to register it, **then** the system shall reject the upload and display a validation message.
- **Given** a user without document upload permission attempts registration, **when** they submit files, **then** the system shall block the action based on role-based access control.
- **Given** documents are successfully registered, **when** the upload completes, **then** the application audit trail shall record the document receipt event with timestamp and user identity.

**Priority:** High  
**Traces to:** REQ-003, REQ-015, REQ-016, BR-003

### US-004 - Identify Missing and Incomplete Documents
**As a** Loan Officer  
**I want** the system to compare required versus received documents automatically  
**So that** I can immediately identify what is still missing or unresolved

**Acceptance Criteria:**
- **Given** a required checklist and registered documents exist, **when** a document is uploaded, validated, invalidated, expired, or waived, **then** the system shall recalculate completeness within the configured refresh window.
- **Given** some required documents are not yet received, **when** I open the application checklist, **then** the system shall show those items as Missing or Pending.
- **Given** a document is submitted but marked Invalid, Pending Review, expired, or Re-Submission Required, **when** completeness is recalculated, **then** that item shall not count as fully satisfied unless an authorized waiver exists.
- **Given** an approved waiver is active for a required document, **when** completeness is recalculated, **then** the waived item shall display distinctly and count as conditionally satisfied.
- **Given** the application details page is viewed, **when** completeness is displayed, **then** the system shall show both application-level completeness percentage and category-level status indicators.

**Priority:** High  
**Traces to:** REQ-004, REQ-014, BR-004, BR-014

---

## Epic 2: Validation, Triage & Assignment
Covers document validation, queue-based triage, and accountable ownership assignment.

### US-005 - Validate Submitted Documents
**As a** Operations User  
**I want** to validate submitted documents against business rules  
**So that** only acceptable and review-ready documents are counted as complete

**Acceptance Criteria:**
- **Given** I am an authorized validator, **when** I open a submitted document, **then** I can assess it for legibility, recency, applicant name match, mandatory field presence, and acceptable file format.
- **Given** I complete validation, **when** I save the outcome, **then** I shall be able to mark the document as Valid, Invalid, Pending Review, or Re-Submission Required.
- **Given** I select Invalid, Pending Review, or Re-Submission Required, **when** I save the validation, **then** the system shall require validation remarks.
- **Given** a user without validation permission attempts to update validation status, **when** they save, **then** the system shall reject the action.
- **Given** validation is completed, **when** the status is saved, **then** the application completeness, pending task list, and audit trail shall be updated accordingly.

**Priority:** High  
**Traces to:** REQ-005, REQ-004, REQ-015, REQ-016, BR-005

### US-006 - View and Prioritize Triage Queue
**As a** Operations User  
**I want** to see a triage queue of new and in-progress applications with prioritization  
**So that** I can focus on the most urgent incomplete applications first

**Acceptance Criteria:**
- **Given** I am logged in as an Operations User, **when** I open the triage queue, **then** I shall see applications filtered to my permitted scope with columns for application reference, applicant, product, branch, owner, age, status, pending document count, and completeness level.
- **Given** queue filters are available, **when** I filter by product, branch, owner, age, status, or completeness, **then** the results shall update accordingly.
- **Given** prioritization rules are configured, **when** the queue loads, **then** applications requiring action shall be ranked using pending document count, aging thresholds, and SLA urgency.
- **Given** I do not have triage access, **when** I attempt to view the queue, **then** the system shall deny access.
- **Given** I open an application from the queue, **when** the details page loads, **then** I shall be able to review checklist gaps, status history, and next actions.

**Priority:** High  
**Traces to:** REQ-006, REQ-016, BR-006

### US-007 - Assign or Reassign Application Ownership
**As a** Operations User  
**I want** to assign applications to a primary owner and optional relationship manager  
**So that** accountability is maintained for follow-up and completion

**Acceptance Criteria:**
- **Given** I am an authorized Operations User or supervisor, **when** I assign an application, **then** I can select a primary owner and optionally a secondary relationship manager from eligible users.
- **Given** an assignment is saved, **when** the action completes, **then** the system shall update the current owner fields and record assignment history including assigned by, assigned to, timestamp, and role.
- **Given** I reassign an application, **when** I save the reassignment, **then** the system shall require a reassignment reason.
- **Given** an unauthorized user attempts assignment changes, **when** they submit the update, **then** the system shall reject the action based on role.
- **Given** ownership is updated, **when** the save completes, **then** the application shall appear in the assignee dashboard and be reflected in workload reporting.

**Priority:** High  
**Traces to:** REQ-007, REQ-012, REQ-015, REQ-016, BR-007

---

## Epic 3: Workflow, Tasks & Status Tracking
Covers controlled status transitions, action tracking, and reminder orchestration.

### US-008 - Track Application Status Through Controlled Workflow
**As a** Loan Officer  
**I want** application statuses to move only through approved workflow paths  
**So that** the document collection process remains compliant and auditable

**Acceptance Criteria:**
- **Given** an application exists, **when** users perform intake, upload, validation, reminder, or closure actions, **then** the system shall maintain statuses including Draft, Documents Pending, Under Validation, Awaiting Customer Response, Ready for Review, Sent for Review, Closed, and Cancelled.
- **Given** a user attempts an invalid status transition, **when** they save, **then** the system shall prevent the update and display an appropriate workflow validation message.
- **Given** required conditions for a target status are not satisfied, **when** the user tries to move the case forward, **then** the system shall block the transition and identify unmet conditions.
- **Given** a valid status change occurs, **when** it is committed, **then** the system shall record the prior status, new status, user, timestamp, and reason in the audit trail.
- **Given** role restrictions apply, **when** a user without status-change authority attempts the action, **then** the system shall deny the update.

**Priority:** High  
**Traces to:** REQ-008, REQ-013, REQ-015, REQ-016, BR-008

### US-009 - Create and Manage Follow-Up Tasks for Pending Documents
**As a** Relationship Manager  
**I want** pending or invalid documents to generate actionable tasks with due dates  
**So that** follow-up work is visible and completed on time

**Acceptance Criteria:**
- **Given** a required document is missing, invalid, expired, or requires resubmission, **when** completeness is recalculated, **then** the system shall create or update a related follow-up item.
- **Given** a follow-up item exists, **when** I open the task list, **then** I shall see owner, due date, priority, linked application, linked document type, and current status.
- **Given** a task becomes overdue, **when** the due date passes, **then** the system shall flag it as overdue and surface it in owner dashboards and reports.
- **Given** the underlying document issue is resolved or waived, **when** the system recalculates application completeness, **then** the related task shall close automatically or move to a resolved state.
- **Given** a user lacks task management permission, **when** they attempt to modify ownership or due dates, **then** the system shall deny the update.

**Priority:** High  
**Traces to:** REQ-009, REQ-004, REQ-012, REQ-016, BR-009

### US-010 - Generate AI-Assisted Customer Reminder Drafts
**As a** Relationship Manager  
**I want** AI-generated reminder drafts based on current pending documents  
**So that** I can send clear and consistent customer follow-ups quickly

**Acceptance Criteria:**
- **Given** I am an authorized Relationship Manager, **when** I request a reminder draft for an application, **then** the system shall send the current pending document list, due dates, and submission guidance to the LiteLLM integration using approved prompt controls.
- **Given** an AI reminder is generated, **when** the draft is returned, **then** it shall summarize pending items accurately in a professional banking tone and remain editable before sending.
- **Given** unnecessary sensitive data is present on the application, **when** the AI prompt payload is constructed, **then** the system shall exclude or mask non-essential personal data.
- **Given** the AI service fails, times out, or returns unusable content, **when** generation is attempted, **then** the system shall show an error or fallback message without sending any customer communication automatically.
- **Given** a draft is generated or sent, **when** the action completes, **then** the system shall log prompt reference, model identifier, timestamp, requesting user, and final user action for audit purposes.

**Priority:** High  
**Traces to:** REQ-009, REQ-010, REQ-015, REQ-016, BR-010

---

## Epic 4: AI Readiness Summary, Reporting & Closure
Covers pre-review summarization, operational reporting, waivers, and final readiness or closure.

### US-011 - Generate AI-Assisted Readiness Summary
**As a** Reviewer  
**I want** an AI-assisted summary of document completeness and validation outcomes  
**So that** I can assess quickly whether the application is ready for review

**Acceptance Criteria:**
- **Given** I am an authorized Reviewer, **when** I request a readiness summary, **then** the system shall provide the AI service with the current checklist state, validation outcomes, waivers, pending items, and key risks using a controlled prompt.
- **Given** the summary is returned, **when** it is displayed, **then** it shall include completeness status, unresolved issues, waiver visibility, recent resubmissions, and a recommendation regarding readiness.
- **Given** AI content is generated, **when** I review it, **then** the system shall require explicit human confirmation before any status update based on that summary is allowed.
- **Given** the AI output is incomplete, inconsistent, or unavailable, **when** I review the result, **then** I shall still be able to perform manual assessment without automated status progression.
- **Given** the summary generation completes, **when** it is stored, **then** the system shall log prompt reference, model identifier, timestamp, requester, and reviewer approval status in the audit record.

**Priority:** High  
**Traces to:** REQ-011, REQ-015, REQ-016, BR-011

### US-012 - Mark Application Ready for Review or Close with Outcome
**As a** Reviewer  
**I want** to mark an application Ready for Review or close it with an approved outcome  
**So that** the process ends in a controlled and compliant manner

**Acceptance Criteria:**
- **Given** all mandatory documents are present and all required validations are complete or formally waived, **when** I select Ready for Review, **then** the system shall allow the status update.
- **Given** one or more mandatory documents remain missing, unresolved, invalid, or unwaived, **when** I attempt to mark Ready for Review, **then** the system shall block the action and display unmet conditions.
- **Given** I select a closure outcome of Cancelled by Customer, Rejected at Pre-Screen, or Incomplete-Closed, **when** I save the closure, **then** the system shall require closure reason and closure date.
- **Given** I do not have closure authorization, **when** I attempt to finalize the application, **then** the system shall reject the action.
- **Given** the application is finalized, **when** the transaction completes, **then** the system shall record final status, responsible user, timestamp, and closure or readiness details in the audit trail.

**Priority:** High  
**Traces to:** REQ-013, REQ-008, REQ-015, REQ-016, BR-013

### US-013 - Record Document Waivers and Exceptions
**As a** Operations User  
**I want** to record approved waivers or exceptions for specific document requirements  
**So that** legitimate policy exceptions are visible and treated correctly in completeness logic

**Acceptance Criteria:**
- **Given** I am an authorized user, **when** I create a waiver or exception, **then** I shall capture approver identity, reason, scope, validity period, and affected document requirement.
- **Given** a waiver is active and valid, **when** completeness is recalculated, **then** the related document shall count as conditionally satisfied and display as Waived.
- **Given** a waiver has expired or is not approved, **when** completeness is recalculated, **then** the related document shall no longer count as satisfied.
- **Given** an unauthorized user attempts to create or modify a waiver, **when** they save, **then** the system shall deny the action.
- **Given** a waiver is created, updated, or expired, **when** the event occurs, **then** the system shall retain an audit trail and reflect the change in summaries and reports.

**Priority:** Medium  
**Traces to:** REQ-014, REQ-004, REQ-011, REQ-012, REQ-015, BR-014

### US-014 - View Operational Reports and Export Results
**As a** Operations User  
**I want** reporting on application volume, completeness, aging, workload, and reminder activity  
**So that** I can monitor process health and manage bottlenecks

**Acceptance Criteria:**
- **Given** I am an authorized reporting user, **when** I open the reporting module, **then** I shall be able to view metrics for application volume, completeness percentage, aging, owner workload, overdue items, reminder activity, and readiness distribution.
- **Given** report filters are available, **when** I filter by date range, branch, product, status, owner, or completeness state, **then** the report results shall refresh accordingly.
- **Given** I export a report, **when** the export completes, **then** the output shall reflect the applied filters and respect role-based visibility and data masking rules.
- **Given** a user lacks reporting permission, **when** they attempt to access or export reporting data, **then** the system shall deny the action.
- **Given** reporting data includes customer-related information, **when** summaries are shown outside full-detail screens, **then** non-essential personal data shall be masked according to role and policy.

**Priority:** Medium  
**Traces to:** REQ-012, REQ-016, BR-012ed on configurable rules such as aging, missing mandatory documents, SLA nearing breach, and high-value loan amount.

7. **Ownership Assignment**
   - The system shall allow supervisors or authorized operations users to assign an application to a responsible owner and reassign ownership with reason tracking.
   - The system shall maintain assignment history including assigned by, assigned to, assigned date, and reassignment reason.

8. **Status Tracking**
   - The system shall support lifecycle statuses including New, In Progress, Awaiting Customer, Pending Validation, Ready for Review, Returned, Closed, and configurable substates.
   - The system shall record all status changes with timestamp, user, and reason where applicable.

9. **Customer Reminder Support**
   - The system shall generate reminder-ready communication drafts for missing or invalid documents through AI-assisted templates for email, SMS, or WhatsApp channels.
   - The system shall allow users to review, edit, and send reminders, and log reminder activity with channel, content version, sender, and sent timestamp.

10. **AI Readiness Summary**
   - The system shall generate an AI-assisted summary of document completeness, outstanding items, validation issues, and readiness recommendation for reviewer consumption.
   - The system shall require human review before any AI-generated summary is marked final or shared for decisioning.

11. **Search and Reporting**
   - The system shall provide search capabilities by application reference, applicant name, mobile number, branch, product, owner, and status.
   - The system shall provide operational reports on application volume, document completeness, aging, pending validations, overdue applications, assignment load, and reminder activity.

12. **Audit and Traceability**
   - The system shall maintain an immutable audit trail for application creation, document registration, validation updates, ownership changes, status transitions, reminder generation, AI summary generation, and closure actions.

13. **Access Control and Security**
   - The system shall enforce role-based access control for Loan Officer, Operations User, Supervisor, Reviewer, and Administrator functions.
   - The system shall protect customer personal data through authentication, authorization, masking where appropriate, and secure storage/transmission controls.

14. **Exception Handling**
   - The system shall allow authorized users to record approved waivers or exceptions for missing or non-standard documents with captured approver, reason, and validity.

15. **Closure and Review Readiness**
   - The system shall allow an application to be marked Ready for Review only when all mandatory documents are complete, valid, or formally waived.
   - The system shall allow applications to be closed with closure reasons such as Customer Withdrew, Rejected at Pre-Screen, Duplicate, or Incomplete after timeout.

### Business Rules (02_business_rules.md)
# Business Rules

- **BR-001**: Every loan application must have a unique application reference number.
- **BR-002**: Required documents vary by loan product and applicant employment type.
- **BR-003**: KYC and identity proof are mandatory for all applicants.
- **BR-004**: Home Loan applications for salaried applicants require salary slips for the last 3 months and bank statements for the last 6 months.
- **BR-005**: Self-employed applicants require business proof and income tax returns as mandatory documents.
- **BR-006**: Documents older than configured validity windows shall be flagged for re-submission or exception review.
- **BR-007**: Invalid or unreadable documents shall not count toward completeness.
- **BR-008**: Only authorized users may validate documents or approve exceptions.
- **BR-009**: Applications with missing mandatory documents shall remain in In Progress or Awaiting Customer and cannot be marked Ready for Review.
- **BR-010**: Reminder drafts may be AI-generated but must be user-reviewed before sending.
- **BR-011**: Every reassignment must capture a reason.
- **BR-012**: Reports and searches must respect user role visibility constraints.
- **BR-013**: Closure actions and Ready for Review transitions must be audit logged with user and timestamp.
- **BR-014**: Waived documents must display distinctly and require approver attribution.

## 03_user_stories.md
# User Stories

### US-001 - Create Loan Application
**As a** Loan Officer  
**I want** to create a loan application record with applicant and loan details  
**So that** document tracking can begin immediately

**Acceptance Criteria:**
- **Given** I am an authenticated Loan Officer, **when** I enter mandatory applicant, product, loan amount, employment type, branch, and contact information and save, **then** the system shall create a new application with a unique application reference number.
- **Given** mandatory fields are missing or invalid, **when** I attempt to save the application, **then** the system shall prevent creation and highlight the validation errors.
- **Given** the application is created successfully, **when** creation completes, **then** the system shall default the status to New and record creator and creation timestamp in the audit trail.
- **Given** I abandon application entry before saving, **when** I navigate away, **then** the system shall warn about unsaved changes.

**Priority:** High  
**Traces to:** REQ-001, REQ-012, REQ-013, BR-001

### US-002 - Auto-Generate Required Document Checklist
**As a** Loan Officer  
**I want** the system to determine the required documents based on applicant profile and loan type  
**So that** I do not miss mandatory collection requirements

**Acceptance Criteria:**
- **Given** a Home Loan application for a salaried applicant, **when** the application is created or profile details affecting requirements are updated, **then** the system shall generate a checklist including KYC, salary slips for the last 3 months, bank statements for the last 6 months, and address proof.
- **Given** a self-employed applicant profile, **when** the checklist is generated, **then** the system shall include business proof and income tax returns in addition to common mandatory documents.
- **Given** applicant profile attributes are changed after creation, **when** the update is saved, **then** the checklist shall be recalculated and changes shall be logged.
- **Given** a checklist rule cannot be determined due to missing classification inputs, **when** the system evaluates requirements, **then** it shall flag the application for manual review and prevent Ready for Review.

**Priority:** High  
**Traces to:** REQ-002, REQ-004, REQ-012, BR-002, BR-003, BR-004, BR-005

### US-003 - Register and Upload Received Documents
**As a** Loan Officer  
**I want** to upload or register documents received from the customer  
**So that** the application record reflects all submissions and versions

**Acceptance Criteria:**
- **Given** I am on an active application, **when** I upload a document with required metadata including document type, source, and received date, **then** the system shall register the document against the application.
- **Given** I upload an additional file for an existing document type, **when** the upload completes, **then** the system shall create a new version or additional instance without overwriting prior submissions.
- **Given** I provide an unsupported file type or exceed configured file size limits, **when** I attempt the upload, **then** the system shall reject the file and show the reason.
- **Given** the document is registered, **when** save completes, **then** the system shall record uploader identity, upload timestamp, and version history in the audit trail.

**Priority:** High  
**Traces to:** REQ-003, REQ-012

### US-004 - Detect Missing or Incomplete Documents
**As a** Loan Officer  
**I want** the system to compare required vs received documents automatically  
**So that** I can quickly identify what is still pending

**Acceptance Criteria:**
- **Given** a required checklist exists for an application, **when** documents are added, updated, validated, expired, or waived, **then** the system shall recalculate document completeness in real time.
- **Given** one or more mandatory documents have not been received, **when** I view the application checklist, **then** those items shall display as Missing.
- **Given** a required document has some but not all expected components, versions, periods, or pages, **when** completeness is evaluated, **then** the item shall display as Partially Received with the deficiency reason.
- **Given** a document has been marked Invalid or Re-Submission Required, **when** completeness is evaluated, **then** the item shall not count as complete.
- **Given** all mandatory requirements are met or waived, **when** completeness is evaluated, **then** the application shall display as Complete and eligible for Ready for Review subject to permissions.

**Priority:** High  
**Traces to:** REQ-004, REQ-015, BR-007, BR-009, BR-014

### US-005 - Validate Submitted Documents
**As a** Operations User  
**I want** to validate received documents against policy rules  
**So that** only acceptable submissions count toward readiness

**Acceptance Criteria:**
- **Given** I am an authorized validator, **when** I open a submitted document, **then** I shall be able to mark it as Valid, Invalid, Pending Review, or Re-Submission Required.
- **Given** I select Invalid, Pending Review, or Re-Submission Required, **when** I save the validation, **then** the system shall require validation remarks.
- **Given** the document is older than configured recency rules, unreadable, name-mismatched, or missing mandatory fields, **when** validation is saved, **then** the system shall permit a non-valid outcome and reflect it in completeness.
- **Given** I lack validation permission, **when** I attempt to update validation status, **then** the system shall reject the action.
- **Given** a validation update is saved, **when** the transaction completes, **then** the system shall log validator identity, timestamp, outcome, and remarks in the audit trail.

**Priority:** High  
**Traces to:** REQ-005, REQ-004, REQ-012, REQ-013, BR-006, BR-007, BR-008

### US-006 - View and Work Triage Queue
**As a** Operations User  
**I want** a prioritized queue of applications needing action  
**So that** I can focus on the most urgent and important work

**Acceptance Criteria:**
- **Given** I am an authorized operations user, **when** I open the triage queue, **then** I shall see applications filtered and sortable by product, branch, owner, age, status, completeness, and priority.
- **Given** prioritization rules are configured for aging, missing mandatory documents, SLA risk, and high-value amount, **when** the queue loads, **then** the default sort or ranking shall reflect those rules.
- **Given** I apply filters or search within the queue, **when** I submit the filter criteria, **then** the results shall update without losing auditability of underlying records.
- **Given** I do not have queue access permissions, **when** I attempt to access the triage queue, **then** the system shall deny access.

**Priority:** High  
**Traces to:** REQ-006, REQ-011, REQ-013

### US-007 - Assign or Reassign Application Owner
**As a** Supervisor  
**I want** to assign applications to responsible users and track reassignments  
**So that** accountability for follow-up and validation is clear

**Acceptance Criteria:**
- **Given** I am an authorized supervisor or operations lead, **when** I assign an unowned application to a user, **then** the system shall store assigned by, assigned to, assigned date, and current owner.
- **Given** an application already has an owner, **when** I reassign it, **then** the system shall require a reassignment reason before saving.
- **Given** I lack assignment permission, **when** I attempt to assign or reassign an application, **then** the system shall reject the action.
- **Given** an assignment or reassignment is saved, **when** the transaction completes, **then** the system shall retain assignment history and make the new owner visible in queues and detail views.

**Priority:** High  
**Traces to:** REQ-007, REQ-012, REQ-013, BR-011

### US-008 - Track Application Status Changes
**As a** Loan Officer  
**I want** to update and view application lifecycle status  
**So that** all parties know the current stage and next action

**Acceptance Criteria:**
- **Given** I am an authorized user, **when** I update the application status to an allowed lifecycle state, **then** the system shall save the new status and show it in the application timeline.
- **Given** a status transition requires a reason or dependent condition, **when** I attempt the transition, **then** the system shall enforce that requirement before saving.
- **Given** I attempt a disallowed status transition based on role or current state, **when** I save, **then** the system shall reject the change and explain why.
- **Given** a status change is completed, **when** the transaction commits, **then** the system shall record prior status, new status, changed by, timestamp, and reason in the audit trail.

**Priority:** High  
**Traces to:** REQ-008, REQ-012, REQ-013

### US-009 - Generate and Send Customer Reminder Drafts
**As a** Relationship Manager  
**I want** AI-assisted reminder drafts for missing or invalid documents  
**So that** I can contact customers quickly with accurate requests

**Acceptance Criteria:**
- **Given** an application has missing, invalid, expired, or resubmission-required documents, **when** I request a reminder draft, **then** the system shall generate channel-specific draft content listing the outstanding items.
- **Given** the draft is AI-generated, **when** it is presented to me, **then** it shall be marked as Draft and require my review before send.
- **Given** I edit or approve the draft, **when** I send it through an enabled channel, **then** the system shall log channel, content version, sender, sent timestamp, and linked application.
- **Given** I lack permission to send reminders, **when** I attempt to send, **then** the system shall deny the action.
- **Given** customer contact data is unavailable for the selected channel, **when** I attempt to generate or send the reminder, **then** the system shall warn me and prevent send for that channel.

**Priority:** High  
**Traces to:** REQ-009, REQ-012, REQ-013, BR-010

### US-010 - Review AI Readiness Summary
**As a** Reviewer  
**I want** an AI-assisted summary of completeness and outstanding issues  
**So that** I can quickly understand whether the file is ready for review

**Acceptance Criteria:**
- **Given** an application has checklist, document, and validation data, **when** I request a readiness summary, **then** the system shall generate a summary covering received documents, missing items, validation issues, waivers, and readiness recommendation.
- **Given** the summary is AI-generated, **when** it is displayed, **then** it shall identify itself as AI-assisted and remain in draft or review-required state until a human confirms it.
- **Given** supporting data changes after summary generation, **when** I reopen or refresh the summary, **then** the system shall indicate that regeneration is required or show the summary as stale.
- **Given** I lack reviewer permission, **when** I attempt to access the AI readiness summary, **then** the system shall deny access.
- **Given** a summary is generated, reviewed, or finalized, **when** the event occurs, **then** the system shall log the actor, timestamp, summary version, and review state.

**Priority:** High  
**Traces to:** REQ-010, REQ-012, REQ-013

### US-011 - Search for Applications
**As a** Operations User  
**I want** to search applications using common identifiers and filters  
**So that** I can locate records quickly for servicing and review

**Acceptance Criteria:**
- **Given** I am an authorized user, **when** I search by application reference, applicant name, mobile number, branch, product, owner, or status, **then** the system shall return matching applications within my visibility scope.
- **Given** multiple filter criteria are combined, **when** I apply them, **then** the system shall narrow the result set accordingly.
- **Given** no records match the search, **when** the query completes, **then** the system shall display a no-results state without exposing unauthorized data.
- **Given** I do not have access to certain branch or role data, **when** search results are displayed, **then** the system shall restrict or mask records according to access rules.

**Priority:** Medium  
**Traces to:** REQ-011, REQ-013, BR-012

### US-012 - Mark Application Ready for Review or Close It
**As a** Operations User  
**I want** to mark an application ready for review or close it with a controlled reason  
**So that** applications move forward or end with proper governance

**Acceptance Criteria:**
- **Given** all mandatory documents are complete or formally waived, **when** I select Ready for Review, **then** the system shall allow the status update.
- **Given** one or more mandatory documents remain missing, unresolved, invalid, or unwaived, **when** I attempt to mark Ready for Review, **then** the system shall block the action and display unmet conditions.
- **Given** I select a closure outcome of Cancelled by Customer, Rejected at Pre-Screen, or Incomplete-Closed, **when** I save the closure, **then** the system shall require closure reason and closure date.
- **Given** I do not have closure authorization, **when** I attempt to finalize the application, **then** the system shall reject the action.
- **Given** the application is finalized, **when** the transaction completes, **then** the system shall record final status, responsible user, timestamp, and closure or readiness details in the audit trail.

**Priority:** High  
**Traces to:** REQ-013, REQ-008, REQ-015, REQ-016, BR-013

### US-013 - Record Document Waivers and Exceptions
**As a** Operations User  
**I want** to record approved waivers or exceptions for specific document requirements  
**So that** legitimate policy exceptions are visible and treated correctly in completeness logic

**Acceptance Criteria:**
- **Given** I am an authorized user, **when** I create a waiver or exception, **then** I shall capture approver identity, reason, scope, validity period, and affected document requirement.
- **Given** a waiver is active and valid, **when** completeness is recalculated, **then** the related document shall count as conditionally satisfied and display as Waived.
- **Given** a waiver has expired or is not approved, **when** completeness is recalculated, **then** the related document shall no longer count as satisfied.
- **Given** an unauthorized user attempts to create or modify a waiver, **when** they save, **then** the system shall deny the action.
- **Given** a waiver is created, updated, or expired, **when** the event occurs, **then** the system shall retain an audit trail and reflect the change in summaries and reports.

**Priority:** Medium  
**Traces to:** REQ-014, REQ-004, REQ-011, REQ-012, REQ-015, BR-014

### US-014 - View Operational Reports and Export Results
**As a** Operations User  
**I want** reporting on application volume, completeness, aging, workload, and reminder activity  
**So that** I can monitor process health and manage bottlenecks

**Acceptance Criteria:**
- **Given** I am an authorized reporting user, **when** I open the reporting module, **then** I shall be able to view metrics for application volume, completeness percentage, aging, owner workload, overdue items, reminder activity, and readiness distribution.
- **Given** report filters are available, **when** I filter by date range, branch, product, status, owner, or completeness state, **then** the report results shall refresh accordingly.
- **Given** I export a report, **when** the export completes, **then** the output shall reflect the applied filters and respect role-based visibility and data masking rules.
- **Given** a user lacks reporting permission, **when** they attempt to access or export reporting data, **then** the system shall deny the action.
- **Given** reporting data includes customer-related information, **when** summaries are shown outside full-detail screens, **then** non-essential personal data shall be masked according to role and policy.

**Priority:** Medium  
**Traces to:** REQ-012, REQ-016, BR-012

### US-015 - Maintain Document Version History
**As a** Operations User  
**I want** to view and compare prior document submissions  
**So that** I can understand what changed across resubmissions and validations

**Acceptance Criteria:**
- **Given** multiple versions or instances exist for a document type, **when** I open the document history view, **then** the system shall display each version with file name, upload date, uploader, validation status, and current-active indicator.
- **Given** a newer version is uploaded after an invalid or resubmission-required outcome, **when** the upload completes, **then** the system shall preserve the prior version and associate the new file to the same requirement lineage.
- **Given** I select two versions for comparison, **when** comparison is supported for the file type, **then** the system shall provide metadata comparison and access to each stored file.
- **Given** I lack permission to view historical submissions, **when** I attempt to access version history, **then** the system shall deny access.
- **Given** a version is superseded, **when** history is viewed, **then** the superseded record shall remain immutable and visible for audit purposes.

**Priority:** Medium  
**Traces to:** REQ-003, REQ-005, REQ-012, REQ-013

### US-016 - Manage Document Validity and Expiry
**As a** Operations User  
**I want** the system to detect documents that become stale based on policy windows  
**So that** expired submissions do not incorrectly count toward completeness

**Acceptance Criteria:**
- **Given** a document type has a configured validity or recency rule, **when** the received date or document date falls outside the allowed window, **then** the system shall flag the document as Expired or Stale.
- **Given** a previously valid document becomes stale over time, **when** scheduled or on-demand recalculation occurs, **then** the application completeness shall be updated accordingly.
- **Given** an expired document is associated with an application in Ready for Review preparation, **when** the stale state is detected before final transition, **then** the system shall prevent readiness until corrected or waived.
- **Given** I open the checklist or application summary, **when** expired items exist, **then** the system shall show clear visual indicators and reason text.
- **Given** expiry recalculation changes application readiness, **when** the change is committed, **then** the system shall record the event in the audit trail.

**Priority:** Medium  
**Traces to:** REQ-004, REQ-005, REQ-015, BR-006, BR-009

### US-017 - Save and Resume In-Progress Intake
**As a** Loan Officer  
**I want** to save a draft application before final creation is complete  
**So that** I can continue intake when all details are not yet available

**Acceptance Criteria:**
- **Given** I have entered partial intake information, **when** I choose Save Draft, **then** the system shall save the application in Draft state with an internal reference and incomplete field set.
- **Given** a draft exists, **when** I reopen it, **then** I shall be able to continue editing and submit it as a full application once mandatory fields are completed.
- **Given** a draft is converted to a full application, **when** submission succeeds, **then** the system shall generate the official unique application reference number and start the checklist logic.
- **Given** I lack permission to edit another user's private draft, **when** I attempt access, **then** the system shall deny or restrict editing according to role.
- **Given** a draft is abandoned beyond retention rules, **when** the retention process runs, **then** the system shall mark it expired or archive it according to policy.

**Priority:** Medium  
**Traces to:** REQ-001, REQ-002, REQ-011, REQ-012, BR-001

### US-018 - Review Personal Worklist
**As a** Loan Officer  
**I want** to see applications assigned to me and awaiting my action  
**So that** I can manage my daily follow-ups efficiently

**Acceptance Criteria:**
- **Given** I am an authenticated user with assigned work, **when** I open My Worklist, **then** the system shall show applications assigned to me with status, age, pending action, completeness, and next due indicator.
- **Given** my worklist contains multiple items, **when** I sort or filter by due date, priority, product, branch, or status, **then** the list shall refresh accordingly.
- **Given** an application is reassigned away from me, **when** the worklist refreshes, **then** that application shall no longer appear in my active assigned list.
- **Given** I open an item from the worklist, **when** navigation occurs, **then** I shall land on the relevant application detail or pending task context.
- **Given** I have no assigned work, **when** I open My Worklist, **then** the system shall display a no-items state.

**Priority:** Medium  
**Traces to:** REQ-006, REQ-007, REQ-008, REQ-011

### US-019 - Capture Customer Contact Preference for Reminders
**As a** Relationship Manager  
**I want** to record and use the customer's preferred reminder channel  
**So that** communications are sent through the most effective approved path

**Acceptance Criteria:**
- **Given** customer contact details are available, **when** I update contact preference, **then** I shall be able to store preferred channel, alternate channel, language preference, and consent indicator where required.
- **Given** a preferred channel is set and available, **when** I generate a reminder draft, **then** the system shall default to that channel.
- **Given** consent is required for a channel and is not present, **when** I attempt to send through that channel, **then** the system shall block send and explain the issue.
- **Given** the preferred channel is unavailable due to missing data or policy restriction, **when** I generate a reminder, **then** the system shall suggest eligible alternatives.
- **Given** contact preference data is updated, **when** the save completes, **then** the system shall record who updated it and when.

**Priority:** Medium  
**Traces to:** REQ-009, REQ-012, REQ-013

### US-020 - Configure Document Rules and Checklist Policy
**As a** Administrator  
**I want** to maintain document requirement rules, validity windows, and checklist mappings  
**So that** the system can adapt to policy changes without code changes

**Acceptance Criteria:**
- **Given** I am an authorized administrator, **when** I create or update a rule for product, employment type, document category, mandatory flag, count requirement, or validity window, **then** the system shall save the configuration with effective dating.
- **Given** a rule change is future-dated, **when** current applications are evaluated before the effective date, **then** the prior active rule set shall continue to apply.
- **Given** a rule change becomes effective, **when** new applications are created or recalculation is triggered according to policy, **then** the system shall use the new rule set.
- **Given** an invalid or conflicting configuration is entered, **when** I attempt to publish it, **then** the system shall block activation and show the conflict details.
- **Given** a rule configuration is activated or retired, **when** the event occurs, **then** the system shall retain versioned configuration history and audit details.

**Priority:** High  
**Traces to:** REQ-002, REQ-004, REQ-005, REQ-012, BR-002, BR-004, BR-005, BR-006

### US-021 - Review Application Audit Timeline
**As a** Supervisor  
**I want** to see a chronological audit timeline of all significant application events  
**So that** I can investigate processing history and user actions

**Acceptance Criteria:**
- **Given** I have audit-view permission, **when** I open the audit timeline for an application, **then** the system shall show creation, uploads, validations, assignments, status changes, reminders, AI summary events, waivers, and closure actions in chronological order.
- **Given** an event contains before-and-after values for tracked fields, **when** I inspect the event details, **then** the system shall show those values subject to masking policy.
- **Given** I filter the audit timeline by event type, user, or date range, **when** the filter is applied, **then** only matching events shall be displayed.
- **Given** I lack permission to view sensitive events, **when** I attempt to open the timeline or event detail, **then** the system shall deny or mask access according to role.
- **Given** audit data exists, **when** it is displayed, **then** the event records shall be immutable from the user interface.

**Priority:** Medium  
**Traces to:** REQ-012, REQ-013, BR-013

### US-022 - Handle Duplicate Application Detection
**As a** Loan Officer  
**I want** the system to warn me about potential duplicate applications  
**So that** I do not create redundant records for the same customer request

**Acceptance Criteria:**
- **Given** I enter applicant identifiers such as name, mobile number, and product, **when** the system detects an exact or near-match active application, **then** it shall warn me before creation or final submission.
- **Given** a potential duplicate is identified, **when** I review the suggested matches, **then** I shall be able to open the existing record subject to access rules.
- **Given** I confirm the new application is legitimately distinct, **when** I proceed with creation, **then** the system shall allow creation while recording the override reason.
- **Given** I lack access to full details of matched records, **when** duplicate suggestions are shown, **then** the system shall mask sensitive data while still indicating possible duplication.
- **Given** a duplicate is confirmed and not overridden, **when** I save, **then** the system shall prevent duplicate creation or direct me to the existing record according to policy.

**Priority:** Medium  
**Traces to:** REQ-001, REQ-011, REQ-012, REQ-015

### US-023 - Generate Reviewer Handover Packet
**As a** Operations User  
**I want** to assemble a reviewer handover packet with key documents and readiness context  
**So that** downstream reviewers receive a complete and structured file

**Acceptance Criteria:**
- **Given** an application is Ready for Review, **when** I generate the handover packet, **then** the system shall include key application details, required document checklist status, validation results, waivers, and the latest approved AI readiness summary.
- **Given** one or more mandatory items are still unresolved, **when** I attempt to generate a final handover packet, **then** the system shall block final packet generation or mark it as incomplete according to policy.
- **Given** multiple document versions exist, **when** the packet is assembled, **then** the system shall include the latest active version and preserve links to historical versions.
- **Given** I lack permission to generate handover packets, **when** I attempt the action, **then** the system shall deny access.
- **Given** a handover packet is generated, **when** processing completes, **then** the system shall log packet version, generator, timestamp, and included artifact references.

**Priority:** Medium  
**Traces to:** REQ-010, REQ-012, REQ-013, REQ-015

### US-024 - Receive System Alerts for SLA Risk
**As a** Supervisor  
**I want** alerts for applications nearing SLA breach or stuck without action  
**So that** I can intervene before service levels are missed

**Acceptance Criteria:**
- **Given** SLA thresholds are configured, **when** an application nears or exceeds the threshold, **then** the system shall flag it in queues and generate an alert for authorized users.
- **Given** an application has had no activity for a configured duration while still incomplete, **when** inactivity rules are evaluated, **then** the system shall classify it as stalled and surface it in alert views.
- **Given** I open the alert detail, **when** it loads, **then** I shall see the triggering rule, application context, owner, age, and suggested next action.
- **Given** an alert is resolved by user action or status change, **when** reevaluation occurs, **then** the system shall clear or close the alert with retained history.
- **Given** I lack access to the affected application, **when** alert lists are displayed, **then** visibility and detail shall be restricted according to role.

**Priority:** Medium  
**Traces to:** REQ-006, REQ-008, REQ-011, REQ-012

### US-025 - Use AI Assistance Safely in Customer-Facing Drafts
**As a** Compliance Stakeholder  
**I want** AI-generated reminder and summary content to be clearly controlled and reviewable  
**So that** the bank can use AI assistance without bypassing human accountability

**Acceptance Criteria:**
- **Given** the system generates AI-assisted content, **when** it is shown to a user, **then** it shall be labeled as AI-generated or AI-assisted with a review-required indicator.
- **Given** a user edits AI-generated content before approval or send, **when** the content is saved, **then** the system shall preserve the original generated version and the edited version.
- **Given** an AI response is empty, malformed, or contains prohibited content patterns, **when** the generation completes, **then** the system shall fail safely, suppress direct use, and prompt the user to retry or compose manually.
- **Given** AI-generated content is used in a regulated workflow, **when** the content is approved, finalized, or sent, **then** the system shall log prompt/template version, model response version, reviewer, and timestamp.
- **Given** AI-assisted processing is unavailable, **when** a user requests a reminder or summary, **then** the system shall allow a non-AI fallback path where supported.

**Priority:** High  
**Traces to:** REQ-009, REQ-010, REQ-012, REQ-013, BR-010### US-026 - Configure Document Rules by Product and Applicant Profile
**As a** Product Administrator  
**I want** configurable document checklist and validation rules  
**So that** the system can support different retail loan products and applicant scenarios without code changes

**Acceptance Criteria:**
- **Given** I am authorized to manage configuration, **when** I create or update a checklist rule, **then** I shall be able to define product, employment type, applicant profile conditions, required document types, and effective dates.
- **Given** overlapping or conflicting rules are entered, **when** I attempt to save the configuration, **then** the system shall detect the conflict and prevent activation until resolved according to policy.
- **Given** a rule version is activated, **when** new applications are created that match its conditions, **then** the system shall apply the active rule version automatically.
- **Given** existing applications were created under an older rule version, **when** a newer rule is activated, **then** the system shall preserve the originally applied rule unless a governed reclassification action is performed.
- **Given** I lack administrative privileges, **when** I access rule configuration functions, **then** the system shall deny create, edit, activate, and retire actions.

**Priority:** High  
**Traces to:** REQ-002, REQ-004, REQ-005, REQ-012, BR-001

### US-027 - Search and Filter Applications Efficiently
**As a** Loan Officer  
**I want** robust search and filtering across applications and document states  
**So that** I can quickly find the records needing attention

**Acceptance Criteria:**
- **Given** applications exist in the system, **when** I search by application reference, applicant name, mobile number, or branch, **then** the system shall return matching records according to my access scope.
- **Given** queue filters are available, **when** I filter by product, owner, status, completeness, age, SLA risk, or missing document type, **then** the results shall refresh to show only matching applications.
- **Given** multiple filters are applied together, **when** no records match, **then** the system shall show a no-results state without error and allow filters to be cleared.
- **Given** sorted queue columns are supported, **when** I sort by age, intake date, completeness, or priority, **then** the system shall order results consistently.
- **Given** I do not have access to a branch or application, **when** I run a search, **then** unauthorized records shall not be returned or exposed in suggestions.

**Priority:** Medium  
**Traces to:** REQ-006, REQ-008, REQ-012

### US-028 - Track Full Audit History for Regulated Actions
**As a** Auditor  
**I want** immutable history of important application, document, and AI-assisted actions  
**So that** I can reconstruct who did what and when

**Acceptance Criteria:**
- **Given** a user creates, updates, validates, assigns, reassigns, sends communications, changes status, or approves readiness, **when** the action completes, **then** the system shall record actor, timestamp, action type, target entity, and key before/after values where applicable.
- **Given** an AI-assisted reminder or summary is generated, reviewed, edited, approved, or discarded, **when** the event occurs, **then** the system shall record prompt/template reference, response reference, reviewer, and final disposition.
- **Given** audit history is viewed by an authorized user, **when** the history page opens, **then** entries shall be shown in reverse chronological order with filters by entity, date range, and action type.
- **Given** an unauthorized user attempts to alter or delete audit entries, **when** the request is made, **then** the system shall deny the action.
- **Given** retention policy applies, **when** archival thresholds are reached, **then** audit data shall be retained or archived without breaking traceability to core application records.

**Priority:** High  
**Traces to:** REQ-003, REQ-005, REQ-007, REQ-009, REQ-010, REQ-012, REQ-013

### US-029 - Handle Document Expiry and Re-Submission
**As a** Operations User  
**I want** expiring or expired documents to be detected and tracked  
**So that** outdated submissions do not incorrectly mark an application as complete

**Acceptance Criteria:**
- **Given** a document type has recency or expiry rules, **when** a submitted document crosses the warning threshold or expiry date, **then** the system shall update its state accordingly and reflect the impact on completeness.
- **Given** an application contains an expired mandatory document, **when** readiness is recalculated, **then** the application shall not be marked Ready for Review unless a waiver or valid replacement exists.
- **Given** a replacement document is uploaded for an expired or invalid submission, **when** it is registered, **then** the system shall maintain version history and evaluate the latest active submission.
- **Given** the system identifies an expired document, **when** reminder features are available, **then** the document may be included in customer or internal reminder drafts with appropriate context.
- **Given** a document type has no expiry rule, **when** validation runs, **then** the system shall not mark it expired solely due to age.

**Priority:** High  
**Traces to:** REQ-003, REQ-004, REQ-005, REQ-009, REQ-010

### US-030 - Support Manual Override with Reason and Approval
**As a** Supervisor  
**I want** controlled overrides for exceptional cases  
**So that** business can proceed while preserving governance

**Acceptance Criteria:**
- **Given** I am authorized for override actions, **when** I override a document status, completeness outcome, assignment, or readiness decision, **then** the system shall require an override reason and capture the approving user.
- **Given** an override would allow progression despite missing or invalid mandatory items, **when** it is saved, **then** the system shall mark the application as overridden and retain visible indicators in relevant screens.
- **Given** an override has an expiry or review requirement, **when** the configured date is reached, **then** the system shall flag the application for reassessment.
- **Given** a non-authorized user attempts an override, **when** the action is submitted, **then** the system shall deny it.
- **Given** an override is applied, **when** audit history is reviewed, **then** the system shall show the original state, overridden state, reason, approver, and timestamp.

**Priority:** High  
**Traces to:** REQ-005, REQ-007, REQ-010, REQ-012, BR-004, BR-008

### US-031 - View Dashboard of Pipeline Health
**As a** Branch Manager  
**I want** a dashboard of application volumes, completeness, bottlenecks, and risks  
**So that** I can monitor operational performance

**Acceptance Criteria:**
- **Given** I access the dashboard with appropriate permissions, **when** it loads, **then** I shall see counts and trends for new applications, in-progress cases, ready-for-review cases, stalled cases, and SLA-risk cases.
- **Given** document metrics are available, **when** the dashboard is rendered, **then** I shall see top missing document categories, invalid document reasons, and average time to readiness where data exists.
- **Given** branch or product filters are provided, **when** I select them, **then** dashboard measures shall recalculate for the selected scope only.
- **Given** there is no data for a selected period or filter, **when** the dashboard refreshes, **then** it shall show an empty state without errors.
- **Given** I do not have enterprise-wide access, **when** I view the dashboard, **then** data outside my authorization scope shall be excluded.

**Priority:** Medium  
**Traces to:** REQ-006, REQ-008, REQ-011, REQ-012

### US-032 - Recalculate Readiness Automatically After Relevant Changes
**As a** Reviewer  
**I want** application readiness to update automatically when documents or statuses change  
**So that** the displayed readiness result is always current

**Acceptance Criteria:**
- **Given** a relevant event occurs such as document upload, validation, expiry, waiver approval, or override, **when** processing completes, **then** the system shall recalculate application completeness and readiness.
- **Given** all mandatory conditions are satisfied, **when** recalculation runs, **then** the application may move to Ready for Review according to workflow rules.
- **Given** a previously ready application becomes incomplete due to invalidation, expiry, or rule change action, **when** recalculation runs, **then** the system shall remove or downgrade readiness status according to policy.
- **Given** recalculation fails due to a technical issue, **when** the failure is detected, **then** the system shall preserve the last known status, log the error, and surface the need for retry or support intervention.
- **Given** readiness is recalculated, **when** the result is displayed, **then** the user shall be able to see the factors contributing to the current status.

**Priority:** High  
**Traces to:** REQ-004, REQ-005, REQ-007, REQ-010, REQ-011

### US-033 - Protect Sensitive Applicant Data
**As a** Security Officer  
**I want** access to applicant and document data restricted and monitored  
**So that** sensitive banking information is protected

**Acceptance Criteria:**
- **Given** role-based permissions are defined, **when** a user accesses applications, documents, communications, summaries, or reports, **then** the system shall enforce access based on role, branch, and assigned scope.
- **Given** sensitive personally identifiable information is displayed, **when** the user lacks elevated need-to-know privileges, **then** the system shall mask configured fields such as identity numbers and contact details where policy requires.
- **Given** a user downloads or views sensitive documents, **when** the action occurs, **then** the system shall log the access event.
- **Given** a session is idle or authentication expires, **when** timeout rules are met, **then** the system shall require re-authentication according to security policy.
- **Given** an unauthorized user attempts direct access to an application or document resource, **when** the request is evaluated, **then** the system shall deny access without leaking protected data.

**Priority:** High  
**Traces to:** REQ-003, REQ-012, REQ-013, BR-009

### US-034 - Export Operational Reports
**As a** Operations Analyst  
**I want** exportable reports on application and document processing status  
**So that** I can perform offline analysis and management reporting

**Acceptance Criteria:**
- **Given** I am authorized to export data, **when** I request an export for a filtered report, **then** the system shall generate a file containing only records within my access scope and selected filters.
- **Given** report output includes sensitive fields, **when** export policy requires restriction or masking, **then** the system shall apply those controls in the generated file.
- **Given** a large export is requested, **when** processing takes time, **then** the system shall provide asynchronous generation with status indication or notification when ready.
- **Given** an export completes, **when** the file is made available, **then** the system shall log requester, filters, timestamp, and file format.
- **Given** I lack export permission, **when** I attempt to export a report, **then** the system shall deny the action.

**Priority:** Medium  
**Traces to:** REQ-006, REQ-008, REQ-011, REQ-012, REQ-013

### US-035 - Maintain Reference Data for Controlled Operations
**As a** System Administrator  
**I want** to manage controlled reference data used by the application  
**So that** operational values remain accurate and standardized

**Acceptance Criteria:**
- **Given** I am authorized to administer reference data, **when** I manage values such as loan products, branches, employment types, document types, reminder templates, invalid reason codes, or status mappings, **then** the system shall allow create, update, activate, and retire actions subject to governance rules.
- **Given** a reference value is in active use by existing records, **when** I attempt to delete it, **then** the system shall prevent destructive deletion and support retirement/inactivation instead.
- **Given** a new or changed reference value is activated, **when** relevant screens or processes load, **then** the updated value shall be available for future use according to effective-date rules.
- **Given** invalid or duplicate reference data is entered, **when** I save the record, **then** the system shall reject it with a meaningful validation message.
- **Given** reference data changes are made, **when** audit history is reviewed, **then** the system shall show the actor, change type, old value, new value, and timestamp.

**Priority:** Medium  
**Traces to:** REQ-002, REQ-005, REQ-009, REQ-012, REQ-013

## User Story Traceability Notes
- Stories covering AI assistance must retain human review checkpoints and auditable prompt/response linkage.
- Stories affecting readiness must align to the rule that missing mandatory documents prevent Ready for Review unless an approved waiver/override exists.
- Stories involving exports, reports, dashboards, and search must enforce role- and scope-based visibility.- Stories covering reference/configuration changes must preserve auditability and avoid destructive impacts on historical transactional records.
- Stories involving security, access control, and document access must align with least-privilege, data masking, and audit logging requirements.
- Stories involving asynchronous processing or AI assistance must expose user-visible status and failure handling.

## Assumptions
- A single application may have one primary applicant for the initial release, with co-applicant support deferred unless captured as an extension.
- Required document rules are configurable and may vary by loan product, employment type, and branch/business policy.
- AI-generated content is advisory and cannot finalize readiness, validation, or customer communication without human review where policy requires.
- Users operate within branch/role-based access scopes and may only view or act on records permitted by their authorization profile.
- Document files are stored in an approved secure repository, while the application maintains metadata, status, and audit references.
- Reminder delivery may be initiated from the application, but downstream delivery confirmation depends on integrated channels where available.
- “Ready for Review” is a controlled status that requires mandatory checklist satisfaction or an approved override/waiver with audit trail.

## Out of Scope
- Credit underwriting decisioning and sanction approval workflows.
- Core banking loan account creation and disbursement processing.
- Full OCR-based extraction quality assurance beyond lightweight AI-assisted summarization/classification support.
- Customer self-service portal for direct applicant uploads unless specified in a later phase.
- Physical document warehouse logistics and courier tracking.
- Multi-language content generation beyond configured templates and supported prompt policies for the initial release.

## Story Grouping by Epic

### Epic E1 - Application Intake and Checklist Setup
- US-001 Create Loan Application
- US-002 Generate Application Reference
- US-003 Determine Required Document Checklist
- US-004 View Application Summary

### Epic E2 - Document Registration and Validation
- US-005 Register Received Document
- US-006 Upload and Version Documents
- US-007 Validate Submitted Documents
- US-008 Capture Validation Remarks
- US-009 Track Document Completeness
- US-010 Mark Re-Submission Required

### Epic E3 - Missing Document Management and Readiness
- US-011 Identify Missing Documents
- US-012 View Completeness Indicators
- US-013 Prevent Premature Ready for Review
- US-014 Record Waiver or Override
- US-015 Generate Readiness Summary

### Epic E4 - Triage, Assignment, and Operational Tracking
- US-016 View Triage Queue
- US-017 Prioritize Applications Requiring Action
- US-018 Assign Application Owner
- US-019 Reassign Application Owner
- US-020 Track Application Status History
- US-021 Manage Worklists by Branch/Role

### Epic E5 - Reminders and Communications
- US-022 Draft Reminder Communication
- US-023 Review and Send Reminder
- US-024 Track Reminder History
- US-025 Escalate Overdue Missing Documents

### Epic E6 - AI Assistance and Reviewer Support
- US-026 AI Summarize Document Completeness
- US-027 Review AI Outputs
- US-028 Trace AI Prompt and Response History
- US-029 AI-Assisted Document Classification Review

### Epic E7 - Search, Reporting, Security, and Administration
- US-030 Search and Filter Applications
- US-031 View Operational Dashboard
- US-032 Audit Application and Document Changes
- US-033 Enforce Role-Based Access Control
- US-034 Export Operational Reports
- US-035 Maintain Reference Data for Controlled Operations

## Story Coverage Matrix

| Epic | Coverage Intent | Primary Personas |
|---|---|---|
| E1 | Intake creation, reference generation, required checklist derivation | Loan Officer |
| E2 | Document receipt, upload, versioning, validation, remarks, completeness | Loan Officer, Operations User, Reviewer |
| E3 | Missing document detection, readiness control, waiver handling, summary generation | Loan Officer, Reviewer, Operations User |
| E4 | Queue management, prioritization, assignment, ownership, lifecycle tracking | Operations User, Branch Manager, Loan Officer |
| E5 | Reminder drafting, review, sending, history, escalation | Relationship Manager, Loan Officer, Operations User |
| E6 | AI-assisted summary/classification with human oversight and traceability | Reviewer, Relationship Manager, Operations User |
| E7 | Search, dashboarding, audit, access control, exports, administration | Operations Analyst, System Administrator, Compliance Officer |

## Persona-to-Story Highlights

### Loan Officer
- Creates and updates applications.
- Registers and uploads documents.
- Monitors missing items and readiness.
- Coordinates customer follow-up and resubmissions.

### Operations User
- Works triage queues and prioritizes cases.
- Assigns/reassigns owners.
- Reviews validation states and overdue cases.
- Supports controlled progression toward review readiness.

### Relationship Manager
- Uses AI-assisted drafts for customer reminders.
- Reviews and sends approved communications.
- Tracks reminder cadence and customer follow-up activity.

### Reviewer
- Evaluates readiness summaries and document validation outcomes.
- Reviews AI-generated summaries/classifications before relying on them.
- Confirms that readiness controls and waiver rules are satisfied.

### Branch Manager
- Monitors queue aging, ownership, and branch throughput.
- Rebalances workload through controlled reassignment.
- Reviews escalations and operational bottlenecks.

### Operations Analyst
- Uses dashboards, searches, and exports for reporting.
- Monitors trends in completeness, aging, and exceptions.
- Produces offline analysis within permitted data scope.

### Compliance Officer
- Reviews audit trails and access logs.
- Verifies policy adherence for exports, access, and change history.
- Investigates unauthorized or unusual activity.

### System Administrator
- Maintains controlled reference data and status mappings.
- Supports role/access configuration through governed processes.
- Ensures operational values remain standardized and effective-dated.

## End-to-End User Journey Summary

### Journey 1 - Intake to Checklist
1. Loan Officer creates a retail loan application.
2. System generates a unique application reference.
3. System determines required documents from configured rules.
4. User views the application summary and initial completeness state.

### Journey 2 - Document Collection and Validation
1. User registers received documents and uploads files.
2. System classifies or associates document types.
3. Validator reviews documents against quality and policy rules.
4. Invalid or missing items are flagged for follow-up.
5. Completeness indicators update in real time.

### Journey 3 - Ownership and Triage
1. Operations User views triage queue.
2. Cases are prioritized by age, missing items, and urgency.
3. Applications are assigned or reassigned to owners.
4. Status history and worklists guide daily operations.

### Journey 4 - Reminders and Resolution
1. Relationship Manager or Loan Officer drafts reminder content.
2. AI may suggest a reminder based on missing documents.
3. User reviews and sends the communication.
4. Reminder history is tracked.
5. Overdue items may be escalated.

### Journey 5 - Readiness and Review Support
1. System identifies all missing, invalid, expired, and pending items.
2. AI may generate a completeness summary for reviewer assistance.
3. Human user reviews AI output and underlying evidence.
4. Application may be marked Ready for Review only when rules are satisfied or a waiver exists.
5. Audit trail preserves all status, validation, and override events.

### Journey 6 - Reporting, Audit, and Administration
1. Authorized users search operational records and view dashboards.
2. Analysts export filtered reports within policy constraints.
3. Compliance reviews audit logs and access history.
4. Administrators maintain controlled reference data without breaking historical records.ed on configurable rules such as oldest pending item, approaching SLA breach, missing mandatory documents, and high-value loan amount.

7. **Ownership Assignment**
   - The system shall allow Operations Users and Branch Managers to assign or reassign an application to an owner and capture assignment history with timestamp and actor identity.
   - The system shall support branch-level workload balancing and prevent unauthorized reassignment.

8. **Customer Reminder Management**
   - The system shall allow users to draft, review, and send reminders for missing or invalid documents through approved communication channels.
   - The system may generate AI-assisted reminder drafts using current missing-document context, but final send action shall require human review and approval.

9. **Readiness Summary**
   - The system shall provide a readiness summary showing required documents, received documents, validation outcomes, pending issues, exceptions, and overall recommendation.
   - The system may generate an AI-assisted completeness summary for reviewer support, but readiness decisioning shall remain a human-controlled action.

10. **Status Tracking and Auditability**
    - The system shall track application lifecycle states such as Draft, In Progress, Pending Documents, Ready for Review, Under Review, On Hold, and Closed.
    - The system shall maintain a complete audit trail of application updates, document status changes, assignments, reminder actions, and overrides.

11. **Search, Dashboard, and Reporting**
    - The system shall provide search and dashboards for operational monitoring of application aging, missing documents, owner queues, validation outcomes, and readiness trends.
    - The system shall allow authorized users to export filtered operational reports subject to access controls and audit logging.

12. **Reference Data Administration**
    - The system shall allow System Administrators to maintain controlled reference data for loan products, document types, checklist rules, statuses, validation outcomes, and reminder templates.
    - The system shall preserve historical integrity through effective dating/versioned reference data changes.

### Non-Functional Requirements (02_non_functional_requirements.md)
- Security: RBAC, audit logging, least privilege, encryption in transit and at rest.
- Performance: common search <3 sec for 95th percentile under expected hackathon load; checklist recompute <2 sec for standard applications.
- Availability: application usable during business hours with backup/restore for demoable resilience.
- Explainability: AI-generated summaries/reminders must be labeled as AI-assisted and reviewable before action.
- Maintainability: modular services/components and configuration-driven checklist/rules.
- Data Integrity: immutable audit history, no destructive overwrite of document versions.
- Usability: clear work queues, visible completeness indicators, and low-friction intake/upload flows.
- Compliance: export logging, access logging, retention alignment, manual override traceability.

## Story Writing Conventions
- IDs use format `US-###`.
- Each story includes: title, persona, goal, benefit, priority, dependencies, acceptance criteria, business rules, edge/error cases.
- Priorities use: Must, Should, Could.
- Acceptance criteria should be testable and implementation-ready.
- Stories should support traceability to requirements.

## Epic List
- EPIC-INTAKE: Application Intake & Checklist Initiation
- EPIC-DOCS: Document Registration, Upload & Validation
- EPIC-TRIAGE: Queue, Prioritization & Ownership
- EPIC-COMMS: Reminder Drafting & Communication Tracking
- EPIC-REVIEW: Readiness Summary & Review Support
- EPIC-REPORT: Search, Dashboard & Reporting
- EPIC-ADMIN: Reference Data & Controlled Configuration
- EPIC-AUDIT: Auditability, Security & Compliance

## User Stories

### US-001 Create Loan Application
- **Epic:** EPIC-INTAKE
- **Persona:** Loan Officer
- **Goal:** Create a retail loan application record.
- **Benefit:** Start document tracking and processing for a customer.
- **Priority:** Must
- **Traceability:** FR-1, FR-10
- **Dependencies:** None
- **Acceptance Criteria:**
  1. User can create an application by entering applicant name, loan product, requested amount, employment type, contact number, branch, and intake date.
  2. System generates a unique application reference upon successful save.
  3. New application is stored with initial lifecycle status `Draft` or `In Progress` according to configured workflow.
  4. Mandatory field validation prevents save when required data is missing.
  5. Created record displays created timestamp and creator identity.
- **Business Rules:**
  - Application reference must be unique and non-editable.
  - Requested amount must be greater than zero.
  - Intake date cannot be in the future unless explicitly allowed by configuration.
- **Edge/Error Cases:**
  - Duplicate applicant names are allowed; uniqueness is based on application reference.
  - Session timeout during entry must not create a partial committed record.

### US-002 Generate Required Document Checklist
- **Epic:** EPIC-INTAKE
- **Persona:** Loan Officer
- **Goal:** Automatically determine required documents for an application.
- **Benefit:** Ensure document collection starts with the correct checklist.
- **Priority:** Must
- **Traceability:** FR-2, FR-4, FR-12
- **Dependencies:** US-001
- **Acceptance Criteria:**
  1. After application creation, system generates a required checklist based on loan product, employment type, and configured rules.
  2. Checklist displays document categories, mandatory/optional flag, minimum required count if applicable, and current receipt status.
  3. When key profile attributes affecting requirements change, system recomputes the checklist and preserves history of requirement changes.
  4. User can view which items are still missing immediately after checklist generation.
  5. Rule evaluation source/version is captured for audit/reference.
- **Business Rules:**
  - Checklist derivation must be configuration-driven, not hardcoded.
  - Historical submissions must not be deleted when checklist rules change.
  - Optional documents shall not block readiness unless explicitly promoted by rule or override.
- **Edge/Error Cases:**
  - If no checklist rule matches, system must flag the application for manual review rather than marking it complete.
  - If multiple rules conflict, configured precedence must determine the resulting checklist and log the outcome.

### US-003 Register Uploaded Documents
- **Epic:** EPIC-DOCS
- **Persona:** Loan Officer
- **Goal:** Register documents received from the customer and upload associated files.
- **Benefit:** Maintain an accurate record of submissions for validation and completeness tracking.
- **Priority:** Must
- **Traceability:** FR-3, FR-10
- **Dependencies:** US-001, US-002
- **Acceptance Criteria:**
  1. User can register a document against an application with document type, received date, source, file name, and optional remarks.
  2. User can upload one or more files for a document type in the same interaction or as subsequent versions.
  3. System stores uploader identity, upload timestamp, version number, and initial validation status.
  4. Existing document submissions are preserved and visible in version history.
  5. Completeness indicators refresh after successful registration.
- **Business Rules:**
  - Supported file types and size limits must be enforced by configuration.
  - New uploads create new document/version records and must not overwrite prior files.
  - Received date cannot be after the upload date when configuration disallows future-dated receipts.
- **Edge/Error Cases:**
  - Upload failure for one file in a multi-file submission must clearly indicate which file failed.
  - Duplicate uploads may be allowed but must remain distinguishable by version/timestamp.

### US-004 Identify Missing and Incomplete Documents
- **Epic:** EPIC-DOCS
- **Persona:** Loan Officer
- **Goal:** See which required documents are missing, partial, expired, invalid, or pending verification.
- **Benefit:** Take timely action to complete the file before review.
- **Priority:** Must
- **Traceability:** FR-4, FR-9
- **Dependencies:** US-002, US-003
- **Acceptance Criteria:**
  1. System compares required checklist items against registered documents and displays status per item.
  2. Application-level completeness indicator updates in near real time after upload, validation, or rule change.
  3. User can distinguish among `Missing`, `Partially Received`, `Pending Review`, `Invalid`, `Expired`, and `Complete` states.
  4. Missing or non-complete items are highlighted in the application summary.
  5. A readiness-blocking count is shown for mandatory unresolved items.
- **Business Rules:**
  - A required item is not `Complete` until minimum quantity and validation conditions are satisfied.
  - Expired documents count as unresolved until replaced or explicitly waived.
  - Category status must roll up from the latest effective document outcomes.
- **Edge/Error Cases:**
  - If checklist recomputation adds a new mandatory item after prior completeness, the application must return to a non-ready state.
  - If multiple document versions exist with mixed outcomes, the effective status must follow configured precedence.

### US-005 Validate Submitted Documents
- **Epic:** EPIC-DOCS
- **Persona:** Operations User
- **Goal:** Validate each submitted document against business quality and policy rules.
- **Benefit:** Prevent incomplete or unusable files from progressing to review.
- **Priority:** Must
- **Traceability:** FR-5, FR-10
- **Dependencies:** US-003
- **Acceptance Criteria:**
  1. Authorized user can mark a document version as `Valid`, `Invalid`, `Pending Review`, or `Re-Submission Required`.
  2. User can capture validation remarks, and remarks are mandatory for any non-`Valid` outcome.
  3. Validation screen shows key metadata and preview/access to the uploaded file where available.
  4. Validation action updates document and checklist status immediately.
  5. Validation history captures actor, timestamp, prior status, new status, and remarks.
- **Business Rules:**
  - Validation permissions must be role-restricted.
  - A later document version may supersede an earlier invalid version according to configured precedence.
  - Name mismatch, illegibility, stale date, and unsupported content are valid rejection reasons.
- **Edge/Error Cases:**
  - User without permission must be blocked from changing validation status.
  - If file preview is unavailable, user must still be able to record a controlled status with remark.
  - Concurrent validation attempts must avoid silent overwrite.

### US-006 View Triage Queue
- **Epic:** EPIC-TRIAGE
- **Persona:** Operations User
- **Goal:** View a prioritized queue of applications needing action.
- **Benefit:** Focus work on the most urgent and overdue cases.
- **Priority:** Must
- **Traceability:** FR-6, FR-11
- **Dependencies:** US-001, US-004, US-005
- **Acceptance Criteria:**
  1. User can view a queue of applications with columns for application reference, applicant name, product, branch, owner, age, completeness state, and current lifecycle status.
  2. Queue supports filters by product, branch, owner, status, completeness state, and age range.
  3. Queue default sort prioritizes cases using configured urgency criteria.
  4. User can open an application from the queue to inspect details.
  5. Queue refresh reflects recent assignment, validation, and reminder activity.
- **Business Rules:**
  - Prioritization logic must be configuration-driven and explainable at a summary level.
  - Users should only see applications within their authorized scope.
  - Aging should be calculated from configured milestone date.
- **Edge/Error Cases:**
  - Empty-result filters must show a clear no-results state.
  - If priority factors are unavailable for a case, fallback ordering must still place the case deterministically.

### US-007 Assign or Reassign Application Owner
- **Epic:** EPIC-TRIAGE
- **Persona:** Operations User
- **Goal:** Assign an application to a responsible owner or reassign it when workload changes.
- **Benefit:** Maintain accountability and balanced case handling.
- **Priority:** Must
- **Traceability:** FR-7, FR-10
- **Dependencies:** US-006
- **Acceptance Criteria:**
  1. Authorized user can assign an unowned application to an eligible owner.
  2. Authorized user can reassign an application from one owner to another with a required reason when configured.
  3. System records assignment history including actor, prior owner, new owner, timestamp, and reason.
  4. Current owner is visible in queue and application detail views.
  5. Unauthorized users cannot assign or reassign applications outside permitted scope.
- **Business Rules:**
  - Eligible owners must belong to allowed branch/team scope unless override authority exists.
  - Reassignment reasons may be mandatory for workload balancing, escalation, or absence coverage.
  - Assignment changes must be auditable and non-destructive.
- **Edge/Error Cases:**
  - Attempting to assign to an inactive user must be blocked.
  - Concurrent reassignment attempts must surface a conflict or latest-known-state warning.

### US-008 Draft AI-Assisted Customer Reminder
- **Epic:** EPIC-COMMS
- **Persona:** Relationship Manager
- **Goal:** Generate a reminder draft listing missing or invalid documents.
- **Benefit:** Speed up customer follow-up while keeping messaging relevant to application status.
- **Priority:** Should
- **Traceability:** FR-8, NFR-Explainability
- **Dependencies:** US-004
- **Acceptance Criteria:**
  1. User can request an AI-assisted reminder draft for an application with unresolved checklist items.
  2. Draft includes application context such as applicant name, missing/invalid items, and requested action without exposing internal-only notes.
  3. AI-generated content is clearly labeled as suggested draft content.
  4. User can edit or discard the draft before send.
  5. System stores prompt/context reference and generated output for audit where policy requires.
- **Business Rules:**
  - AI assistance must not automatically send communications.
  - Draft generation must use only approved data fields.
  - Internal risk notes, validation remarks intended for staff, and restricted data must be excluded from customer-facing drafts.
- **Edge/Error Cases:**
  - If AI generation fails or times out, user must be able to create a manual reminder.
  - If there are no unresolved items, system should prevent unnecessary reminder drafting or warn the user.

### US-009 Send Reminder and Track Communication History
- **Epic:** EPIC-COMMS
- **Persona:** Relationship Manager
- **Goal:** Send approved reminders and retain communication history.
- **Benefit:** Maintain follow-up cadence and evidence of customer outreach.
- **Priority:** Must
- **Traceability:** FR-8, FR-10
- **Dependencies:** US-008
- **Acceptance Criteria:**
  1. User can review, edit, and send a reminder through an approved channel placeholder or integrated channel.
  2. Sent reminder record stores channel, recipient, content snapshot, sender, timestamp, and related application.
  3. Application view displays reminder history in chronological order.
  4. System can show last reminder date and reminder count for queue/reporting use.
  5. Failed send attempts are recorded with status and error detail visible to authorized users.
- **Business Rules:**
  - Final send requires explicit human action.
  - Reminder history must be immutable once sent, except for system-generated delivery updates.
  - Approved channels must be configuration-driven.
- **Edge/Error Cases:**
  - Sending must be blocked when no valid customer contact is available for the selected channel.
  - Duplicate sends within a configured cooldown window may warn or require confirmation.

### US-010 Generate Readiness Summary
- **Epic:** EPIC-REVIEW
- **Persona:** Reviewer
- **Goal:** View a consolidated summary of application completeness and outstanding issues.
- **Benefit:** Reduce time spent assessing whether a file is ready for review.
- **Priority:** Must
- **Traceability:** FR-9, FR-10
- **Dependencies:** US-004, US-005, US-009
- **Acceptance Criteria:**
  1. System displays a readiness summary showing required items, received items, validation outcomes, pending issues, expired items, waivers, and current recommendation.
  2. Summary indicates which unresolved items are readiness-blocking.
  3. Reviewer can drill down from summary to underlying document details and history.
  4. Summary refreshes when document validation, checklist rules, or waiver status changes.
  5. Summary is available in UI and optionally exportable/printable according to permissions.
- **Business Rules:**
  - Recommendation is advisory and does not replace human decision.
  - Only effective/latest relevant document outcomes should influence current readiness.
  - Waived items must be visibly distinguished from satisfied items.
- **Edge/Error Cases:**
  - If underlying document data is incomplete or unavailable, summary must indicate data-quality limitations.
  - If application has no generated checklist, summary must not imply readiness.

### US-011 Produce AI-Assisted Completeness Summary
- **Epic:** EPIC-REVIEW
- **Persona:** Reviewer
- **Goal:** Receive an AI-assisted narrative summary of completeness and issues.
- **Benefit:** Speed up review preparation while preserving human control.
- **Priority:** Should
- **Traceability:** FR-9, NFR-Explainability
- **Dependencies:** US-010
- **Acceptance Criteria:**
  1. User can request an AI-assisted narrative summary for an application.
  2. Generated summary references missing, invalid, expired, pending, and waived items based on current structured data.
  3. Output is labeled as AI-assisted and includes a timestamp or generation marker.
  4. Reviewer can compare the narrative against underlying structured evidence in the same workflow.
  5. Generated summary and context reference are retained for audit where policy requires.
- **Business Rules:**
  - AI summary must not independently mark an application ready.
  - Generation should rely on approved structured facts rather than unrestricted free-form inference.
  - Human users remain accountable for final readiness decisions.
- **Edge/Error Cases:**
  - If structured data is contradictory, system should warn that the AI summary may be unreliable.
  - If AI service is unavailable, user must still access the structured readiness summary.

### US-012 Mark Application Ready for Review
- **Epic:** EPIC-REVIEW
- **Persona:** Reviewer
- **Goal:** Change application status to Ready for Review when all gating conditions are satisfied.
- **Benefit:** Ensure only sufficiently complete applications progress.
- **Priority:** Must
- **Traceability:** FR-9, FR-10
- **Dependencies:** US-010, US-011
- **Acceptance Criteria:**
  1. Authorized user can mark an application as `Ready for Review` only when no mandatory unresolved items remain or approved waivers exist.
  2. Status change records actor, timestamp, prior status, new status, and any required remarks.
  3. System prevents readiness transition when blocking conditions are present and explains why.
  4. Ready status is visible in queue, application detail, and audit history.
  5. If a subsequent checklist or validation change introduces a blocking issue, system can revert or flag readiness according to configured control.
- **Business Rules:**
  - Readiness gating rules must be deterministic and auditable.
  - Override or waiver authority must be role-based.
  - A status change to `Ready for Review` does not imply approval of the loan.
- **Edge/Error Cases:**
  - Unauthorized users must not be able to perform the transition.
  - If required waiver documentation is missing, readiness must be blocked even if an override was attempted.

### US-013 Search Applications and View Operational Dashboard
- **Epic:** EPIC-REPORT
- **Persona:** Operations Analyst
- **Goal:** Search applications and view aggregate operational indicators.
- **Benefit:** Monitor throughput, aging, completeness, and bottlenecks.
- **Priority:** Must
- **Traceability:** FR-11
- **Dependencies:** US-006, US-010, US-012
- **Acceptance Criteria:**
  1. Authorized user can search applications by reference, applicant name, product, branch, owner, status, date range, and completeness state.
  2. Dashboard shows counts and trends for in-progress applications, missing documents, overdue cases, ready-for-review cases, and validation outcomes.
  3. User can drill from dashboard metrics to filtered result sets where applicable.
  4. Search results and dashboard data reflect role-based data scope.
  5. Common searches perform within stated non-functional targets under expected load.
- **Business Rules:**
  - Dashboard metrics must be based on defined calculation logic and refresh cadence.
  - Personally identifiable information displayed in aggregate views should be minimized to operational need.
  - Saved filters may be user-specific if supported.
- **Edge/Error Cases:**
  - Invalid search criteria combinations must return friendly validation guidance.
  - If trend data is unavailable for a period, system should show a partial-data indicator.

### US-014 Export Operational Report
- **Epic:** EPIC-REPORT
- **Persona:** Operations Analyst
- **Goal:** Export filtered application/report data for offline analysis.
- **Benefit:** Support operational review, management reporting, and audit preparation.
- **Priority:** Should
- **Traceability:** FR-11, NFR-Compliance
- **Dependencies:** US-013
- **Acceptance Criteria:**
  1. Authorized user can export filtered result sets to an approved file format such as CSV or XLSX.
  2. Export respects the same filters and data-scope restrictions as the on-screen view.
  3. System logs export actor, timestamp, filter context, and export type.
  4. Exported file contains defined columns in a consistent order.
  5. If export volume exceeds configured thresholds, system warns, limits, or processes asynchronously.
- **Business Rules:**
  - Export permissions must be role-based.
  - Sensitive fields may be masked or excluded based on policy.
  - Export events must be auditable for compliance review.
- **Edge/Error Cases:**
  - Unauthorized export attempts must be blocked and logged where required.
  - Empty exports should either be prevented with warning or produce a file with headers only based on configuration.

### US-015 Maintain Reference Data and Checklist Rules
- **Epic:** EPIC-ADMIN
- **Persona:** System Administrator
- **Goal:** Manage controlled reference data and checklist rule configuration.
- **Benefit:** Keep the application adaptable without code changes while preserving historical integrity.
- **Priority:** Must
- **Traceability:** FR-12, FR-2
- **Dependencies:** US-002
- **Acceptance Criteria:**
  1. Authorized administrator can create, update, activate, deactivate, and effective-date reference values for loan products, document types, statuses, validation outcomes, reminder templates, and checklist rules.
  2. Historical records continue to reference prior effective values without retroactive corruption.
  3. Rule changes are versioned and attributable to the acting administrator.
  4. System validates configuration completeness before activation of dependent rules.
  5. Checklist generation uses only active/effective configuration for the evaluation date.
- **Business Rules:**
  - Reference data changes must be auditable.
  - Inactive values should not be selectable for new records unless specifically allowed for transition handling.
  - Effective dating must prevent overlapping active rule ambiguity where disallowed.
- **Edge/Error Cases:**
  - Attempting to deactivate a value still required by active configuration should warn or block according to dependency policy.
  - Invalid rule configuration must not be publishable.

### US-016 Review Audit Trail and Access History
- **Epic:** EPIC-AUDIT
- **Persona:** Compliance Officer
- **Goal:** Inspect application activity, access logs, and change history.
- **Benefit:** Support investigations, control validation, and regulatory accountability.
- **Priority:** Must
- **Traceability:** FR-10, NFR-Security, NFR-Compliance
- **Dependencies:** US-001, US-003, US-007, US-009, US-012, US-014, US-015
- **Acceptance Criteria:**
  1. Authorized user can view chronological audit history for an application including creation, updates, uploads, validations, assignments, reminders, status changes, exports, and overrides.
  2. Authorized user can search access/activity logs by user, date range, action type, and application reference where relevant.
  3. Audit entries show actor, action, timestamp, affected entity, and before/after values or summary where applicable.
  4. Audit data is read-only to end users.
  5. Access to audit and log views is restricted to authorized roles.
- **Business Rules:**
  - Audit records must be append-only and tamper-evident within the solution constraints.
  - Export and privileged access events must be logged.
  - Sensitive values in logs may be masked according to policy.
- **Edge/Error Cases:**
  - If some historical events predate a feature rollout, the system should indicate unavailable history rather than implying no activity.
  - Excessively broad log searches may require pagination or date narrowing.

## Additional Story Candidates / Backlog Enhancements

### US-017 Capture Waiver for Missing Document
- **Epic:** EPIC-REVIEW
- **Persona:** Reviewer
- **Goal:** Record an approved waiver for a missing or non-standard document requirement.
- **Benefit:** Allow controlled progression of exceptional cases without losing accountability.
- **Priority:** Should
- **Traceability:** FR-9, FR-10
- **Dependencies:** US-010, US-012, US-016
- **Acceptance Criteria:**
  1. Authorized user can create a waiver against a specific checklist item with reason, approver, effective date, and remarks.
  2. Waived items are visibly marked in the readiness summary and excluded from blocking counts according to rule.
  3. Waiver creation and any later revocation are captured in audit history.
  4. System enforces approval authority rules before waiver becomes effective.
  5. Expired or revoked waivers immediately affect readiness calculations.
- **Business Rules:**
  - Waivers must be item-specific and not silently apply to unrelated requirements.
  - Certain document types may be non-waivable by policy.
  - Waiver evidence or approver remark may be mandatory.
- **Edge/Error Cases:**
  - User lacking waiver authority must not be able to activate a waiver.
  - If a waived item later receives a valid document, the system should retain waiver history but prefer actual satisfaction for current status.

### US-018 Escalate Overdue Application
- **Epic:** EPIC-TRIAGE
- **Persona:** Branch Manager
- **Goal:** Escalate applications that remain unresolved beyond acceptable aging thresholds.
- **Benefit:** Reduce queue stagnation and improve SLA adherence.
- **Priority:** Should
- **Traceability:** FR-6, FR-7, FR-10
- **Dependencies:** US-006, US-007, US-009
- **Acceptance Criteria:**
  1. Authorized user can flag an application as escalated when age or risk conditions justify intervention.
  2. Escalation captures reason, actor, timestamp, and target team/person where applicable.
  3. Escalated state is visible in queue and application detail views.
  4. Escalation can trigger reassignment or priority boost according to configuration.
  5. Escalation and resolution events are audited.
- **Business Rules:**
  - Escalation thresholds may be configuration-driven by product or branch.
  - Escalation does not bypass mandatory readiness controls.
  - Only authorized managerial roles may perform certain escalation actions.
- **Edge/Error Cases:**
  - Repeated escalations on the same case should warn or require additional reason.
  - Closed applications must not be escalatable.

### US-019 Track Branch Workload Balance
- **Epic:** EPIC-TRIAGE
- **Persona:** Branch Manager
- **Goal:** View workload distribution across owners in the branch.
- **Benefit:** Rebalance assignments to avoid bottlenecks and uneven queue aging.
- **Priority:** Could
- **Traceability:** FR-7, FR-11
- **Dependencies:** US-006, US-007, US-013
- **Acceptance Criteria:**
  1. Manager can view counts of assigned applications by owner, status, age bucket, and completeness state.
  2. Workload view highlights overloaded or underutilized owners based on configurable thresholds.
  3. Manager can navigate from workload view to filtered owner-specific queues.
  4. Metrics refresh according to dashboard data cadence.
  5. Data shown is restricted to branch/team scope.
- **Business Rules:**
  - Thresholds for workload alerts should be configurable.
  - Workload metrics are advisory and do not automatically reassign cases.
  - Cross-branch visibility requires explicit permission.
- **Edge/Error Cases:**
  - Owners with zero active cases should still appear if configuration includes inactive workload rows.
  - Missing branch mapping for a user should exclude or flag records instead of misattributing them.

### US-020 Maintain Reminder Templates
- **Epic:** EPIC-ADMIN
- **Persona:** System Administrator
- **Goal:** Manage approved reminder templates for manual and AI-assisted drafting.
- **Benefit:** Improve consistency, compliance, and communication efficiency.
- **Priority:** Could
- **Traceability:** FR-8, FR-12
- **Dependencies:** US-008, US-015
- **Acceptance Criteria:**
  1. Authorized administrator can create and version reminder templates by language, channel, product, and scenario.
  2. Templates support placeholders for approved fields such as applicant name, application reference, and missing document list.
  3. Inactive templates are unavailable for new draft generation.
  4. Template changes preserve prior sent-message snapshots.
  5. AI-assisted drafting can optionally use a selected template as tone/structure guidance.
- **Business Rules:**
  - Template placeholders must be validated against an approved field catalog.
  - Customer-facing templates must exclude internal-only data elements.
  - Effective dating/versioning must support historical traceability.
- **Edge/Error Cases:**
  - Invalid or unresolved placeholders must block template activation.
  - Deleting a template in use should be disallowed; deactivation should be used instead.

## Story-to-Requirement Traceability Matrix

| Requirement ID | Covered By User Stories |
|---|---|
| FR-1 | US-001 |
| FR-2 | US-002, US-015 |
| FR-3 | US-003 |
| FR-4 | US-002, US-004 |
| FR-5 | US-005 |
| FR-6 | US-006, US-018 |
| FR-7 | US-007, US-018, US-019 |
| FR-8 | US-008, US-009, US-020 |
| FR-9 | US-004, US-010, US-011, US-012, US-017 |
| FR-10 | US-001, US-003, US-005, US-007, US-009, US-010, US-012, US-016, US-017, US-018 |
| FR-11 | US-006, US-013, US-014, US-019 |
| FR-12 | US-002, US-015, US-020 |

## Story Coverage Notes
- Core MVP stories are US-001 through US-016.
- AI-assisted functionality is intentionally advisory in US-008 and US-011, with mandatory human review before external communication or readiness transition.
- Administrative and audit controls support configuration-driven behavior and compliance expectations.
- Backlog enhancements US-017 through US-020 add exception handling, escalation, workload balancing, and templating depth for production-readiness.

## Assumptions and Open Questions

### Assumptions
- Loan products in scope are retail products such as home loan, personal loan, and vehicle loan, with home loan used as the primary example.
- Customer communication sending may be implemented as a demo-safe placeholder if a live channel integration is unavailable.
- AI assistance uses curated application/checklist context and does not make final operational decisions.
- One application primarily represents a single applicant in the hackathon scope, though co-applicant support may be added later.
- Reference data and checklist rules are maintained inside the solution rather than externalized to an enterprise rules engine for the hackathon build.

### Open Questions
- Are co-applicant and guarantor document requirements in scope for MVP or post-MVP?
- Should reminder channels include SMS/email integration in the working demo, or is a logged send action sufficient?
- What specific waiver approval hierarchy is required for different document types or loan amounts?
- What retention period and masking policy must apply to exported reports and audit logs?
- Are branch-level access boundaries strict, or can certain operations roles view cross-branch queues?- Should AI suggestions be retained as part of the audit trail, and if so, for how long and with what explainability metadata?
- Is multilingual customer communication required beyond English and one regional language for the initial release?
- Must the readiness summary align to an existing bank credit-review template or can the solution define a new lightweight format?
- What level of maker-checker separation is mandatory for template administration, waivers, and final readiness marking?### Risks, Dependencies, and Notes by Story

| Story ID | Key Dependencies | Primary Risks | Notes |
|---|---|---|---|
| US-001 | Product master, branch/user master, application ID generation | Duplicate intake, incomplete applicant data | Foundation story for all downstream workflows |
| US-002 | Checklist rules engine, product/applicant profile metadata | Incorrect checklist determination causing downstream misses | Must be configurable for hackathon demo scenarios |
| US-003 | File storage, document metadata model | Unsupported file types, version overwrite, orphaned uploads | Prefer metadata-first approach if binary storage is simplified |
| US-004 | Checklist state engine, document status aggregation | False completeness due to misclassified uploads | Should recalculate on every document event |
| US-005 | Validation rules, authorization roles, document viewer | Subjective validation inconsistency, missing remarks | Non-valid outcomes require remarks |
| US-006 | Queue model, SLA/aging logic, assignment capability | Queue overload, stale priorities | Needs responsive filters for demo usability |
| US-007 | Notification/logging service, customer contact data | Unsent reminders, incorrect recipients, unapproved content | Sent-message log required even if external delivery is mocked |
| US-008 | Prompt templates, LLM integration, guardrails | Hallucinated or non-compliant reminder content | Human review mandatory before send |
| US-009 | Readiness criteria, summary generation logic | Premature ready state, hidden pending issues | Reviewer must see blocking issues clearly |
| US-010 | Audit logging framework | Incomplete compliance evidence | Audit should capture user, action, timestamp, before/after |
| US-011 | LLM summarization prompt, application/document context | Omission of critical gaps, overconfident summaries | Advisory only; no automatic final decisions |
| US-012 | Dashboard/reporting data model | Misleading metrics from stale aggregates | Define refresh approach clearly |
| US-013 | Role/permission model | Excessive access to PII/documents | Enforce least privilege by role and branch as applicable |
| US-014 | Admin configuration UI/model | Misconfiguration impacting active workflows | Reference data changes should be audited |
| US-015 | Checklist exception/waiver model | Unauthorized waivers, audit gaps | Requires approval workflow and expiry/conditions tracking |
| US-016 | Closure/archive rules | Incomplete archival record, accidental closure | Closure should preserve immutable historical state |
| US-017 | Escalation rules, ownership hierarchy | Escalation noise or missed escalations | Backlog enhancement for production readiness |
| US-018 | Workload balancing inputs | Unfair or opaque assignment recommendations | Recommendation should remain overridable |
| US-019 | Multilingual/template support | Incorrect language/template selection | Template governance needed for compliance |
| US-020 | Template administration/versioning | Broken placeholders or historical drift | Version snapshots required for sent communications |

## Non-Functional Considerations Mapped to User Stories

| NFR Category | Relevant User Stories | Considerations |
|---|---|---|
| Security & Access Control | US-001, US-003, US-005, US-010, US-013, US-014, US-015, US-016, US-020 | Role-based access, PII protection, branch scoping, admin restrictions |
| Auditability & Compliance | US-005, US-007, US-010, US-014, US-015, US-016, US-020 | Immutable logs, reason capture, historical traceability |
| Usability | US-001, US-003, US-006, US-007, US-009, US-012 | Low-click workflows, visible statuses, guided next actions |
| Performance | US-004, US-006, US-009, US-012 | Real-time or near-real-time completeness and queue refresh |
| Reliability | US-003, US-007, US-010, US-016 | No document history loss, durable communication/event logging |
| Configurability | US-002, US-014, US-019, US-020 | Product rules, checklist definitions, templates, language variants |
| Explainability for AI Assist | US-008, US-011 | Display source inputs/disclaimers and require human review |
| Scalability | US-006, US-012, US-018 | Queue performance, summary/report generation over growing volume |

## Suggested MVP Slice

### MVP Must-Have Stories
- US-001 Create Loan Application
- US-002 Auto-Determine Required Document Checklist
- US-003 Register and Upload Submitted Documents
- US-004 Identify Missing and Incomplete Documents
- US-005 Validate Submitted Documents
- US-006 View and Manage Triage Queue
- US-007 Send Manual or Template-Based Reminder
- US-009 Mark Application Ready for Review
- US-010 Record Audit Trail
- US-011 Generate AI-Assisted Readiness Summary
- US-013 Enforce Role-Based Access Control
- US-016 Close or Archive Completed/Withdrawn Application

### MVP Nice-to-Have
- US-008 AI-Assisted Reminder Drafting
- US-012 Monitor Pipeline via Dashboard and Reports
- US-014 Administer Checklist and Reference Configuration

### Post-MVP / Backlog
- US-015 Waivers and Checklist Exceptions
- US-017 Escalations for Stalled Applications
- US-018 Workload Balancing Recommendations
- US-019 Multilingual Communications
- US-020 Message Template Management

## Suggested Story Sequencing

| Phase | Stories |
|---|---|
| Foundation | US-001, US-013, US-010 |
| Core Document Flow | US-002, US-003, US-004, US-005 |
| Operational Workflow | US-006, US-007, US-009 |
| AI Assist | US-011, US-008 |
| Monitoring & Admin | US-012, US-014 |
| Advanced Controls | US-015, US-016 |
| Backlog Enhancements | US-017, US-018, US-019, US-020 |

## Definition of Done for User Stories
- Acceptance criteria are demonstrable in UI and/or API behavior.
- Validation and business rules are documented and testable.
- Role permissions are enforced for relevant actions.
- Audit events are generated for critical create/update/decision/send actions.
- Error conditions produce user-friendly messages and prevent invalid state transitions.
- AI-assisted outputs include clear human-review requirements where applicable.
- Traceability exists from story to functional requirements and planned test coverage.

## User Story Inventory Summary

| Story ID | Title | Primary Persona | Priority |
|---|---|---|---|
| US-001 | Create Loan Application | Loan Officer | Must |
| US-002 | Auto-Determine Required Document Checklist | Loan Officer | Must |
| US-003 | Register and Upload Submitted Documents | Loan Officer / Operations User | Must |
| US-004 | Identify Missing and Incomplete Documents | Loan Officer / Operations User | Must |
| US-005 | Validate Submitted Documents | Operations User / Reviewer | Must |
| US-006 | View and Manage Triage Queue | Operations User | Must |
| US-007 | Send Manual or Template-Based Reminder | Loan Officer / Relationship Manager | Must |
| US-008 | Generate AI-Assisted Reminder Draft | Relationship Manager | Should |
| US-009 | Mark Application Ready for Review | Reviewer / Loan Officer | Must |
| US-010 | Record Audit Trail | Compliance / System | Must |
| US-011 | Generate AI-Assisted Readiness Summary | Reviewer | Must |
| US-012 | Monitor Pipeline via Dashboard and Reports | Operations Manager | Should |
| US-013 | Enforce Role-Based Access Control | Admin / System | Must |
| US-014 | Administer Checklist and Reference Configuration | Admin | Should |
| US-015 | Manage Waivers and Checklist Exceptions | Reviewer / Manager | Could |
| US-016 | Close or Archive Completed/Withdrawn Application | Operations User | Must |
| US-017 | Escalate Stalled Applications | Operations Manager | Could |
| US-018 | Recommend Balanced Work Allocation | Operations Manager | Could |
| US-019 | Generate Multilingual Customer Communications | Relationship Manager | Could |
| US-020 | Manage Communication Templates | Admin / Compliance | Could |