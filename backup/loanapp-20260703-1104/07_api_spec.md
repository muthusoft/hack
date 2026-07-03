# REST API Specification  
**AI-Assisted Retail Banking Loan Document Validation & Processing Tracker**

Version: `v1`  
Style: REST / JSON over HTTPS  
Base URL: `/api/v1`

This API aligns with prior artifacts:
- Functional requirements `REQ-001` to `REQ-016`
- Business rules `BR-001` to `BR-025`
- User stories `US-001` to `US-016`
- Data model entities from `04_database.md`
- Screen flows from `05_wireframes.md`

---

## 1. API Design Principles

- All endpoints use `application/json` unless file upload is required.
- Authentication is session or bearer-token based.
- Authorization is role-based and scope-aware.
- All mutating endpoints generate immutable audit events.
- AI-generated outputs never auto-change workflow state without explicit human confirmation.
- PII in AI payloads is minimized per `BR-017`.
- Versioned document registration prevents overwrite per `BR-018`.
- Controlled workflow rules enforce valid status transitions per `BR-008`.

---

## 2. Common Headers

| Header | Required | Description |
|---|---|---|
| `Authorization` | Yes | `Bearer <token>` |
| `Content-Type` | Yes | `application/json` except multipart upload |
| `Accept` | No | `application/json` |
| `X-Correlation-Id` | No | Client trace ID for observability |
| `Idempotency-Key` | Recommended | For create/update operations vulnerable to retries |

---

## 3. Common Response Envelope

Successful list/detail responses may return either direct resource payloads or paginated envelopes. Standard envelope recommended:

```json
{
  "data": {},
  "meta": {
    "correlationId": "b7c5a0aa-53e2-49fa-9d52-55eb0c5b0b60",
    "timestamp": "2026-07-03T10:15:30Z"
  }
}
```

Paginated list envelope:

```json
{
  "data": [],
  "meta": {
    "page": 1,
    "pageSize": 20,
    "totalRecords": 125,
    "totalPages": 7,
    "correlationId": "b7c5a0aa-53e2-49fa-9d52-55eb0c5b0b60",
    "timestamp": "2026-07-03T10:15:30Z"
  }
}
```

Error envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "One or more fields failed validation.",
    "details": [
      {
        "field": "requestedAmount",
        "issue": "Must be greater than 0 and within configured product limits."
      }
    ]
  },
  "meta": {
    "correlationId": "b7c5a0aa-53e2-49fa-9d52-55eb0c5b0b60",
    "timestamp": "2026-07-03T10:15:30Z"
  }
}
```

---

## 4. Resource Summary

Primary resources:
- `applications`
- `checklist-items`
- `documents`
- `assignments`
- `statuses`
- `tasks`
- `reminders`
- `ai`
- `reports`
- `closures`

---

## 5. REST API Endpoints

## REST API Endpoints

| Method | Path | Description | Request Body | Response | Auth Role |
|--------|------|-------------|--------------|----------|-----------|
| `POST` | `/applications` | Create a new retail loan application with applicant, loan, branch, and intake details. Generates unique application reference number and stores initial status as `Draft`. | JSON with applicant details, loan product, requested amount, employment type, contact information, branch, intake date, applicant profile. | `201 Created` with created application detail including `applicationId`, `applicationRefNo`, `currentStatus`, and derived summary placeholders. | `Loan Officer`, `Supervisor`, `Admin` |
| `GET` | `/applications/{applicationId}` | Retrieve full application detail including applicant, current status, owners, completeness, pending count, and closure state. | None | `200 OK` with application detail payload. | `Loan Officer`, `Operations User`, `Relationship Manager`, `Reviewer`, `Supervisor`, `Admin` subject to scoped visibility |
| `GET` | `/applications` | Search and list applications using filters such as product, branch, owner, status, age, completeness, pending documents, and SLA risk. Supports triage and dashboard views. | None; query parameters for filters and pagination. | `200 OK` paginated list of applications with triage columns. | `Operations User`, `Supervisor`, `Admin`; optionally scoped `Loan Officer` |
| `POST` | `/applications/{applicationId}/checklist/derive` | Derive or refresh the required document checklist based on loan product, employment type, and applicant profile using configured rules. | Optional JSON with `regenerateReason`. | `200 OK` with derived checklist items, completeness percent, and pending mandatory count. | `Loan Officer`, `Operations User`, `Supervisor`, `Admin` |
| `GET` | `/applications/{applicationId}/checklist` | Get application-level checklist detail showing each required document type, mandatory flag, received count, validation state, waiver state, and satisfaction status. | None | `200 OK` with checklist item array and completeness summary. | `Loan Officer`, `Operations User`, `Relationship Manager`, `Reviewer`, `Supervisor`, `Admin` |
| `POST` | `/applications/{applicationId}/documents` | Register one or more submitted documents for the application, including metadata and file references. Creates new submission/version records without overwriting prior uploads. | JSON with document type, source, received date, uploader context, file metadata array, optional classification inputs. | `201 Created` with document submission detail, version metadata, and initial validation status. | `Loan Officer`, `Operations User`, `Relationship Manager`, `Supervisor`, `Admin` |
| `POST` | `/applications/{applicationId}/documents/classify` | Classify newly received documents into document types such as KYC, salary slips, bank statements, and address proof. Supports manual confirmation of AI or rule-based classification. | JSON with `documentSubmissionIds` or file references, optional `classificationMethod`, optional manual overrides. | `200 OK` with classification results, confidence values, and updated checklist mapping. | `Loan Officer`, `Operations User`, `Supervisor`, `Admin` |
| `POST` | `/documents/{documentSubmissionId}/validations` | Record a document validation decision against a submission/version using business rules such as legibility, recency, name match, mandatory fields, and format checks. | JSON with version reference, validation status, rule outcomes, remarks, and validator identity context. | `201 Created` with validation record, latest validation status, and updated application completeness/task effects. | `Operations User`, `Reviewer`, `Supervisor`, `Admin` |
| `GET` | `/applications/{applicationId}/tasks` | Retrieve follow-up tasks related to missing, invalid, expired, pending-review, or resubmission-required documents for the application. | None | `200 OK` with task list and overdue indicators. | `Loan Officer`, `Operations User`, `Relationship Manager`, `Reviewer`, `Supervisor`, `Admin` subject to scope |
| `POST` | `/applications/{applicationId}/assignments` | Assign or reassign a primary owner and optional relationship manager. Records assignment history including assigner, assignee, timestamp, and reason. | JSON with primary owner user ID, optional RM user ID, assignment reason, reassignment reason if applicable. | `201 Created` with current owner fields and assignment history entry. | `Operations User`, `Supervisor`, `Admin` |
| `GET` | `/applications/{applicationId}/assignments` | Retrieve assignment history for the application, including current and prior owners, role context, assignment timestamps, and reassignment reasons. | None | `200 OK` with ordered assignment history. | `Operations User`, `Supervisor`, `Admin`, scoped `Reviewer` read-only |
| `POST` | `/applications/{applicationId}/status-transitions` | Attempt a controlled status transition for the application. Validates allowed path, role eligibility, and gating conditions such as completeness and validation completion. | JSON with target status and transition reason. | `200 OK` with new current status and recorded status history entry, or validation failure if transition blocked. | `Loan Officer`, `Operations User`, `Reviewer`, `Supervisor`, `Admin` based on target transition rules |
| `GET` | `/applications/{applicationId}/status-history` | Retrieve immutable workflow status history for the application, including from/to status, changed by, reason, timestamp, and AI-assist reference if applicable. | None | `200 OK` with status history array. | `Loan Officer`, `Operations User`, `Relationship Manager`, `Reviewer`, `Supervisor`, `Admin` subject to scope |
| `POST` | `/ai/applications/{applicationId}/reminder-drafts` | Generate an AI-assisted customer reminder draft summarizing pending documents, due dates, and submission instructions in professional banking tone. Human review required before sending. | JSON with channel, preferred language, due date, tone, and optional custom instructions. | `200 OK` with AI draft, prompt metadata, model metadata, and approval state `PendingUserReview`. | `Relationship Manager`, `Loan Officer`, `Operations User`, `Supervisor`, `Admin` |
| `POST` | `/ai/applications/{applicationId}/readiness-summaries` | Generate an AI-assisted readiness summary covering completeness, validation outcomes, waivers, risks, pending items, and recommendation. Human approval required before status change. | JSON with summary focus, optional reviewer instructions, and optional include-sections flags. | `200 OK` with AI summary, recommendation, checklist snapshot, and approval state `PendingUserReview`. | `Reviewer`, `Operations User`, `Supervisor`, `Admin` |
| `POST` | `/ai/outputs/{aiOutputId}/approvals` | Approve or reject an AI-generated output after human review. Used for both customer reminder drafts and readiness summaries. | JSON with decision (`Approved` or `Rejected`) and reviewer comments. | `200 OK` with approval audit result and updated AI output status. | `Loan Officer`, `Relationship Manager`, `Reviewer`, `Operations User`, `Supervisor`, `Admin` depending on output type |
| `GET` | `/reports/applications` | Reporting endpoint returning aggregated and/or detailed application operational data for volume, completeness, aging, workload, overdue tasks, reminder activity, and readiness distribution. | None; query parameters for date range, branch, product, status, owner, completeness state, aggregation type, export format. | `200 OK` with report rows and summary metrics. | `Operations User`, `Reviewer`, `Supervisor`, `Admin` |
| `GET` | `/reports/applications/{applicationId}/readiness` | Retrieve readiness detail report for a single application including checklist resolution, validation outcomes, waivers, AI summary references, and final recommendation context. | None | `200 OK` with readiness report detail. | `Reviewer`, `Operations User`, `Supervisor`, `Admin`, scoped `Loan Officer` read-only |
| `POST` | `/applications/{applicationId}/closure` | Record closure or readiness outcome such as `ReadyForReview`, `CancelledByCustomer`, `RejectedAtPreScreen`, or `IncompleteClosed`. Enforces closure rules and mandatory reason/date capture. | JSON with closure outcome, closure reason, closure date, optional approved AI summary reference, optional notes. | `200 OK` with updated closure state, current status, and audit confirmation. | `Reviewer`, `Operations User`, `Supervisor`, `Admin` |

---

## 6. Endpoint Details

## 6.1 Create Loan Application
**POST** `/applications`

### Purpose
Creates an application and applicant record, generates a unique application reference number, and initializes status to `Draft`.

### Traceability
- `REQ-001`, `REQ-015`, `REQ-016`
- `US-001`
- `BR-001`, `BR-015`, `BR-016`

### Request Schema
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

### Response Codes
- `201 Created`
- `400 Bad Request`
- `401 Unauthorized`
- `403 Forbidden`
- `409 Conflict`

---

## 6.2 Get Application Detail
**GET** `/applications/{applicationId}`

### Purpose
Returns application summary and full operational context.

### Response includes
- applicant details
- current status
- current owner / RM
- completeness
- pending documents
- closure state
- latest AI artifacts summary refs

---

## 6.3 List / Search Applications
**GET** `/applications`

### Query Parameters

| Name | Type | Required | Description |
|---|---|---|---|
| `branchId` | integer | No | Filter by branch |
| `loanProductId` | integer | No | Filter by product |
| `ownerUserId` | integer | No | Filter by current owner |
| `statusCode` | string | No | Filter by current status |
| `completenessMin` | integer | No | Minimum completeness percent |
| `completenessMax` | integer | No | Maximum completeness percent |
| `pendingDocumentCountMin` | integer | No | Filter by pending count |
| `slaRisk` | string | No | `HIGH`, `MEDIUM`, `LOW` |
| `search` | string | No | Applicant name / ref no |
| `page` | integer | No | Default `1` |
| `pageSize` | integer | No | Default `20`, max `100` |
| `sortBy` | string | No | Example `createdAt`, `ageDays`, `completenessPercent` |
| `sortOrder` | string | No | `asc` or `desc` |

---

## 6.4 Derive Checklist
**POST** `/applications/{applicationId}/checklist/derive`

### Purpose
Generates checklist items from active rule configuration.

### Request Schema
```json
{
  "regenerateReason": "Initial checklist derivation after intake save"
}
```

### Notes
- Re-derivation must preserve auditability.
- Existing document submissions are remapped where applicable.
- Unauthorized manual checklist tampering is blocked.

---

## 6.5 Get Checklist
**GET** `/applications/{applicationId}/checklist`

### Purpose
Returns checklist items and completeness indicators at item and application level.

### Response fields
- `documentTypeCode`
- `documentTypeName`
- `mandatoryFlag`
- `requiredCount`
- `receivedCount`
- `validCount`
- `waivedCount`
- `requirementStatusCode`
- `satisfiedFlag`
- `latestDueDate`
- `notes`

---

## 6.6 Register Documents
**POST** `/applications/{applicationId}/documents`

### Purpose
Registers one or more submitted document files and metadata for an application.

### Traceability
- `REQ-003`, `REQ-004`, `REQ-015`
- `US-003`, `US-004`
- `BR-003`, `BR-004`, `BR-018`, `BR-019`

### Request Schema
```json
{
  "documents": [
    {
      "documentTypeCode": "KYC",
      "submissionSourceCode": "BRANCH_SCAN",
      "receivedDate": "2026-07-03",
      "classificationMethodCode": "MANUAL",
      "files": [
        {
          "originalFileName": "Aadhaar_Rajesh.pdf",
          "storedFileName": "7f1d9c9e-aadhaar.pdf",
          "filePathOrUri": "s3://loan-docs/app-100045/kyc/v1/aadhaar.pdf",
          "mimeType": "application/pdf",
          "fileExtension": "pdf",
          "fileSizeBytes": 245678,
          "checksumHash": "SHA256:5bc1d7e1a4d8...",
          "documentDate": "2026-06-28"
        }
      ]
    },
    {
      "documentTypeCode": "SALARY_SLIPS",
      "submissionSourceCode": "EMAIL",
      "receivedDate": "2026-07-03",
      "classificationMethodCode": "MANUAL",
      "files": [
        {
          "originalFileName": "Salary_Jun_2026.pdf",
          "storedFileName": "3e91f4ea-salary-jun-2026.pdf",
          "filePathOrUri": "s3://loan-docs/app-100045/salary/v1/jun-2026.pdf",
          "mimeType": "application/pdf",
          "fileExtension": "pdf",
          "fileSizeBytes": 198345,
          "checksumHash": "SHA256:7e53af6bd983...",
          "documentDate": "2026-06-30"
        }
      ]
    }
  ]
}
```

### Behavior
- Each submission creates `Document Submission` and `Document File Version` records.
- New file for same document type creates a new version, not overwrite.
- Completeness recalculates within configured SLA.

---

## 6.7 Classify Documents
**POST** `/applications/{applicationId}/documents/classify`

### Purpose
Classifies documents using AI/rule/manual confirmation.

### Request Schema
```json
{
  "documentSubmissionIds": [9001, 9002],
  "classificationMethod": "AUTO_WITH_USER_CONFIRMATION",
  "manualOverrides": [
    {
      "documentSubmissionId": 9002,
      "documentTypeCode": "SALARY_SLIPS"
    }
  ]
}
```

---

## 6.8 Validate Document
**POST** `/documents/{documentSubmissionId}/validations`

### Purpose
Stores validation outcome for a document file version.

### Request Schema
```json
{
  "documentFileVersionId": 12001,
  "validationStatusCode": "VALID",
  "legibilityResultCode": "PASS",
  "recencyResultCode": "PASS",
  "nameMatchResultCode": "PASS",
  "mandatoryFieldsResultCode": "PASS",
  "formatResultCode": "PASS",
  "remarks": null,
  "ruleResults": [
    {
      "ruleCode": "DOC_LEGIBILITY",
      "ruleName": "Document must be legible",
      "resultCode": "PASS",
      "resultMessage": "Text readable",
      "severityCode": "INFO"
    },
    {
      "ruleCode": "DOC_RECENCY",
      "ruleName": "Document within recency limit",
      "resultCode": "PASS",
      "resultMessage": "Document dated within allowed period",
      "severityCode": "INFO"
    }
  ]
}
```

### Business Validation
- `remarks` mandatory for `INVALID`, `PENDING_REVIEW`, `RESUBMISSION_REQUIRED`
- only latest active version may normally be validated unless override policy exists
- completeness and tasks updated after validation save

---

## 6.9 Get Tasks
**GET** `/applications/{applicationId}/tasks`

### Purpose
Returns open/resolved follow-up tasks tied to checklist gaps.

### Query Parameters

| Name | Type | Required | Description |
|---|---|---|---|
| `taskStatusCode` | string | No | `OPEN`, `IN_PROGRESS`, `RESOLVED`, `OVERDUE`, `CLOSED` |
| `ownerUserId` | integer | No | Filter by owner |
| `priorityCode` | string | No | `HIGH`, `MEDIUM`, `LOW` |

---

## 6.10 Create Assignment / Reassignment
**POST** `/applications/{applicationId}/assignments`

### Purpose
Assigns primary owner and optional RM.

### Request Schema
```json
{
  "primaryOwnerUserId": 501,
  "relationshipManagerUserId": 601,
  "assignmentReason": "New Home Loan application allocated by branch workload balancing",
  "reassignmentReason": null
}
```

### Rules
- `reassignmentReason` required if replacing an existing primary owner or RM
- assignees must be active and eligible by role/scope

---

## 6.11 Get Assignment History
**GET** `/applications/{applicationId}/assignments`

### Purpose
Returns full historical assignment chain.

---

## 6.12 Transition Status
**POST** `/applications/{applicationId}/status-transitions`

### Purpose
Attempts status movement under workflow control.

### Request Schema
```json
{
  "targetStatusCode": "READY_FOR_REVIEW",
  "transitionReason": "All mandatory documents validated and readiness summary reviewed"
}
```

### Rules
- invalid transitions return `422 Unprocessable Entity`
- human approval for AI readiness summary required if transition relies on AI-assisted recommendation
- workflow history captured immutably

---

## 6.13 Get Status History
**GET** `/applications/{applicationId}/status-history`

### Purpose
Returns all status changes.

---

## 6.14 Generate AI Reminder Draft
**POST** `/ai/applications/{applicationId}/reminder-drafts`

### Purpose
Generates customer reminder draft from current pending items.

### Traceability
- `REQ-010`
- `US-010`
- `BR-010`, `BR-017`, `BR-024`, `BR-025`

### Request Schema
```json
{
  "channelCode": "EMAIL",
  "preferredLanguage": "en",
  "dueDate": "2026-07-07",
  "tone": "PROFESSIONAL_BANKING",
  "customInstructions": "Mention that bank statements should cover the last 6 months."
}
```

### Notes
- Prompt payload excludes unnecessary PII.
- Draft is not sent automatically.
- AI output stored with prompt/model/audit metadata.

---

## 6.15 Generate AI Readiness Summary
**POST** `/ai/applications/{applicationId}/readiness-summaries`

### Purpose
Generates an AI summary of completeness and recommendation.

### Request Schema
```json
{
  "summaryFocus": "PRE_REVIEW_READINESS",
  "includeSections": [
    "COMPLETENESS",
    "VALIDATION_OUTCOMES",
    "WAIVERS",
    "RISKS",
    "RECOMMENDATION"
  ],
  "reviewerInstructions": "Highlight any unresolved mandatory document issues."
}
```

### Notes
- status does not change automatically
- must be explicitly approved using AI approval endpoint

---

## 6.16 Approve or Reject AI Output
**POST** `/ai/outputs/{aiOutputId}/approvals`

### Purpose
Captures human review decision on AI artifact.

### Request Schema
```json
{
  "decision": "APPROVED",
  "reviewerComments": "Summary is accurate and aligned with checklist status."
}
```

### Rules
- only appropriate role may approve output
- once rejected, output cannot be used to justify workflow progression

---

## 6.17 Reporting Endpoint
**GET** `/reports/applications`

### Purpose
Operational reporting for dashboards and exports.

### Query Parameters

| Name | Type | Required | Description |
|---|---|---|---|
| `fromDate` | date | No | Inclusive start date |
| `toDate` | date | No | Inclusive end date |
| `branchId` | integer | No | Filter by branch |
| `loanProductId` | integer | No | Filter by product |
| `statusCode` | string | No | Filter by status |
| `ownerUserId` | integer | No | Filter by owner |
| `completenessState` | string | No | `COMPLETE`, `INCOMPLETE`, `PARTIAL`, `WAIVED` |
| `reportType` | string | No | `DETAIL`, `SUMMARY`, `AGING`, `WORKLOAD`, `READINESS` |
| `exportFormat` | string | No | `JSON`, `CSV` |

### Report Metrics Examples
- application volume
- completeness percentage
- aging buckets
- owner workload
- overdue items
- reminder counts
- readiness distribution

---

## 6.18 Readiness Report Detail
**GET** `/reports/applications/{applicationId}/readiness`

### Purpose
Provides one-application readiness drilldown.

### Includes
- checklist snapshot
- latest validation results
- active waivers
- pending tasks
- latest approved AI summary reference
- recommendation basis

---

## 6.19 Closure / Readiness Update
**POST** `/applications/{applicationId}/closure`

### Purpose
Finalizes readiness or alternate pre-review closure outcome.

### Traceability
- `REQ-013`, `REQ-015`
- `US-013`
- `BR-013`, `BR-020`, `BR-025`

### Request Schema
```json
{
  "closureOutcomeCode": "READY_FOR_REVIEW",
  "closureReason": "All mandatory documents received and validated; application complete for review.",
  "closureDate": "2026-07-05",
  "approvedAiOutputId": 30045,
  "notes": "Reviewed by credit pre-screen team."
}
```

### Rules
- `READY_FOR_REVIEW` allowed only when all mandatory docs satisfied and validations complete or valid waiver exists
- closure reason mandatory for all outcomes
- closure date mandatory
- unauthorized closure blocked

---

## 7. Request/Response Examples

## Example 1: Create Application

### Request
`POST /api/v1/applications`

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

### Response
`201 Created`

```json
{
  "data": {
    "applicationId": 100045,
    "applicationRefNo": "HL-20260703-00045",
    "branchId": 101,
    "loanProductId": 1,
    "loanProductName": "Home Loan",
    "requestedAmount": 5000000,
    "currencyCode": "INR",
    "employmentTypeCode": "SALARIED",
    "applicantProfileCode": "INDIVIDUAL",
    "intakeDate": "2026-07-03",
    "currentStatusCode": "DRAFT",
    "completenessPercent": 0,
    "pendingDocumentCount": 0,
    "readyForReviewFlag": false,
    "applicant": {
      "applicantId": 200088,
      "fullName": "Rajesh Kumar",
      "mobileNumber": "9876543210",
      "emailAddress": "rajesh.kumar@email.com",
      "customerIdentifier": "CIF102938",
      "city": "Mumbai",
      "state": "Maharashtra",
      "postalCode": "400069",
      "countryCode": "IN"
    },
    "createdAt": "2026-07-03T10:15:30Z",
    "createdByUserId": 701
  },
  "meta": {
    "correlationId": "d6df769d-9922-4280-93fd-68448bd52b87",
    "timestamp": "2026-07-03T10:15:30Z"
  }
}
```

---

## Example 2: Derive Checklist

### Request
`POST /api/v1/applications/100045/checklist/derive`

```json
{
  "regenerateReason": "Initial checklist derivation after application creation"
}
```

### Response
`200 OK`

```json
{
  "data": {
    "applicationId": 100045,
    "applicationRefNo": "HL-20260703-00045",
    "completenessPercent": 0,
    "pendingMandatoryCount": 4,
    "checklistItems": [
      {
        "applicationChecklistItemId": 5001,
        "documentTypeCode": "KYC",
        "documentTypeName": "KYC",
        "mandatoryFlag": true,
        "requiredCount": 1,
        "receivedCount": 0,
        "validCount": 0,
        "waivedCount": 0,
        "requirementStatusCode": "PENDING",
        "satisfiedFlag": false,
        "notes": "Identity proof required"
      },
      {
        "applicationChecklistItemId": 5002,
        "documentTypeCode": "SALARY_SLIPS",
        "documentTypeName": "Salary Slips",
        "mandatoryFlag": true,
        "requiredCount": 1,
        "receivedCount": 0,
        "validCount": 0,
        "waivedCount": 0,
        "requirementStatusCode": "PENDING",
        "satisfiedFlag": false,
        "notes": "Latest salary slip required"
      },
      {
        "applicationChecklistItemId": 5003,
        "documentTypeCode": "BANK_STATEMENTS",
        "documentTypeName": "Bank Statements",
        "mandatoryFlag": true,
        "requiredCount": 1,
        "receivedCount": 0,
        "validCount": 0,
        "waivedCount": 0,
        "requirementStatusCode": "PENDING",
        "satisfiedFlag": false,
        "notes": "Last 6 months required"
      },
      {
        "applicationChecklistItemId": 5004,
        "documentTypeCode": "ADDRESS_PROOF",
        "documentTypeName": "Address Proof",
        "mandatoryFlag": true,
        "requiredCount": 1,
        "receivedCount": 0,
        "validCount": 0,
        "waivedCount": 0,
        "requirementStatusCode": "PENDING",
        "satisfiedFlag": false,
        "notes": "Utility bill / passport acceptable"
      }
    ]
  },
  "meta": {
    "correlationId": "f6cd5acf-a9b5-4d80-b8a6-7a2780d1f53a",
    "timestamp": "2026-07-03T10:17:10Z"
  }
}
```

---

## Example 3: Register Documents

### Request
`POST /api/v1/applications/100045/documents`

```json
{
  "documents": [
    {
      "documentTypeCode": "KYC",
      "submissionSourceCode": "BRANCH_SCAN",
      "receivedDate": "2026-07-03",
      "classificationMethodCode": "MANUAL",
      "files": [
        {
          "originalFileName": "Aadhaar_Rajesh.pdf",
          "storedFileName": "7f1d9c9e-aadhaar.pdf",
          "filePathOrUri": "s3://loan-docs/app-100045/kyc/v1/aadhaar.pdf",
          "mimeType": "application/pdf",
          "fileExtension": "pdf",
          "fileSizeBytes": 245678,
          "checksumHash": "SHA256:5bc1d7e1a4d8...",
          "documentDate": "2026-06-28"
        }
      ]
    },
    {
      "documentTypeCode": "SALARY_SLIPS",
      "submissionSourceCode": "EMAIL",
      "receivedDate": "2026-07-03",
      "classificationMethodCode": "MANUAL",
      "files": [
        {
          "originalFileName": "Salary_Jun_2026.pdf",
          "storedFileName": "3e91f4ea-salary-jun-2026.pdf",
          "filePathOrUri": "s3://loan-docs/app-100045/salary/v1/jun-2026.pdf",
          "mimeType": "application/pdf",
          "fileExtension": "pdf",
          "fileSizeBytes": 198345,
          "checksumHash": "SHA256:7e53af6bd983...",
          "documentDate": "2026-06-30"
        }
      ]
    }
  ]
}
```

### Response
`201 Created`

```json
{
  "data": {
    "applicationId": 100045,
    "currentStatusCode": "DOCUMENTS_PENDING",
    "completenessPercent": 50,
    "pendingDocumentCount": 2,
    "documentSubmissions": [
      {
        "documentSubmissionId": 9001,
        "documentTypeCode": "KYC",
        "applicationChecklistItemId": 5001,
        "submissionSourceCode": "BRANCH_SCAN",
        "receivedDate": "2026-07-03",
        "classificationMethodCode": "MANUAL",
        "currentValidationStatusCode": "PENDING_REVIEW",
        "currentVersionNo": 1,
        "files": [
          {
            "documentFileVersionId": 12001,
            "versionNo": 1,
            "originalFileName": "Aadhaar_Rajesh.pdf",
            "mimeType": "application/pdf",
            "fileExtension": "pdf",
            "fileSizeBytes": 245678,
            "uploadedAt": "2026-07-03T10:22:11Z",
            "isLatestFlag": true
          }
        ]
      },
      {
        "documentSubmissionId": 9002,
        "documentTypeCode": "SALARY_SLIPS",
        "applicationChecklistItemId": 5002,
        "submissionSourceCode": "EMAIL",
        "receivedDate": "2026-07-03",
        "classificationMethodCode": "MANUAL",
        "currentValidationStatusCode": "PENDING_REVIEW",
        "currentVersionNo": 1,
        "files": [
          {
            "documentFileVersionId": 12002,
            "versionNo": 1,
            "originalFileName": "Salary_Jun_2026.pdf",
            "mimeType": "application/pdf",
            "fileExtension": "pdf",
            "fileSizeBytes": 198345,
            "uploadedAt": "2026-07-03T10:22:11Z",
            "isLatestFlag": true
          }
        ]
      }
    ]
  },
  "meta": {
    "correlationId": "3f348b6b-a9de-4a8b-9b8c-dbb53ce5cf04",
    "timestamp": "2026-07-03T10:22:11Z"
  }
}
```

---

## Example 4: Validate Document

### Request
`POST /api/v1/documents/9001/validations`

```json
{
  "documentFileVersionId": 12001,
  "validationStatusCode": "VALID",
  "legibilityResultCode": "PASS",
  "recencyResultCode": "PASS",
  "nameMatchResultCode": "PASS",
  "mandatoryFieldsResultCode": "PASS",
  "formatResultCode": "PASS",
  "remarks": null,
  "ruleResults": [
    {
      "ruleCode": "DOC_LEGIBILITY",
      "ruleName": "Document must be legible",
      "resultCode": "PASS",
      "resultMessage": "Text readable",
      "severityCode": "INFO"
    },
    {
      "ruleCode": "DOC_NAME_MATCH",
      "ruleName": "Applicant name must match",
      "resultCode": "PASS",
      "resultMessage": "Rajesh Kumar matched exactly",
      "severityCode": "INFO"
    }
  ]
}
```

### Response
`201 Created`

```json
{
  "data": {
    "documentValidationId": 15001,
    "documentSubmissionId": 9001,
    "documentFileVersionId": 12001,
    "validationStatusCode": "VALID",
    "validatedByUserId": 801,
    "validatedAt": "2026-07-03T11:00:15Z",
    "isLatestFlag": true,
    "applicationEffects": {
      "applicationId": 100045,
      "completenessPercent": 50,
      "pendingDocumentCount": 2,
      "updatedChecklistItemStatus": "VALID",
      "taskUpdates": [
        {
          "taskId": 20031,
          "taskStatusCode": "RESOLVED"
        }
      ]
    }
  },
  "meta": {
    "correlationId": "63f166f6-0f3b-49ec-b2a2-18c8b0efdbef",
    "timestamp": "2026-07-03T11:00:15Z"
  }
}
```

---

## Example 5: Generate AI Reminder Draft

### Request
`POST /api/v1/ai/applications/100045/reminder-drafts`

```json
{
  "channelCode": "EMAIL",
  "preferredLanguage": "en",
  "dueDate": "2026-07-07",
  "tone": "PROFESSIONAL_BANKING",
  "customInstructions": "Mention that bank statements should cover the last 6 months."
}
```

### Response
`200 OK`

```json
{
  "data": {
    "aiOutputId": 30021,
    "applicationId": 100045,
    "outputTypeCode": "CUSTOMER_REMINDER_DRAFT",
    "approvalStatusCode": "PENDING_USER_REVIEW",
    "modelInfo": {
      "provider": "LiteLLM",
      "model": "gpt-4o-mini",
      "generatedAt": "2026-07-03T11:15:00Z"
    },
    "promptSafety": {
      "piiMinimized": true,
      "excludedFields": [
        "dateOfBirth",
        "fullResidentialAddress",
        "customerIdentifier"
      ]
    },
    "draft": {
      "subject": "Reminder: Pending documents required for your Home Loan application",
      "body": "Dear Rajesh Kumar,\n\nThank you for your Home Loan application. To proceed with the review of your application, we request you to share the pending documents listed below by 07-Jul-2026:\n\n1. Bank statements for the last 6 months\n2. Address proof (such as utility bill or passport)\n\nPlease ensure the documents are clear and legible. You may submit them through your bank representative or the agreed submission channel.\n\nIf you need any assistance, please contact your relationship manager.\n\nRegards,\nRetail Lending Team"
    }
  },
  "meta": {
    "correlationId": "aa9dc7ff-b17f-4eb5-b683-62e63f33118a",
    "timestamp": "2026-07-03T11:15:00Z"
  }
}
```

---

## Example 6: Generate AI Readiness Summary and Close as Ready for Review

### Request 1
`POST /api/v1/ai/applications/100045/readiness-summaries`

```json
{
  "summaryFocus": "PRE_REVIEW_READINESS",
  "includeSections": [
    "COMPLETENESS",
    "VALIDATION_OUTCOMES",
    "WAIVERS",
    "RISKS",
    "RECOMMENDATION"
  ],
  "reviewerInstructions": "Highlight any unresolved mandatory document issues."
}
```

### Response 1
`200 OK`

```json
{
  "data": {
    "aiOutputId": 30045,
    "applicationId": 100045,
    "outputTypeCode": "READINESS_SUMMARY",
    "approvalStatusCode": "PENDING_USER_REVIEW",
    "generatedSummary": {
      "completeness": "All mandatory document categories for the salaried Home Loan checklist are present.",
      "validationOutcomes": "KYC, salary slips, bank statements, and address proof have latest validation status as Valid.",
      "waivers": "No active waivers recorded.",
      "risks": "No unresolved mandatory document gaps identified. No pending resubmission items remain.",
      "recommendation": "Application appears Ready for Review subject to reviewer confirmation."
    },
    "recommendationCode": "READY_FOR_REVIEW_CANDIDATE",
    "checklistSnapshot": {
      "completenessPercent": 100,
      "pendingDocumentCount": 0,
      "allMandatorySatisfied": true,
      "allRequiredValidationsComplete": true
    }
  },
  "meta": {
    "correlationId": "005a67ab-f548-4fe0-8c6b-12afc02750f7",
    "timestamp": "2026-07-05T09:40:00Z"
  }
}
```

### Request 2
`POST /api/v1/ai/outputs/30045/approvals`

```json
{
  "decision": "APPROVED",
  "reviewerComments": "Summary verified against checklist and validation records."
}
```

### Response 2
`200 OK`

```json
{
  "data": {
    "aiOutputId": 30045,
    "approvalStatusCode": "APPROVED",
    "reviewedByUserId": 901,
    "reviewedAt": "2026-07-05T09:42:10Z",
    "reviewerComments": "Summary verified against checklist and validation records."
  },
  "meta": {
    "correlationId": "c5d1f198-b0d3-4953-a97b-8e226c6457e0",
    "timestamp": "2026-07-05T09:42:10Z"
  }
}
```

### Request 3
`POST /api/v1/applications/100045/closure`

```json
{
  "closureOutcomeCode": "READY_FOR_REVIEW",
  "closureReason": "All mandatory documents received and validated; file complete for review.",
  "closureDate": "2026-07-05",
  "approvedAiOutputId": 30045,
  "notes": "Reviewer confirmed readiness."
}
```

### Response 3
`200 OK`

```json
{
  "data": {
    "applicationId": 100045,
    "applicationRefNo": "HL-20260703-00045",
    "currentStatusCode": "READY_FOR_REVIEW",
    "readyForReviewFlag": true,
    "closureOutcomeCode": "READY_FOR_REVIEW",
    "closureReason": "All mandatory documents received and validated; file complete for review.",
    "closureDate": "2026-07-05",
    "approvedAiOutputId": 30045,
    "closedByUserId": 901,
    "closedAt": "2026-07-05T09:45:30Z"
  },
  "meta": {
    "correlationId": "7c779e34-3189-4db5-864f-0948d691a266",
    "timestamp": "2026-07-05T09:45:30Z"
  }
}
```

---

## 8. Validation & Error Handling

## 8.1 Field-Level Validation Rules

### Application Intake
- `branchId`: required; must reference active branch
- `loanProductId`: required; must reference active product
- `requestedAmount`: required; positive; within product min/max
- `currencyCode`: required; expected `INR` unless configured
- `employmentTypeCode`: required; valid configured code
- `applicantProfileCode`: required; valid configured code
- `intakeDate`: required; cannot be future date beyond configured tolerance
- `applicant.fullName`: required; 1-200 chars
- `applicant.mobileNumber`: required; valid 10-digit India format unless configurable
- `applicant.emailAddress`: optional; must be valid email if provided
- `applicant.postalCode`: required; valid 6-digit PIN format
- `applicant.countryCode`: required; valid ISO code

### Checklist Derivation
- application must exist
- application must have sufficient profile fields for rule evaluation
- only authorized users may derive/regenerate

### Document Registration
- `documents[]`: at least one item
- `documentTypeCode`: required; active configured type
- `submissionSourceCode`: required; valid source enum
- `receivedDate`: required; not in future beyond policy tolerance
- `files[]`: at least one file when file-backed registration is used
- `fileExtension` and `mimeType`: must be allowed for document type
- `fileSizeBytes`: must not exceed configured max
- duplicate overwrite prohibited; new version created instead

### Document Validation
- `documentFileVersionId`: required and must belong to submission
- `validationStatusCode`: one of `VALID`, `INVALID`, `PENDING_REVIEW`, `RESUBMISSION_REQUIRED`
- `remarks`: mandatory for all non-valid outcomes
- validation actor must hold appropriate role

### Assignment
- `primaryOwnerUserId`: required for owner assignment
- assignee must be active and eligible
- `reassignmentReason`: mandatory when replacing current assignment

### Status Transition
- `targetStatusCode`: required; valid configured status
- transition must exist in configured transition rule
- gating conditions must be met

### AI Approval
- `decision`: required; `APPROVED` or `REJECTED`
- only pending AI outputs may be reviewed
- reviewer comments optional but recommended; may be mandatory by policy for rejection

### Closure
- `closureOutcomeCode`: required; allowed enum only
- `closureReason`: required
- `closureDate`: required
- for `READY_FOR_REVIEW`, all mandatory docs satisfied and validations complete or waived
- if `approvedAiOutputId` supplied, it must be approved and relevant to application

---

## 8.2 HTTP Status Codes

| Status Code | Meaning | Typical Usage |
|---|---|---|
| `200 OK` | Successful read/update-style action | checklist derive, AI generation, status transition, closure update |
| `201 Created` | Resource created successfully | application creation, document registration, validation, assignment |
| `400 Bad Request` | Malformed request or invalid payload structure | invalid JSON, unknown field shape |
| `401 Unauthorized` | Missing or invalid authentication | absent/expired bearer token |
| `403 Forbidden` | Authenticated but not permitted | role cannot validate, close, or assign |
| `404 Not Found` | Resource not found or not visible in scope | application/document not found |
| `409 Conflict` | Conflict with current state | duplicate application ref edge case, stale approval attempt |
| `422 Unprocessable Entity` | Business rule / workflow validation failure | invalid status transition, missing remarks, not ready for review |
| `429 Too Many Requests` | Rate limited | AI generation throttling |
| `500 Internal Server Error` | Unexpected server error | unhandled exceptions |
| `502 Bad Gateway` | Upstream dependency failure | AI provider unavailable |
| `503 Service Unavailable` | Temporary outage | maintenance/degraded services |

---

## 8.3 Error Payload Shape

```json
{
  "error": {
    "code": "WORKFLOW_GATING_FAILED",
    "message": "Application cannot be moved to READY_FOR_REVIEW.",
    "details": [
      {
        "field": "targetStatusCode",
        "issue": "Allowed transition conditions not met."
      },
      {
        "field": "pendingDocumentCount",
        "issue": "2 mandatory documents are still unresolved."
      },
      {
        "field": "approvedAiOutputId",
        "issue": "AI readiness summary has not been approved by a human reviewer."
      }
    ]
  },
  "meta": {
    "correlationId": "4d2bbf58-ea17-4b4d-98e5-f24c56bcc36e",
    "timestamp": "2026-07-03T12:11:45Z"
  }
}
```

---

## 8.4 Error Code Catalog

| Error Code | Description |
|---|---|
| `VALIDATION_ERROR` | One or more request fields failed validation |
| `AUTHENTICATION_REQUIRED` | Authentication missing or invalid |
| `AUTHORIZATION_FAILED` | User lacks permission for endpoint or record scope |
| `RESOURCE_NOT_FOUND` | Requested resource does not exist or is not visible |
| `STATE_CONFLICT` | Request conflicts with current persisted state |
| `WORKFLOW_GATING_FAILED` | Status or closure conditions not satisfied |
| `UNSUPPORTED_FILE_FORMAT` | Uploaded file format is not allowed |
| `FILE_SIZE_LIMIT_EXCEEDED` | Uploaded file exceeds max size |
| `REMARKS_REQUIRED` | Validation remarks required for non-valid status |
| `REASSIGNMENT_REASON_REQUIRED` | Reassignment attempted without reason |
| `AI_OUTPUT_REVIEW_REQUIRED` | AI output must be human-reviewed first |
| `AI_PROVIDER_UNAVAILABLE` | LiteLLM or upstream model unavailable |
| `RATE_LIMIT_EXCEEDED` | Client exceeded allowed request rate |

---

## 9. Security Notes

## 9.1 Authentication
- Bearer token or enterprise SSO-backed token required.
- Tokens must map to authenticated internal users.
- Session timeout and token expiry enforced by platform policy.

## 9.2 Authorization
Role-based access is enforced per endpoint and per record scope:
- **Loan Officer**
  - create applications
  - view/update own or scoped applications
  - register documents
  - derive checklist
  - initiate reminders
- **Operations User**
  - triage search/list
  - validate documents
  - assign/reassign ownership
  - monitor tasks and statuses
  - generate readiness support outputs
- **Relationship Manager**
  - view assigned applications
  - review pending documents
  - generate reminder drafts
  - view tasks for assigned cases
- **Reviewer**
  - validate or review document sufficiency where permitted
  - generate readiness summaries
  - approve AI summaries
  - close / mark ready for review
- **Supervisor/Admin**
  - cross-scope visibility
  - override/configure/governance actions per policy

## 9.3 Data Protection
- TLS required in transit.
- Sensitive data encrypted at rest.
- Reporting responses should mask non-essential PII.
- AI prompts must exclude unnecessary personal data such as DOB, full address, and customer identifiers unless explicitly needed.
- File URIs should not expose direct public storage access; use signed URLs or server-side retrieval.
- Audit logs must be immutable and access-controlled.

## 9.4 AI-Specific Controls
- Store model ID, prompt metadata, generation timestamp, requester, and approval outcome.
- Human approval required before AI output can influence reminder send process or readiness-based workflow decisions.
- AI outputs should be labeled clearly as generated content pending review.
- Rate-limit AI endpoints to control cost and misuse.

---

## 10. Enumerations

### 10.1 Status Codes
- `DRAFT`
- `DOCUMENTS_PENDING`
- `UNDER_VALIDATION`
- `AWAITING_CUSTOMER_RESPONSE`
- `READY_FOR_REVIEW`
- `SENT_FOR_REVIEW`
- `CLOSED`
- `CANCELLED`

### 10.2 Document Validation Status Codes
- `VALID`
- `INVALID`
- `PENDING_REVIEW`
- `RESUBMISSION_REQUIRED`

### 10.3 Requirement Status Codes
- `PENDING`
- `RECEIVED`
- `VALID`
- `INVALID`
- `WAIVED`
- `PARTIAL`
- `PENDING_REVIEW`
- `NOT_REQUIRED`

### 10.4 Closure Outcome Codes
- `READY_FOR_REVIEW`
- `CANCELLED_BY_CUSTOMER`
- `REJECTED_AT_PRE_SCREEN`
- `INCOMPLETE_CLOSED`

### 10.5 Reminder Channel Codes
- `EMAIL`
- `SMS`
- `CALL_NOTE`
- `LETTER`

### 10.6 Priority Codes
- `HIGH`
- `MEDIUM`
- `LOW`

---

## 11. Traceability Hooks

Recommended traceability metadata to persist for downstream mapping:
- `requirementRefs`: e.g. `["REQ-010","REQ-011"]`
- `storyRefs`: e.g. `["US-010","US-011"]`
- `businessRuleRefs`: e.g. `["BR-010","BR-011","BR-017"]`
- `specModule`: e.g. `ai-assisted-communications-and-readiness`
- `apiOperationId`: unique operation code such as `generateReadinessSummary`
- `auditEventId`
- `aiOutputId`
- `testCaseRefs`
- `demoEvidenceRef`

Example internal metadata fragment:
```json
{
  "traceability": {
    "requirementRefs": ["REQ-011"],
    "storyRefs": ["US-011"],
    "businessRuleRefs": ["BR-011", "BR-017"],
    "apiOperationId": "generateReadinessSummary"
  }
}
```

---

## 12. Suggested Operation IDs

| Method | Path | Operation ID |
|---|---|---|
| `POST` | `/applications` | `createApplication` |
| `GET` | `/applications/{applicationId}` | `getApplication` |
| `GET` | `/applications` | `listApplications` |
| `POST` | `/applications/{applicationId}/checklist/derive` | `deriveApplicationChecklist` |
| `GET` | `/applications/{applicationId}/checklist` | `getApplicationChecklist` |
| `POST` | `/applications/{applicationId}/documents` | `registerApplicationDocuments` |
| `POST` | `/applications/{applicationId}/documents/classify` | `classifyApplicationDocuments` |
| `POST` | `/documents/{documentSubmissionId}/validations` | `createDocumentValidation` |
| `GET` | `/applications/{applicationId}/tasks` | `getApplicationTasks` |
| `POST` | `/applications/{applicationId}/assignments` | `assignApplicationOwnership` |
| `GET` | `/applications/{applicationId}/assignments` | `getApplicationAssignments` |
| `POST` | `/applications/{applicationId}/status-transitions` | `transitionApplicationStatus` |
| `GET` | `/applications/{applicationId}/status-history` | `getApplicationStatusHistory` |
| `POST` | `/ai/applications/{applicationId}/reminder-drafts` | `generateReminderDraft` |
| `POST` | `/ai/applications/{applicationId}/readiness-summaries` | `generateReadinessSummary` |
| `POST` | `/ai/outputs/{aiOutputId}/approvals` | `reviewAiOutput` |
| `GET` | `/reports/applications` | `getApplicationReport` |
| `GET` | `/reports/applications/{applicationId}/readiness` | `getApplicationReadinessReport` |
| `POST` | `/applications/{applicationId}/closure` | `closeApplication` |

---

If you want, I can next convert this into:
1. an **OpenAPI 3.0 YAML**, or  
2. a **Postman collection-ready endpoint catalog**.## 13. OpenAPI 3.0 YAML

```yaml
openapi: 3.0.3
info:
  title: AI-Assisted Retail Banking Loan Document Validation & Processing Tracker API
  version: 1.0.0
  description: >
    API specification for intake, checklist derivation, document registration,
    validation, ownership assignment, status tracking, AI-assisted reminder drafts,
    AI-assisted readiness summaries, reporting, and closure of retail banking loan applications.

servers:
  - url: https://api.bank.example.com/v1
    description: Production
  - url: https://sandbox.bank.example.com/v1
    description: Sandbox

tags:
  - name: Applications
  - name: Checklist
  - name: Documents
  - name: Validation
  - name: Tasks
  - name: Assignments
  - name: Status
  - name: AI
  - name: Reports
  - name: Closure

security:
  - bearerAuth: []

paths:
  /applications:
    post:
      tags: [Applications]
      operationId: createApplication
      summary: Create a loan application
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateApplicationRequest'
      responses:
        '201':
          description: Application created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '409':
          $ref: '#/components/responses/Conflict'
    get:
      tags: [Applications]
      operationId: listApplications
      summary: List loan applications
      parameters:
        - in: query
          name: status
          schema:
            $ref: '#/components/schemas/ApplicationStatus'
        - in: query
          name: ownerUserId
          schema:
            type: string
        - in: query
          name: productType
          schema:
            type: string
        - in: query
          name: branchCode
          schema:
            type: string
        - in: query
          name: priority
          schema:
            $ref: '#/components/schemas/PriorityCode'
        - in: query
          name: completenessFrom
          schema:
            type: integer
            minimum: 0
            maximum: 100
        - in: query
          name: completenessTo
          schema:
            type: integer
            minimum: 0
            maximum: 100
        - in: query
          name: page
          schema:
            type: integer
            minimum: 1
            default: 1
        - in: query
          name: pageSize
          schema:
            type: integer
            minimum: 1
            maximum: 200
            default: 20
      responses:
        '200':
          description: Applications retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationListResponse'

  /applications/{applicationId}:
    get:
      tags: [Applications]
      operationId: getApplication
      summary: Get a loan application by ID
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Application details
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/checklist/derive:
    post:
      tags: [Checklist]
      operationId: deriveApplicationChecklist
      summary: Derive required checklist for an application
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Checklist derived
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/checklist:
    get:
      tags: [Checklist]
      operationId: getApplicationChecklist
      summary: Get application checklist and requirement status
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Checklist retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/documents:
    post:
      tags: [Documents]
      operationId: registerApplicationDocuments
      summary: Register uploaded or received documents
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RegisterDocumentsRequest'
      responses:
        '201':
          description: Documents registered
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentRegistrationResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/documents/classify:
    post:
      tags: [Documents]
      operationId: classifyApplicationDocuments
      summary: Classify application documents into configured document types
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ClassifyDocumentsRequest'
      responses:
        '200':
          description: Documents classified
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ClassifyDocumentsResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '404':
          $ref: '#/components/responses/NotFound'

  /documents/{documentSubmissionId}/validations:
    post:
      tags: [Validation]
      operationId: createDocumentValidation
      summary: Create a validation decision for a submitted document
      parameters:
        - $ref: '#/components/parameters/DocumentSubmissionId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateDocumentValidationRequest'
      responses:
        '201':
          description: Validation recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentValidationResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/tasks:
    get:
      tags: [Tasks]
      operationId: getApplicationTasks
      summary: Get pending and completed tasks for an application
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Tasks retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationTasksResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/assignments:
    post:
      tags: [Assignments]
      operationId: assignApplicationOwnership
      summary: Assign or reassign application ownership
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateAssignmentRequest'
      responses:
        '201':
          description: Assignment created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '404':
          $ref: '#/components/responses/NotFound'
    get:
      tags: [Assignments]
      operationId: getApplicationAssignments
      summary: Get ownership history for an application
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Assignment history retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentListResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/status-transitions:
    post:
      tags: [Status]
      operationId: transitionApplicationStatus
      summary: Transition application to a new status
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/StatusTransitionRequest'
      responses:
        '201':
          description: Status transitioned
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusTransitionResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '409':
          $ref: '#/components/responses/Conflict'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/status-history:
    get:
      tags: [Status]
      operationId: getApplicationStatusHistory
      summary: Get application status history
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Status history retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusHistoryResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /ai/applications/{applicationId}/reminder-drafts:
    post:
      tags: [AI]
      operationId: generateReminderDraft
      summary: Generate AI reminder draft for missing or invalid documents
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GenerateReminderDraftRequest'
      responses:
        '201':
          description: Reminder draft generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutputResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '429':
          $ref: '#/components/responses/TooManyRequests'
        '404':
          $ref: '#/components/responses/NotFound'

  /ai/applications/{applicationId}/readiness-summaries:
    post:
      tags: [AI]
      operationId: generateReadinessSummary
      summary: Generate AI readiness summary for reviewer
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: false
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GenerateReadinessSummaryRequest'
      responses:
        '201':
          description: Readiness summary generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutputResponse'
        '429':
          $ref: '#/components/responses/TooManyRequests'
        '404':
          $ref: '#/components/responses/NotFound'

  /ai/outputs/{aiOutputId}/approvals:
    post:
      tags: [AI]
      operationId: reviewAiOutput
      summary: Approve or reject AI-generated output
      parameters:
        - $ref: '#/components/parameters/AiOutputId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ReviewAiOutputRequest'
      responses:
        '201':
          description: AI output review recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiApprovalResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '404':
          $ref: '#/components/responses/NotFound'

  /reports/applications:
    get:
      tags: [Reports]
      operationId: getApplicationReport
      summary: Get application reporting dataset
      parameters:
        - in: query
          name: fromDate
          schema:
            type: string
            format: date
        - in: query
          name: toDate
          schema:
            type: string
            format: date
        - in: query
          name: branchCode
          schema:
            type: string
        - in: query
          name: productType
          schema:
            type: string
        - in: query
          name: status
          schema:
            $ref: '#/components/schemas/ApplicationStatus'
        - in: query
          name: ownerUserId
          schema:
            type: string
      responses:
        '200':
          description: Report generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationReportResponse'

  /reports/applications/{applicationId}/readiness:
    get:
      tags: [Reports]
      operationId: getApplicationReadinessReport
      summary: Get readiness report for one application
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Readiness report retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationReadinessReportResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/closure:
    post:
      tags: [Closure]
      operationId: closeApplication
      summary: Close or cancel an application
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CloseApplicationRequest'
      responses:
        '201':
          description: Application closed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/CloseApplicationResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '409':
          $ref: '#/components/responses/Conflict'
        '404':
          $ref: '#/components/responses/NotFound'

components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

  parameters:
    ApplicationId:
      in: path
      name: applicationId
      required: true
      schema:
        type: string
        format: uuid
    DocumentSubmissionId:
      in: path
      name: documentSubmissionId
      required: true
      schema:
        type: string
        format: uuid
    AiOutputId:
      in: path
      name: aiOutputId
      required: true
      schema:
        type: string
        format: uuid

  responses:
    BadRequest:
      description: Invalid request
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    NotFound:
      description: Resource not found
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    Conflict:
      description: Business rule conflict
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    TooManyRequests:
      description: Rate limit exceeded
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'

  schemas:
    ApplicationStatus:
      type: string
      enum:
        - DRAFT
        - DOCUMENTS_PENDING
        - UNDER_VALIDATION
        - AWAITING_CUSTOMER_RESPONSE
        - READY_FOR_REVIEW
        - SENT_FOR_REVIEW
        - CLOSED
        - CANCELLED

    DocumentValidationStatus:
      type: string
      enum:
        - VALID
        - INVALID
        - PENDING_REVIEW
        - RESUBMISSION_REQUIRED

    RequirementStatus:
      type: string
      enum:
        - PENDING
        - RECEIVED
        - VALID
        - INVALID
        - WAIVED
        - PARTIAL
        - PENDING_REVIEW
        - NOT_REQUIRED

    ClosureOutcomeCode:
      type: string
      enum:
        - READY_FOR_REVIEW
        - CANCELLED_BY_CUSTOMER
        - REJECTED_AT_PRE_SCREEN
        - INCOMPLETE_CLOSED

    ReminderChannelCode:
      type: string
      enum:
        - EMAIL
        - SMS
        - CALL_NOTE
        - LETTER

    PriorityCode:
      type: string
      enum:
        - HIGH
        - MEDIUM
        - LOW

    Traceability:
      type: object
      properties:
        requirementRefs:
          type: array
          items:
            type: string
        storyRefs:
          type: array
          items:
            type: string
        businessRuleRefs:
          type: array
          items:
            type: string
        specModule:
          type: string
        apiOperationId:
          type: string
        auditEventId:
          type: string
        aiOutputId:
          type: string
        testCaseRefs:
          type: array
          items:
            type: string
        demoEvidenceRef:
          type: string

    Applicant:
      type: object
      required:
        - applicantName
        - mobileNumber
      properties:
        applicantName:
          type: string
          maxLength: 150
        customerId:
          type: string
        mobileNumber:
          type: string
          maxLength: 20
        email:
          type: string
          format: email
        panMasked:
          type: string
        addressLine1:
          type: string
        city:
          type: string
        state:
          type: string
        postalCode:
          type: string

    LoanDetails:
      type: object
      required:
        - productType
        - requestedAmount
        - employmentType
      properties:
        productType:
          type: string
          example: HOME_LOAN
        requestedAmount:
          type: number
          format: double
          minimum: 0
        currency:
          type: string
          default: INR
        employmentType:
          type: string
          example: SALARIED
        branchCode:
          type: string
        intakeDate:
          type: string
          format: date

    CreateApplicationRequest:
      type: object
      required:
        - applicant
        - loanDetails
        - createdBy
      properties:
        applicant:
          $ref: '#/components/schemas/Applicant'
        loanDetails:
          $ref: '#/components/schemas/LoanDetails'
        createdBy:
          type: string
        notes:
          type: string
        traceability:
          $ref: '#/components/schemas/Traceability'

    ApplicationSummary:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        applicationReference:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        priority:
          $ref: '#/components/schemas/PriorityCode'
        applicantName:
          type: string
        productType:
          type: string
        requestedAmount:
          type: number
        branchCode:
          type: string
        ownerUserId:
          type: string
        completenessPercent:
          type: integer
        pendingRequirementCount:
          type: integer
        createdAt:
          type: string
          format: date-time

    ApplicationResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            applicationId:
              type: string
              format: uuid
            applicationReference:
              type: string
            status:
              $ref: '#/components/schemas/ApplicationStatus'
            priority:
              $ref: '#/components/schemas/PriorityCode'
            applicant:
              $ref: '#/components/schemas/Applicant'
            loanDetails:
              $ref: '#/components/schemas/LoanDetails'
            ownerUserId:
              type: string
            completenessPercent:
              type: integer
            createdBy:
              type: string
            createdAt:
              type: string
              format: date-time
            updatedAt:
              type: string
              format: date-time
            traceability:
              $ref: '#/components/schemas/Traceability'

    ApplicationListResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationSummary'
        pagination:
          $ref: '#/components/schemas/Pagination'

    ChecklistRequirement:
      type: object
      properties:
        requirementId:
          type: string
          format: uuid
        documentType:
          type: string
        displayName:
          type: string
        mandatory:
          type: boolean
        status:
          $ref: '#/components/schemas/RequirementStatus'
        requiredCount:
          type: integer
        receivedCount:
          type: integer
        validCount:
          type: integer
        pendingReviewCount:
          type: integer
        waivedReason:
          type: string
        remarks:
          type: string

    ChecklistResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            applicationId:
              type: string
              format: uuid
            checklistVersion:
              type: integer
            derivedAt:
              type: string
              format: date-time
            completenessPercent:
              type: integer
            requirements:
              type: array
              items:
                $ref: '#/components/schemas/ChecklistRequirement'

    RegisterDocumentsRequest:
      type: object
      required:
        - submittedBy
        - documents
      properties:
        submittedBy:
          type: string
        source:
          type: string
          example: BRANCH_UPLOAD
        documents:
          type: array
          minItems: 1
          items:
            $ref: '#/components/schemas/DocumentRegistrationItem'
        traceability:
          $ref: '#/components/schemas/Traceability'

    DocumentRegistrationItem:
      type: object
      required:
        - fileName
        - fileUrl
        - documentType
        - receivedDate
      properties:
        fileName:
          type: string
        fileUrl:
          type: string
          format: uri
        mimeType:
          type: string
        documentType:
          type: string
        receivedDate:
          type: string
          format: date
        version:
          type: integer
          minimum: 1
        remarks:
          type: string

    DocumentSubmission:
      type: object
      properties:
        documentSubmissionId:
          type: string
          format: uuid
        documentType:
          type: string
        fileName:
          type: string
        fileUrl:
          type: string
        version:
          type: integer
        source:
          type: string
        receivedDate:
          type: string
          format: date
        validationStatus:
          $ref: '#/components/schemas/DocumentValidationStatus'

    DocumentRegistrationResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            applicationId:
              type: string
              format: uuid
            documents:
              type: array
              items:
                $ref: '#/components/schemas/DocumentSubmission'

    ClassifyDocumentsRequest:
      type: object
      required:
        - documentSubmissionIds
      properties:
        documentSubmissionIds:
          type: array
          items:
            type: string
            format: uuid
        classifiedBy:
          type: string
        traceability:
          $ref: '#/components/schemas/Traceability'

    ClassifyDocumentsResponse:
      type: object
      properties:
        data:
          type: array
          items:
            type: object
            properties:
              documentSubmissionId:
                type: string
                format: uuid
              predictedDocumentType:
                type: string
              confidenceScore:
                type: number
                format: float
              finalDocumentType:
                type: string
              reviewRequired:
                type: boolean

    CreateDocumentValidationRequest:
      type: object
      required:
        - validationStatus
        - validatedBy
      properties:
        validationStatus:
          $ref: '#/components/schemas/DocumentValidationStatus'
        validatedBy:
          type: string
        remarks:
          type: string
        checks:
          type: object
          properties:
            legible:
              type: boolean
            recencyAccepted:
              type: boolean
            applicantNameMatched:
              type: boolean
            mandatoryFieldsPresent:
              type: boolean
            acceptableFormat:
              type: boolean
        traceability:
          $ref: '#/components/schemas/Traceability'

    DocumentValidationResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            validationId:
              type: string
              format: uuid
            documentSubmissionId:
              type: string
              format: uuid
            validationStatus:
              $ref: '#/components/schemas/DocumentValidationStatus'
            validatedBy:
              type: string
            validatedAt:
              type: string
              format: date-time
            remarks:
              type: string

    ApplicationTask:
      type: object
      properties:
        taskId:
          type: string
          format: uuid
        taskType:
          type: string
        description:
          type: string
        status:
          type: string
        dueDate:
          type: string
          format: date
        assignedTo:
          type: string
        priority:
          $ref: '#/components/schemas/PriorityCode'

    ApplicationTasksResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationTask'

    CreateAssignmentRequest:
      type: object
      required:
        - assignedTo
        - assignedBy
        - roleCode
      properties:
        assignedTo:
          type: string
        assignedBy:
          type: string
        roleCode:
          type: string
          example: LOAN_OFFICER
        remarks:
          type: string
        traceability:
          $ref: '#/components/schemas/Traceability'

    AssignmentResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            assignmentId:
              type: string
              format: uuid
            applicationId:
              type: string
              format: uuid
            assignedTo:
              type: string
            assignedBy:
              type: string
            roleCode:
              type: string
            active:
              type: boolean
            assignedAt:
              type: string
              format: date-time
            remarks:
              type: string

    AssignmentListResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/AssignmentResponse/properties/data'

    StatusTransitionRequest:
      type: object
      required:
        - toStatus
        - changedBy
      properties:
        toStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        changedBy:
          type: string
        reasonCode:
          type: string
        remarks:
          type: string
        traceability:
          $ref: '#/components/schemas/Traceability'

    StatusTransitionResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            statusHistoryId:
              type: string
              format: uuid
            applicationId:
              type: string
              format: uuid
            fromStatus:
              $ref: '#/components/schemas/ApplicationStatus'
            toStatus:
              $ref: '#/components/schemas/ApplicationStatus'
            changedBy:
              type: string
            changedAt:
              type: string
              format: date-time
            reasonCode:
              type: string
            remarks:
              type: string

    StatusHistoryResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/StatusTransitionResponse/properties/data'

    GenerateReminderDraftRequest:
      type: object
      required:
        - requestedBy
        - channel
      properties:
        requestedBy:
          type: string
        channel:
          $ref: '#/components/schemas/ReminderChannelCode'
        preferredLanguage:
          type: string
          example: en-IN
        customInstructions:
          type: string
        traceability:
          $ref: '#/components/schemas/Traceability'

    GenerateReadinessSummaryRequest:
      type: object
      properties:
        requestedBy:
          type: string
        customInstructions:
          type: string
        traceability:
          $ref: '#/components/schemas/Traceability'

    AiOutputResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            aiOutputId:
              type: string
              format: uuid
            applicationId:
              type: string
              format: uuid
            outputType:
              type: string
              example: REMINDER_DRAFT
            modelId:
              type: string
            promptVersion:
              type: string
            generatedText:
              type: string
            approvalStatus:
              type: string
              example: PENDING_HUMAN_REVIEW
            generatedAt:
              type: string
              format: date-time
            requestedBy:
              type: string
            warnings:
              type: array
              items:
                type: string

    ReviewAiOutputRequest:
      type: object
      required:
        - reviewedBy
        - decision
      properties:
        reviewedBy:
          type: string
        decision:
          type: string
          enum: [APPROVED, REJECTED]
        remarks:
          type: string
        approvedContent:
          type: string
        traceability:
          $ref: '#/components/schemas/Traceability'

    AiApprovalResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            aiApprovalId:
              type: string
              format: uuid
            aiOutputId:
              type: string
              format: uuid
            decision:
              type: string
            reviewedBy:
              type: string
            reviewedAt:
              type: string
              format: date-time
            remarks:
              type: string

    ApplicationReportRow:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        applicationReference:
          type: string
        applicantName:
          type: string
        branchCode:
          type: string
        productType:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        ownerUserId:
          type: string
        completenessPercent:
          type: integer
        pendingRequirementCount:
          type: integer
        invalidDocumentCount:
          type: integer
        lastReminderDate:
          type: string
          format: date
        createdAt:
          type: string
          format: date-time

    ApplicationReportResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationReportRow'

    ApplicationReadinessReportResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            applicationId:
              type: string
              format: uuid
            applicationReference:
              type: string
            completenessPercent:
              type: integer
            readyForReview:
              type: boolean
            pendingRequirements:
              type: array
              items:
                type: string
            invalidRequirements:
              type: array
              items:
                type: string
            aiSummary:
              type: string

    CloseApplicationRequest:
      type: object
      required:
        - outcomeCode
        - closedBy
      properties:
        outcomeCode:
          $ref: '#/components/schemas/ClosureOutcomeCode'
        closedBy:
          type: string
        remarks:
          type: string
        traceability:
          $ref: '#/components/schemas/Traceability'

    CloseApplicationResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            closureId:
              type: string
              format: uuid
            applicationId:
              type: string
              format: uuid
            outcomeCode:
              $ref: '#/components/schemas/ClosureOutcomeCode'
            closedBy:
              type: string
            closedAt:
              type: string
              format: date-time
            finalStatus:
              $ref: '#/components/schemas/ApplicationStatus'
            remarks:
              type: string

    Pagination:
      type: object
      properties:
        page:
          type: integer
        pageSize:
          type: integer
        totalRecords:
          type: integer
        totalPages:
          type: integer

    ErrorResponse:
      type: object
      properties:
        error:
          type: object
          properties:
            code:
              type: string
            message:
              type: string
            details:
              type: array
              items:
                type: string
            traceId:
              type: string
```

---

## 14. Sample API Payloads

### 14.1 Create Application Request
```json
{
  "applicant": {
    "applicantName": "Rajesh Kumar",
    "customerId": "CUST-100245",
    "mobileNumber": "+919812345678",
    "email": "rajesh.kumar@example.com",
    "panMasked": "ABCDE1234X",
    "addressLine1": "Flat 203, Green Residency",
    "city": "Pune",
    "state": "Maharashtra",
    "postalCode": "411045"
  },
  "loanDetails": {
    "productType": "HOME_LOAN",
    "requestedAmount": 5000000,
    "currency": "INR",
    "employmentType": "SALARIED",
    "branchCode": "PUNE001",
    "intakeDate": "2026-07-03"
  },
  "createdBy": "user.loanofficer01",
  "notes": "Initial intake completed at branch."
}
```

### 14.2 Create Application Response
```json
{
  "data": {
    "applicationId": "8e6698a8-7fb1-4b31-a6ec-06f6d8e2e5e9",
    "applicationReference": "HL-PUNE001-20260703-0001",
    "status": "DOCUMENTS_PENDING",
    "priority": "MEDIUM",
    "applicant": {
      "applicantName": "Rajesh Kumar",
      "customerId": "CUST-100245",
      "mobileNumber": "+919812345678",
      "email": "rajesh.kumar@example.com"
    },
    "loanDetails": {
      "productType": "HOME_LOAN",
      "requestedAmount": 5000000,
      "currency": "INR",
      "employmentType": "SALARIED",
      "branchCode": "PUNE001",
      "intakeDate": "2026-07-03"
    },
    "ownerUserId": "user.loanofficer01",
    "completenessPercent": 0,
    "createdBy": "user.loanofficer01",
    "createdAt": "2026-07-03T10:15:11Z",
    "updatedAt": "2026-07-03T10:15:11Z"
  }
}
```

### 14.3 Register Documents Request
```json
{
  "submittedBy": "user.loanofficer01",
  "source": "BRANCH_UPLOAD",
  "documents": [
    {
      "fileName": "rajesh_pan_card.pdf",
      "fileUrl": "https://files.bank.example.com/docs/rajesh_pan_card.pdf",
      "mimeType": "application/pdf",
      "documentType": "KYC",
      "receivedDate": "2026-07-03",
      "version": 1,
      "remarks": "PAN card copy"
    },
    {
      "fileName": "salary_slip_jun_2026.pdf",
      "fileUrl": "https://files.bank.example.com/docs/salary_slip_jun_2026.pdf",
      "mimeType": "application/pdf",
      "documentType": "SALARY_SLIP",
      "receivedDate": "2026-07-03",
      "version": 1,
      "remarks": "June salary slip"
    }
  ]
}
```

### 14.4 AI Reminder Draft Response
```json
{
  "data": {
    "aiOutputId": "4d95cb36-9776-4df9-bf66-746ee8dba349",
    "applicationId": "8e6698a8-7fb1-4b31-a6ec-06f6d8e2e5e9",
    "outputType": "REMINDER_DRAFT",
    "modelId": "gpt-4.1-mini",
    "promptVersion": "reminder-v3",
    "generatedText": "Dear Rajesh Kumar, we have received your KYC and salary slips. Please submit your bank statements and address proof to help us proceed with your home loan application.",
    "approvalStatus": "PENDING_HUMAN_REVIEW",
    "generatedAt": "2026-07-03T10:40:15Z",
    "requestedBy": "user.rm01",
    "warnings": [
      "AI generated content requires human approval before sending."
    ]
  }
}
```

### 14.5 Close Application Request
```json
{
  "outcomeCode": "READY_FOR_REVIEW",
  "closedBy": "user.loanofficer01",
  "remarks": "All mandatory documents validated and application moved to review readiness completion."
}
```

---

## 15. Validation and Error Semantics

| Error Code | HTTP Status | Description |
|---|---:|---|
| `APP-400-001` | 400 | Missing mandatory field in request |
| `APP-400-002` | 400 | Invalid enum or malformed field value |
| `APP-400-003` | 400 | Validation remarks required for non-valid document outcome |
| `APP-400-004` | 400 | Invalid file metadata or unsupported document format |
| `APP-404-001` | 404 | Application not found |
| `APP-404-002` | 404 | Document submission not found |
| `APP-404-003` | 404 | AI output not found |
| `APP-409-001` | 409 | Invalid status transition |
| `APP-409-002` | 409 | Closure not permitted in current status |
| `APP-409-003` | 409 | Review approval required before AI output usage |
| `APP-429-001` | 429 | AI generation rate limit exceeded |

Example error:
```json
{
  "error": {
    "code": "APP-409-003",
    "message": "Review approval required before AI output usage.",
    "details": [
      "AI reminder draft 4d95cb36-9776-4df9-bf66-746ee8dba349 is still pending review."
    ],
    "traceId": "trc-20260703-104501-001"
  }
}
```

---

## 16. API-to-Requirement Mapping

| Operation ID | Primary Requirements | Related Stories | Business Rules |
|---|---|---|---|
| `createApplication` | FR-1 | Loan Officer creates loan application | BR-001, BR-002 |
| `deriveApplicationChecklist` | FR-2, FR-4 | Missing document identification | BR-003, BR-004 |
| `registerApplicationDocuments` | FR-3 | Register received documents | BR-005, BR-006 |
| `classifyApplicationDocuments` | FR-2 | Auto classify documents | BR-007 |
| `createDocumentValidation` | FR-5 | Validate submitted documents | BR-008, BR-009 |
| `assignApplicationOwnership` | FR-6 | Assign applications to owners | BR-010 |
| `transitionApplicationStatus` | FR-7 | Move through document collection workflow | BR-011, BR-012 |
| `getApplicationTasks` | FR-4, FR-6, FR-7 | Action tracking | BR-013 |
| `generateReminderDraft` | FR-8 | AI-generated customer reminder | BR-014, BR-017 |
| `generateReadinessSummary` | FR-9 | AI reviewer readiness summary | BR-015, BR-017 |
| `reviewAiOutput` | FR-8, FR-9 | Human review of AI outputs | BR-017 |
| `getApplicationReport` | FR-10 | Reporting and monitoring | BR-016 |
| `closeApplication` | FR-11 | Closure of complete/incomplete application | BR-018 |

---

## 17. Non-Functional API Notes

- All timestamps should be stored and returned in UTC ISO-8601 format.
- All list endpoints should support deterministic ordering; default sort should be newest application first unless overridden.
- PII fields must be masked in logs and restricted in non-production environments.
- File upload should preferably use pre-signed object storage URLs; file binary transfer is out of scope for this metadata API spec.
- AI prompt templates and model routing configurations must be version-controlled.
- Human approval events must be auditable and retained according to bank compliance policy.
- All state-changing endpoints should emit audit events with actor, action, entity, before-state, after-state, and correlation ID.
- Idempotency keys are recommended for `POST /applications`, `POST /applications/{applicationId}/documents`, and AI generation endpoints.

---

## 18. Postman Collection-Ready Endpoint Catalog

| Name | Method | Path | Auth | Body |
|---|---|---|---|---|
| Create Application | POST | `/applications` | Bearer JWT | `CreateApplicationRequest` |
| List Applications | GET | `/applications` | Bearer JWT | None |
| Get Application | GET | `/applications/{applicationId}` | Bearer JWT | None |
| Derive Checklist | POST | `/applications/{applicationId}/checklist/derive` | Bearer JWT | None |
| Get Checklist | GET | `/applications/{applicationId}/checklist` | Bearer JWT | None |
| Register Documents | POST | `/applications/{applicationId}/documents` | Bearer JWT | `RegisterDocumentsRequest` |
| Classify Documents | POST | `/applications/{applicationId}/documents/classify` | Bearer JWT | `ClassifyDocumentsRequest` |
| Create Document Validation | POST | `/documents/{documentSubmissionId}/validations` | Bearer JWT | `CreateDocumentValidationRequest` |
| Get Application Tasks | GET | `/applications/{applicationId}/tasks` | Bearer JWT | None |
| Assign Application Ownership | POST | `/applications/{applicationId}/assignments` | Bearer JWT | `CreateAssignmentRequest` |
| Get Application Assignments | GET | `/applications/{applicationId}/assignments` | Bearer JWT | None |
| Transition Application Status | POST | `/applications/{applicationId}/status-transitions` | Bearer JWT | `StatusTransitionRequest` |
| Get Application Status History | GET | `/applications/{applicationId}/status-history` | Bearer JWT | None |
| Generate Reminder Draft | POST | `/ai/applications/{applicationId}/reminder-drafts` | Bearer JWT | `GenerateReminderDraftRequest` |
| Generate Readiness Summary | POST | `/ai/applications/{applicationId}/readiness-summaries` | Bearer JWT | `GenerateReadinessSummaryRequest` |
| Review AI Output | POST | `/ai/outputs/{aiOutputId}/approvals` | Bearer JWT | `ReviewAiOutputRequest` |
| Get Application Report | GET | `/reports/applications` | Bearer JWT | None |
| Get Application Readiness Report | GET | `/reports/applications/{applicationId}/readiness` | Bearer JWT | None |
| Close Application | POST | `/applications/{applicationId}/closure` | Bearer JWT | `CloseApplicationRequest` |

---

## 19. Assumptions

- Loan review decisioning itself is out of scope; this API ends at readiness tracking and closure.
- OCR/content extraction may be integrated later; current classification endpoint supports manual, rules-based, or AI-assisted classification patterns.
- Multi-applicant/co-applicant support can be added in a future version; current base contract assumes one primary applicant.
- External SMS/email delivery providers are not defined here; generated reminder content may be handed off to a separate communication service after approval.
- Branch, user, and role masters are assumed to exist in upstream identity/reference systems.
- Compliance retention, encryption, and maker-checker controls should be implemented per bank enterprise standards.## 20. OpenAPI 3.0.3 Skeleton

```yaml
openapi: 3.0.3
info:
  title: Retail Banking Loan Document Validation & Processing Tracker API
  version: 1.0.0
  description: >
    API for managing retail loan application intake, document checklist derivation,
    document registration and validation, ownership assignment, status tracking,
    AI-generated reminder drafts, readiness summaries, reporting, and closure.
servers:
  - url: https://api.bank.example.com/loan-doc-tracker/v1
    description: Production
  - url: https://uat-api.bank.example.com/loan-doc-tracker/v1
    description: UAT
tags:
  - name: Applications
  - name: Checklists
  - name: Documents
  - name: Tasks
  - name: Assignments
  - name: Status
  - name: AI
  - name: Reports
  - name: Closure
security:
  - bearerAuth: []
paths:
  /applications:
    post:
      tags: [Applications]
      summary: Create a loan application
      operationId: createApplication
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
        - $ref: '#/components/parameters/XCorrelationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateApplicationRequest'
      responses:
        '201':
          description: Application created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '409': { $ref: '#/components/responses/Conflict' }
    get:
      tags: [Applications]
      summary: List applications
      operationId: listApplications
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/Page'
        - $ref: '#/components/parameters/PageSize'
        - $ref: '#/components/parameters/ProductCode'
        - $ref: '#/components/parameters/BranchCode'
        - $ref: '#/components/parameters/OwnerUserId'
        - $ref: '#/components/parameters/ApplicationStatus'
        - $ref: '#/components/parameters/CompletenessState'
        - $ref: '#/components/parameters/Priority'
      responses:
        '200':
          description: Applications retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationListResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }

  /applications/{applicationId}:
    get:
      tags: [Applications]
      summary: Get application by ID
      operationId: getApplication
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Application retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /applications/{applicationId}/checklist/derive:
    post:
      tags: [Checklists]
      summary: Derive required document checklist
      operationId: deriveChecklist
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Checklist derived
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /applications/{applicationId}/checklist:
    get:
      tags: [Checklists]
      summary: Get required checklist for application
      operationId: getChecklist
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Checklist retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /applications/{applicationId}/documents:
    post:
      tags: [Documents]
      summary: Register submitted documents
      operationId: registerDocuments
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RegisterDocumentsRequest'
      responses:
        '201':
          description: Documents registered
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/RegisterDocumentsResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /applications/{applicationId}/documents/classify:
    post:
      tags: [Documents]
      summary: Classify documents for an application
      operationId: classifyDocuments
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ClassifyDocumentsRequest'
      responses:
        '200':
          description: Documents classified
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ClassifyDocumentsResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /documents/{documentSubmissionId}/validations:
    post:
      tags: [Documents]
      summary: Create document validation result
      operationId: createDocumentValidation
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/DocumentSubmissionId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateDocumentValidationRequest'
      responses:
        '201':
          description: Document validation recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentValidationResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /applications/{applicationId}/tasks:
    get:
      tags: [Tasks]
      summary: Get tasks for an application
      operationId: getApplicationTasks
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Tasks retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TaskListResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /applications/{applicationId}/assignments:
    post:
      tags: [Assignments]
      summary: Assign application ownership
      operationId: createAssignment
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateAssignmentRequest'
      responses:
        '201':
          description: Assignment created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }
    get:
      tags: [Assignments]
      summary: Get assignment history for an application
      operationId: getAssignments
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Assignments retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentListResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /applications/{applicationId}/status-transitions:
    post:
      tags: [Status]
      summary: Transition application status
      operationId: transitionApplicationStatus
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/StatusTransitionRequest'
      responses:
        '201':
          description: Status transitioned
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusTransitionResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }
        '422': { $ref: '#/components/responses/UnprocessableEntity' }

  /applications/{applicationId}/status-history:
    get:
      tags: [Status]
      summary: Get application status history
      operationId: getStatusHistory
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Status history retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusHistoryResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /ai/applications/{applicationId}/reminder-drafts:
    post:
      tags: [AI]
      summary: Generate AI reminder draft
      operationId: generateReminderDraft
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GenerateReminderDraftRequest'
      responses:
        '201':
          description: Reminder draft generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutputResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /ai/applications/{applicationId}/readiness-summaries:
    post:
      tags: [AI]
      summary: Generate AI readiness summary
      operationId: generateReadinessSummary
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GenerateReadinessSummaryRequest'
      responses:
        '201':
          description: Readiness summary generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutputResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /ai/outputs/{aiOutputId}/approvals:
    post:
      tags: [AI]
      summary: Approve or reject AI output
      operationId: reviewAiOutput
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/AiOutputId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ReviewAiOutputRequest'
      responses:
        '201':
          description: AI output review recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutputReviewResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /reports/applications:
    get:
      tags: [Reports]
      summary: Get application report
      operationId: getApplicationReport
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/FromDate'
        - $ref: '#/components/parameters/ToDate'
        - $ref: '#/components/parameters/BranchCode'
        - $ref: '#/components/parameters/ProductCode'
        - $ref: '#/components/parameters/ApplicationStatus'
        - $ref: '#/components/parameters/OwnerUserId'
      responses:
        '200':
          description: Report retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationReportResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }

  /reports/applications/{applicationId}/readiness:
    get:
      tags: [Reports]
      summary: Get readiness report for application
      operationId: getApplicationReadinessReport
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Readiness report retrieved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ReadinessReportResponse'
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }

  /applications/{applicationId}/closure:
    post:
      tags: [Closure]
      summary: Close application
      operationId: closeApplication
      parameters:
        - $ref: '#/components/parameters/XCorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CloseApplicationRequest'
      responses:
        '201':
          description: Application closed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationClosureResponse'
        '400': { $ref: '#/components/responses/BadRequest' }
        '401': { $ref: '#/components/responses/Unauthorized' }
        '404': { $ref: '#/components/responses/NotFound' }
        '422': { $ref: '#/components/responses/UnprocessableEntity' }

components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

  parameters:
    XCorrelationId:
      name: X-Correlation-Id
      in: header
      required: false
      schema:
        type: string
        maxLength: 100
    IdempotencyKey:
      name: Idempotency-Key
      in: header
      required: false
      schema:
        type: string
        maxLength: 100
    ApplicationId:
      name: applicationId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    DocumentSubmissionId:
      name: documentSubmissionId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    AiOutputId:
      name: aiOutputId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    Page:
      name: page
      in: query
      required: false
      schema:
        type: integer
        minimum: 1
        default: 1
    PageSize:
      name: pageSize
      in: query
      required: false
      schema:
        type: integer
        minimum: 1
        maximum: 200
        default: 20
    ProductCode:
      name: productCode
      in: query
      required: false
      schema:
        type: string
    BranchCode:
      name: branchCode
      in: query
      required: false
      schema:
        type: string
    OwnerUserId:
      name: ownerUserId
      in: query
      required: false
      schema:
        type: string
    ApplicationStatus:
      name: status
      in: query
      required: false
      schema:
        $ref: '#/components/schemas/ApplicationStatus'
    CompletenessState:
      name: completenessState
      in: query
      required: false
      schema:
        $ref: '#/components/schemas/CompletenessState'
    Priority:
      name: priority
      in: query
      required: false
      schema:
        $ref: '#/components/schemas/Priority'
    FromDate:
      name: fromDate
      in: query
      required: false
      schema:
        type: string
        format: date
    ToDate:
      name: toDate
      in: query
      required: false
      schema:
        type: string
        format: date

  responses:
    BadRequest:
      description: Invalid request
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    Unauthorized:
      description: Authentication required or failed
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    NotFound:
      description: Resource not found
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    Conflict:
      description: Resource conflict or duplicate request
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    UnprocessableEntity:
      description: Business rule violation
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'

  schemas:
    ApplicationStatus:
      type: string
      enum:
        - NEW
        - IN_PROGRESS
        - PENDING_CUSTOMER
        - PENDING_INTERNAL_REVIEW
        - READY_FOR_REVIEW
        - ON_HOLD
        - CLOSED
        - CANCELLED

    CompletenessState:
      type: string
      enum:
        - NOT_STARTED
        - PARTIAL
        - COMPLETE
        - NEEDS_REWORK

    Priority:
      type: string
      enum:
        - LOW
        - MEDIUM
        - HIGH
        - URGENT

    ValidationOutcome:
      type: string
      enum:
        - VALID
        - INVALID
        - PENDING_REVIEW
        - RESUBMISSION_REQUIRED

    AiOutputType:
      type: string
      enum:
        - REMINDER_DRAFT
        - READINESS_SUMMARY

    AiReviewDecision:
      type: string
      enum:
        - APPROVED
        - REJECTED
        - NEEDS_EDIT

    ClosureReason:
      type: string
      enum:
        - READY_FOR_REVIEW_COMPLETED
        - CUSTOMER_WITHDREW
        - EXPIRED
        - DUPLICATE
        - REJECTED_PRE_REVIEW
        - OTHER

    Applicant:
      type: object
      required:
        - fullName
        - mobileNumber
      properties:
        fullName:
          type: string
          maxLength: 150
        mobileNumber:
          type: string
          pattern: '^[0-9]{10}$'
        email:
          type: string
          format: email
        pan:
          type: string
          maxLength: 10
        employmentType:
          type: string
          enum: [SALARIED, SELF_EMPLOYED, OTHER]

    CreateApplicationRequest:
      type: object
      required:
        - applicant
        - productCode
        - requestedAmount
        - branchCode
        - intakeDate
      properties:
        applicant:
          $ref: '#/components/schemas/Applicant'
        productCode:
          type: string
          example: HOME_LOAN
        requestedAmount:
          type: number
          format: double
          minimum: 1
        branchCode:
          type: string
        intakeDate:
          type: string
          format: date
        sourceChannel:
          type: string
          enum: [BRANCH, DSA, ONLINE, PHONE]
        notes:
          type: string
          maxLength: 1000

    ApplicationSummary:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        applicationReference:
          type: string
        applicantName:
          type: string
        productCode:
          type: string
        requestedAmount:
          type: number
        branchCode:
          type: string
        ownerUserId:
          type: string
          nullable: true
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessState:
          $ref: '#/components/schemas/CompletenessState'
        completionPercent:
          type: integer
          minimum: 0
          maximum: 100
        priority:
          $ref: '#/components/schemas/Priority'
        createdAt:
          type: string
          format: date-time
        updatedAt:
          type: string
          format: date-time

    ApplicationResponse:
      type: object
      properties:
        data:
          allOf:
            - $ref: '#/components/schemas/ApplicationDetail'
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    ApplicationDetail:
      allOf:
        - $ref: '#/components/schemas/ApplicationSummary'
        - type: object
          properties:
            applicant:
              $ref: '#/components/schemas/Applicant'
            intakeDate:
              type: string
              format: date
            sourceChannel:
              type: string
            notes:
              type: string
            checklistDerived:
              type: boolean

    ApplicationListResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationSummary'
        meta:
          $ref: '#/components/schemas/PaginationMeta'

    ChecklistItem:
      type: object
      properties:
        checklistItemId:
          type: string
          format: uuid
        documentTypeCode:
          type: string
        documentTypeName:
          type: string
        required:
          type: boolean
        minimumRequiredCount:
          type: integer
        receivedCount:
          type: integer
        validCount:
          type: integer
        status:
          type: string
          enum: [MISSING, PARTIAL, RECEIVED, VALIDATED, INVALID, PENDING_REVIEW]
        ruleBasis:
          type: string
        remarks:
          type: string

    ChecklistResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            applicationId:
              type: string
              format: uuid
            checklistVersion:
              type: integer
            derivedAt:
              type: string
              format: date-time
            items:
              type: array
              items:
                $ref: '#/components/schemas/ChecklistItem'
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    DocumentRegistrationItem:
      type: object
      required:
        - fileName
        - documentTypeCode
        - receivedDate
        - source
      properties:
        fileName:
          type: string
          maxLength: 255
        documentTypeCode:
          type: string
        receivedDate:
          type: string
          format: date
        source:
          type: string
          enum: [CUSTOMER_UPLOAD, BRANCH_SCAN, EMAIL, MANUAL_ENTRY]
        mimeType:
          type: string
        storageObjectKey:
          type: string
        fileSizeBytes:
          type: integer
          minimum: 1
        versionLabel:
          type: string
          maxLength: 50
        remarks:
          type: string
          maxLength: 500

    RegisterDocumentsRequest:
      type: object
      required:
        - documents
      properties:
        documents:
          type: array
          minItems: 1
          items:
            $ref: '#/components/schemas/DocumentRegistrationItem'

    RegisteredDocument:
      type: object
      properties:
        documentSubmissionId:
          type: string
          format: uuid
        applicationId:
          type: string
          format: uuid
        documentTypeCode:
          type: string
        fileName:
          type: string
        versionNumber:
          type: integer
        receivedDate:
          type: string
          format: date
        source:
          type: string
        validationStatus:
          $ref: '#/components/schemas/ValidationOutcome'
        createdAt:
          type: string
          format: date-time

    RegisterDocumentsResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/RegisteredDocument'
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    ClassifyDocumentsRequest:
      type: object
      required:
        - documents
      properties:
        mode:
          type: string
          enum: [MANUAL, RULES, AI_ASSISTED]
          default: AI_ASSISTED
        documents:
          type: array
          minItems: 1
          items:
            type: object
            required: [documentSubmissionId]
            properties:
              documentSubmissionId:
                type: string
                format: uuid
              hintDocumentTypeCode:
                type: string

    ClassificationResult:
      type: object
      properties:
        documentSubmissionId:
          type: string
          format: uuid
        predictedDocumentTypeCode:
          type: string
        confidenceScore:
          type: number
          format: double
        classifierMode:
          type: string
        requiresHumanReview:
          type: boolean
        rationale:
          type: string

    ClassifyDocumentsResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/ClassificationResult'
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    CreateDocumentValidationRequest:
      type: object
      required:
        - outcome
      properties:
        outcome:
          $ref: '#/components/schemas/ValidationOutcome'
        rulesApplied:
          type: array
          items:
            type: string
        reviewerRemarks:
          type: string
          maxLength: 1000
        validatedFields:
          type: array
          items:
            type: object
            properties:
              fieldName:
                type: string
              result:
                type: string
                enum: [PASS, FAIL, NOT_APPLICABLE]
              remarks:
                type: string

    DocumentValidationResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            validationId:
              type: string
              format: uuid
            documentSubmissionId:
              type: string
              format: uuid
            outcome:
              $ref: '#/components/schemas/ValidationOutcome'
            reviewerUserId:
              type: string
            validatedAt:
              type: string
              format: date-time
            reviewerRemarks:
              type: string
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    TaskItem:
      type: object
      properties:
        taskId:
          type: string
          format: uuid
        taskType:
          type: string
          enum: [COLLECT_DOCUMENT, VALIDATE_DOCUMENT, REVIEW_AI_OUTPUT, FOLLOW_UP_CUSTOMER, STATUS_REVIEW]
        title:
          type: string
        description:
          type: string
        status:
          type: string
          enum: [OPEN, IN_PROGRESS, COMPLETED, CANCELLED]
        priority:
          $ref: '#/components/schemas/Priority'
        assignedToUserId:
          type: string
        dueDate:
          type: string
          format: date
        createdAt:
          type: string
          format: date-time

    TaskListResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/TaskItem'
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    CreateAssignmentRequest:
      type: object
      required:
        - assigneeUserId
        - assignmentRole
      properties:
        assigneeUserId:
          type: string
        assignmentRole:
          type: string
          enum: [LOAN_OFFICER, OPS_USER, RELATIONSHIP_MANAGER, REVIEWER]
        reason:
          type: string
          maxLength: 500

    AssignmentResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            assignmentId:
              type: string
              format: uuid
            applicationId:
              type: string
              format: uuid
            assigneeUserId:
              type: string
            assignmentRole:
              type: string
            assignedAt:
              type: string
              format: date-time
            assignedByUserId:
              type: string
            active:
              type: boolean
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    AssignmentListResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/AssignmentResponse/properties/data'
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    StatusTransitionRequest:
      type: object
      required:
        - targetStatus
        - reason
      properties:
        targetStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        reason:
          type: string
          maxLength: 1000

    StatusTransitionResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            statusHistoryId:
              type: string
              format: uuid
            applicationId:
              type: string
              format: uuid
            fromStatus:
              $ref: '#/components/schemas/ApplicationStatus'
            toStatus:
              $ref: '#/components/schemas/ApplicationStatus'
            reason:
              type: string
            transitionedByUserId:
              type: string
            transitionedAt:
              type: string
              format: date-time
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    StatusHistoryResponse:
      type: object
      properties:
        data:
          type: array
          items:
            type: object
            properties:
              statusHistoryId:
                type: string
                format: uuid
              fromStatus:
                $ref: '#/components/schemas/ApplicationStatus'
              toStatus:
                $ref: '#/components/schemas/ApplicationStatus'
              reason:
                type: string
              transitionedByUserId:
                type: string
              transitionedAt:
                type: string
                format: date-time
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    GenerateReminderDraftRequest:
      type: object
      required:
        - channel
        - language
      properties:
        channel:
          type: string
          enum: [SMS, EMAIL, WHATSAPP]
        language:
          type: string
          enum: [en-IN, hi-IN]
        tone:
          type: string
          enum: [FORMAL, POLITE, URGENT]
        includeChecklist:
          type: boolean
          default: true
        additionalInstruction:
          type: string
          maxLength: 500

    GenerateReadinessSummaryRequest:
      type: object
      properties:
        audience:
          type: string
          enum: [LOAN_OFFICER, REVIEWER, OPS_MANAGER]
        includeMissingItems:
          type: boolean
          default: true
        includeRiskFlags:
          type: boolean
          default: true

    AiOutputResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            aiOutputId:
              type: string
              format: uuid
            applicationId:
              type: string
              format: uuid
            outputType:
              $ref: '#/components/schemas/AiOutputType'
            status:
              type: string
              enum: [GENERATED, APPROVED, REJECTED, SUPERSEDED]
            promptTemplateVersion:
              type: string
            modelName:
              type: string
            generatedText:
              type: string
            generatedAt:
              type: string
              format: date-time
            requiresHumanApproval:
              type: boolean
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    ReviewAiOutputRequest:
      type: object
      required:
        - decision
      properties:
        decision:
          $ref: '#/components/schemas/AiReviewDecision'
        reviewerRemarks:
          type: string
          maxLength: 1000
        editedText:
          type: string

    AiOutputReviewResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            aiOutputReviewId:
              type: string
              format: uuid
            aiOutputId:
              type: string
              format: uuid
            decision:
              $ref: '#/components/schemas/AiReviewDecision'
            reviewedByUserId:
              type: string
            reviewedAt:
              type: string
              format: date-time
            publishedText:
              type: string
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    ApplicationReportRow:
      type: object
      properties:
        applicationReference:
          type: string
        applicantName:
          type: string
        productCode:
          type: string
        branchCode:
          type: string
        ownerUserId:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completionPercent:
          type: integer
        pendingDocumentCount:
          type: integer
        invalidDocumentCount:
          type: integer
        ageInDays:
          type: integer

    ApplicationReportResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationReportRow'
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    ReadinessReportResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            applicationId:
              type: string
              format: uuid
            applicationReference:
              type: string
            readinessStatus:
              type: string
              enum: [NOT_READY, CONDITIONALLY_READY, READY]
            completionPercent:
              type: integer
            missingDocuments:
              type: array
              items:
                type: string
            invalidDocuments:
              type: array
              items:
                type: string
            pendingReviewDocuments:
              type: array
              items:
                type: string
            latestAiSummary:
              type: string
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    CloseApplicationRequest:
      type: object
      required:
        - closureReason
      properties:
        closureReason:
          $ref: '#/components/schemas/ClosureReason'
        closureRemarks:
          type: string
          maxLength: 1000

    ApplicationClosureResponse:
      type: object
      properties:
        data:
          type: object
          properties:
            closureId:
              type: string
              format: uuid
            applicationId:
              type: string
              format: uuid
            closureReason:
              $ref: '#/components/schemas/ClosureReason'
            closureRemarks:
              type: string
            closedByUserId:
              type: string
            closedAt:
              type: string
              format: date-time
        meta:
          $ref: '#/components/schemas/ResponseMeta'

    ResponseMeta:
      type: object
      properties:
        correlationId:
          type: string
        timestamp:
          type: string
          format: date-time

    PaginationMeta:
      allOf:
        - $ref: '#/components/schemas/ResponseMeta'
        - type: object
          properties:
            page:
              type: integer
            pageSize:
              type: integer
            totalRecords:
              type: integer
            totalPages:
              type: integer

    ErrorResponse:
      type: object
      properties:
        error:
          type: object
          properties:
            code:
              type: string
            message:
              type: string
            details:
              type: array
              items:
                type: object
                properties:
                  field:
                    type: string
                  issue:
                    type: string
        meta:
          $ref: '#/components/schemas/ResponseMeta'
```

---

## 21. Example Payloads

### 21.1 Create Application Request
```json
{
  "applicant": {
    "fullName": "Rajesh Kumar",
    "mobileNumber": "9876543210",
    "email": "rajesh.kumar@example.com",
    "pan": "ABCDE1234F",
    "employmentType": "SALARIED"
  },
  "productCode": "HOME_LOAN",
  "requestedAmount": 5000000,
  "branchCode": "BLR001",
  "intakeDate": "2026-07-03",
  "sourceChannel": "BRANCH",
  "notes": "Initial intake completed at branch. Customer submitted KYC and salary slips."
}
```

### 21.2 Create Application Response
```json
{
  "data": {
    "applicationId": "9f2193f6-7a6d-4f3a-8e57-14a7fc6ec501",
    "applicationReference": "HL-BLR001-20260703-000145",
    "applicantName": "Rajesh Kumar",
    "productCode": "HOME_LOAN",
    "requestedAmount": 5000000,
    "branchCode": "BLR001",
    "ownerUserId": null,
    "status": "NEW",
    "completenessState": "NOT_STARTED",
    "completionPercent": 0,
    "priority": "MEDIUM",
    "createdAt": "2026-07-03T10:15:45Z",
    "updatedAt": "2026-07-03T10:15:45Z",
    "applicant": {
      "fullName": "Rajesh Kumar",
      "mobileNumber": "9876543210",
      "email": "rajesh.kumar@example.com",
      "pan": "ABCDE1234F",
      "employmentType": "SALARIED"
    },
    "intakeDate": "2026-07-03",
    "sourceChannel": "BRANCH",
    "notes": "Initial intake completed at branch. Customer submitted KYC and salary slips.",
    "checklistDerived": false
  },
  "meta": {
    "correlationId": "corr-20260703-1001",
    "timestamp": "2026-07-03T10:15:45Z"
  }
}
```

### 21.3 Derive Checklist Response
```json
{
  "data": {
    "applicationId": "9f2193f6-7a6d-4f3a-8e57-14a7fc6ec501",
    "checklistVersion": 1,
    "derivedAt": "2026-07-03T10:16:12Z",
    "items": [
      {
        "checklistItemId": "4b5ad210-d071-4f0d-a8b4-4a87473fef45",
        "documentTypeCode": "KYC_ID",
        "documentTypeName": "Identity Proof",
        "required": true,
        "minimumRequiredCount": 1,
        "receivedCount": 0,
        "validCount": 0,
        "status": "MISSING",
        "ruleBasis": "Home loan + salaried applicant mandatory KYC"
      },
      {
        "checklistItemId": "4a4ae72f-2f74-4092-8e1d-f48af57e4a6a",
        "documentTypeCode": "SALARY_SLIP",
        "documentTypeName": "Salary Slip",
        "required": true,
        "minimumRequiredCount": 3,
        "receivedCount": 0,
        "validCount": 0,
        "status": "MISSING",
        "ruleBasis": "Salaried applicant requires last 3 salary slips"
      },
      {
        "checklistItemId": "faf5d72d-1b75-4f33-9972-b28c708dca0b",
        "documentTypeCode": "BANK_STATEMENT",
        "documentTypeName": "Bank Statement",
        "required": true,
        "minimumRequiredCount": 6,
        "receivedCount": 0,
        "validCount": 0,
        "status": "MISSING",
        "ruleBasis": "Home loan requires last 6 months bank statements"
      },
      {
        "checklistItemId": "39e84a07-42f0-4e83-9c84-df047d4d6baa",
        "documentTypeCode": "ADDRESS_PROOF",
        "documentTypeName": "Address Proof",
        "required": true,
        "minimumRequiredCount": 1,
        "receivedCount": 0,
        "validCount": 0,
        "status": "MISSING",
        "ruleBasis": "Address proof mandatory for applicant residence verification"
      }
    ]
  },
  "meta": {
    "correlationId": "corr-20260703-1002",
    "timestamp": "2026-07-03T10:16:12Z"
  }
}
```

### 21.4 Register Documents Request
```json
{
  "documents": [
    {
      "fileName": "rajesh_aadhaar.pdf",
      "documentTypeCode": "KYC_ID",
      "receivedDate": "2026-07-03",
      "source": "BRANCH_SCAN",
      "mimeType": "application/pdf",
      "storageObjectKey": "loan-docs/2026/07/03/9f2193f6/aadhaar-v1.pdf",
      "fileSizeBytes": 280450,
      "versionLabel": "v1"
    },
    {
      "fileName": "salary_apr_2026.pdf",
      "documentTypeCode": "SALARY_SLIP",
      "receivedDate": "2026-07-03",
      "source": "BRANCH_SCAN",
      "mimeType": "application/pdf",
      "storageObjectKey": "loan-docs/2026/07/03/9f2193f6/salary-apr-v1.pdf",
      "fileSizeBytes": 154221,
      "versionLabel": "Apr-2026"
    },
    {
      "fileName": "salary_may_2026.pdf",
      "documentTypeCode": "SALARY_SLIP",
      "receivedDate": "2026-07-03",
      "source": "BRANCH_SCAN",
      "mimeType": "application/pdf",
      "storageObjectKey": "loan-docs/2026/07/03/9f2193f6/salary-may-v1.pdf",
      "fileSizeBytes": 151020,
      "versionLabel": "May-2026"
    }
  ]
}
```

### 21.5 Create Document Validation Request
```json
{
  "outcome": "VALID",
  "rulesApplied": [
    "LEGIBILITY_CHECK",
    "NAME_MATCH",
    "RECENCY_CHECK",
    "MANDATORY_FIELDS_PRESENT"
  ],
  "reviewerRemarks": "Document is legible and applicant name matches application record.",
  "validatedFields": [
    {
      "fieldName": "applicantName",
      "result": "PASS",
      "remarks": "Rajesh Kumar matched"
    },
    {
      "fieldName": "issueDate",
      "result": "PASS",
      "remarks": "Recent enough as per policy"
    }
  ]
}
```

### 21.6 Generate Reminder Draft Response
```json
{
  "data": {
    "aiOutputId": "1a8f19b0-c928-4e0e-9738-2d0fe6a08f73",
    "applicationId": "9f2193f6-7a6d-4f3a-8e57-14a7fc6ec501",
    "outputType": "REMINDER_DRAFT",
    "status": "GENERATED",
    "promptTemplateVersion": "reminder_v3.2.0",
    "modelName": "gpt-4.1-mini",
    "generatedText": "Dear Rajesh Kumar, thank you for your home loan application. We have received your KYC and salary slips. Please share your latest 6 months bank statements and address proof to help us proceed further.",
    "generatedAt": "2026-07-03T11:05:20Z",
    "requiresHumanApproval": true
  },
  "meta": {
    "correlationId": "corr-20260703-1011",
    "timestamp": "2026-07-03T11:05:20Z"
  }
}
```

### 21.7 Readiness Report Response
```json
{
  "data": {
    "applicationId": "9f2193f6-7a6d-4f3a-8e57-14a7fc6ec501",
    "applicationReference": "HL-BLR001-20260703-000145",
    "readinessStatus": "NOT_READY",
    "completionPercent": 50,
    "missingDocuments": [
      "Bank Statement",
      "Address Proof"
    ],
    "invalidDocuments": [],
    "pendingReviewDocuments": [
      "Salary Slip - May 2026"
    ],
    "latestAiSummary": "Application is not ready for review. Core KYC is present, but bank statements and address proof are pending."
  },
  "meta": {
    "correlationId": "corr-20260703-1020",
    "timestamp": "2026-07-03T11:20:00Z"
  }
}
```

---

## 22. Business Rule to API Enforcement Matrix

| Rule ID | Business Rule | Enforced In Endpoint(s) | Mechanism |
|---|---|---|---|
| BR-01 | Application reference must be unique | `POST /applications` | Server-generated unique reference with DB unique constraint |
| BR-02 | Checklist derivation depends on product + employment type | `POST /applications/{applicationId}/checklist/derive` | Rules engine / configuration lookup |
| BR-03 | At least one document required in registration request | `POST /applications/{applicationId}/documents` | Request validation `minItems: 1` |
| BR-04 | Non-valid outcomes require remarks | `POST /documents/{documentSubmissionId}/validations` | Conditional server validation |
| BR-05 | Ready for Review allowed only when required documents are complete and valid | `POST /applications/{applicationId}/status-transitions` | Pre-transition workflow validation |
| BR-06 | AI-generated outputs require human approval before external use | `POST /ai/outputs/{aiOutputId}/approvals` | Approval workflow + publish gating |
| BR-07 | Closed applications should not accept new document registrations | `POST /applications/{applicationId}/documents`, `POST /applications/{applicationId}/closure` | State guard |
| BR-08 | Only active users with authorized roles can assign ownership | `POST /applications/{applicationId}/assignments` | RBAC + user master validation |
| BR-09 | Duplicate idempotent create/register/generate requests must not create duplicate records | `POST /applications`, `POST /applications/{applicationId}/documents`, AI generation endpoints | Idempotency key store |
| BR-10 | Closure reason is mandatory when closing an application | `POST /applications/{applicationId}/closure` | Request validation |

---

## 23. API Test Scenarios

### 23.1 Positive Scenarios
- Create application with valid salaried home loan request returns `201`.
- Derive checklist for a newly created application returns mandatory KYC, salary slip, bank statement, and address proof items.
- Register three documents successfully against an active application.
- Validate a submitted document as `VALID` with remarks and audit metadata.
- Assign a loan officer to an application and retrieve assignment history.
- Transition application from `NEW` to `IN_PROGRESS`.
- Generate AI reminder draft and record review approval.
- Get readiness report showing completion percent and pending items.
- Close application with valid reason after final processing.

### 23.2 Negative Scenarios
- Create application with missing applicant mobile number returns `400`.
- Register documents for non-existent application returns `404`.
- Register documents for closed application returns `422`.
- Validate document with outcome `INVALID` but missing reviewer remarks returns `400`.
- Transition application directly from `NEW` to `READY_FOR_REVIEW` without completing checklist returns `422`.
- Approve AI output that does not exist returns `404`.
- Close application without `closureReason` returns `400`.
- Request list applications without bearer token returns `401`.

### 23.3 Boundary and Validation Scenarios
- Requested amount = `1` should be accepted if product policy permits downstream.
- Very long notes beyond 1000 chars in create application should return `400`.
- `pageSize=200` accepted; `pageSize=201` rejected.
- Register document with `fileSizeBytes=0` rejected.
- Applicant mobile number with non-numeric characters rejected.
- Reviewer remarks exactly at max length accepted.

### 23.4 Workflow and State Transition Scenarios
- Checklist re-derivation after profile correction should version checklist appropriately.
- Document resubmission should create new version, preserving prior invalid submission.
- Completeness percentage should update after each successful registration/validation.
- Rejection of AI reminder should prevent downstream communication dispatch.
- Closing an application should block future status transitions except bank-defined reopen flow if implemented later.

### 23.5 Security Scenarios
- User without reviewer role cannot create document validation result.
- User without assignment permission cannot reassign ownership.
- Correlation ID should be echoed in response meta when provided.
- PII fields should be masked in logs and non-PII audit payloads.
- Tampered JWT should return `401`.

---

## 24. Traceability Hooks

| Artifact Type | Identifier Pattern | Example |
|---|---|---|
| Requirement ID | `FR-XX` | `FR-05` |
| User Story ID | `US-XX` | `US-04` |
| API Endpoint ID | `API-XX` | `API-14` |
| DB Table ID | `TBL_XXX` | `TBL_APPLICATION` |
| DB Column ID | `COL_<TABLE>_<COLUMN>` | `COL_APPLICATION_STATUS_CODE` |
| Business Rule ID | `BR-XX` | `BR-05` |
| Test Case ID | `TC-API-XXX` | `TC-API-042` |
| Prompt Template ID | `PRM-XX` | `PRM-02` |
| AI Output Record ID | `AIO-XXXX` | `AIO-1045` |
| Audit Event ID | `AUD-XXXX` | `AUD-88912` |

### 24.1 Suggested Endpoint IDs
| Endpoint ID | Method | Path | Primary Requirements |
|---|---|---|---|
| API-01 | POST | `/applications` | FR-01 |
| API-02 | GET | `/applications` | FR-06, FR-08 |
| API-03 | GET | `/applications/{applicationId}` | FR-01, FR-08 |
| API-04 | POST | `/applications/{applicationId}/checklist/derive` | FR-02, FR-04 |
| API-05 | GET | `/applications/{applicationId}/checklist` | FR-02, FR-04 |
| API-06 | POST | `/applications/{applicationId}/documents` | FR-03, FR-04 |
| API-07 | POST | `/applications/{applicationId}/documents/classify` | FR-02, FR-03 |
| API-08 | POST | `/documents/{documentSubmissionId}/validations` | FR-05 |
| API-09 | GET | `/applications/{applicationId}/tasks` | FR-06 |
| API-10 | POST | `/applications/{applicationId}/assignments` | FR-07 |
| API-11 | GET | `/applications/{applicationId}/assignments` | FR-07 |
| API-12 | POST | `/applications/{applicationId}/status-transitions` | FR-08 |
| API-13 | GET | `/applications/{applicationId}/status-history` | FR-08 |
| API-14 | POST | `/ai/applications/{applicationId}/reminder-drafts` | FR-09 |
| API-15 | POST | `/ai/applications/{applicationId}/readiness-summaries` | FR-10 |
| API-16 | POST | `/ai/outputs/{aiOutputId}/approvals` | FR-09, FR-10 |
| API-17 | GET | `/reports/applications` | FR-11 |
| API-18 | GET | `/reports/applications/{applicationId}/readiness` | FR-10, FR-11 |
| API-19 | POST | `/applications/{applicationId}/closure` | FR-12 |

---

## 25. Non-Functional API Acceptance Criteria

- P95 response time for `GET /applications` under normal load should be under 2 seconds for paginated results.
- P95 response time for `GET /applications/{applicationId}` should be under 1 second excluding downstream dependency failures.
- AI generation endpoints may be asynchronous in future versions; current version supports synchronous response with request timeout guardrails.
- All write APIs must produce immutable audit records.
- APIs must use UTC timestamps in ISO 8601 format.
- APIs must support horizontal scaling behind an API gateway/load balancer.
- Sensitive fields such as PAN, mobile number, and email must be protected in logs and observability tools.
- Error responses should be consistent across endpoints and include machine-readable codes.
- Rate limits should be configurable by channel/user role.
- Availability target for core intake and tracking APIs should align with bank internal tiering standards.

---

## 26. Future API Extensions

- `PATCH /applications/{applicationId}` for controlled updates with field-level audit.
- `GET /applications/{applicationId}/documents` for full document register retrieval.
- `GET /documents/{documentSubmissionId}` for document metadata and latest validation outcome.
- `POST /documents/{documentSubmissionId}/reclassifications` for manual override of AI classification.
- `POST /applications/{applicationId}/reminders/send` to integrate with outbound communication service.
- Webhook/event API for `application.status.changed`, `document.validation.completed`, and `ai.output.reviewed`.
- Bulk assignment and bulk reminder generation endpoints for operations teams.
- Reopen flow for closed applications with maker-checker approval.
- Co-applicant and guarantor document structures.
- Policy/configuration endpoints for document checklist rule management.## 27. OpenAPI 3.0 Specification

```yaml
openapi: 3.0.3
info:
  title: AI-Assisted Retail Banking Loan Document Validation & Processing Tracker API
  version: 1.0.0
  description: |
    API specification for retail banking loan document intake, checklist derivation,
    document registration, validation, assignment, workflow tracking, AI-assisted reminder
    drafting, readiness summary generation, reporting, and closure.

servers:
  - url: https://api.bank.example.com/loan-doc-tracker/v1
    description: Production
  - url: https://sandbox.bank.example.com/loan-doc-tracker/v1
    description: Sandbox

tags:
  - name: Applications
  - name: Checklist
  - name: Documents
  - name: Validations
  - name: Tasks
  - name: Assignments
  - name: Status
  - name: AI
  - name: Reports
  - name: Closure

security:
  - bearerAuth: []

paths:
  /applications:
    post:
      tags: [Applications]
      summary: Create loan application
      operationId: createApplication
      x-traceability:
        endpointId: API-01
        requirements: [FR-01]
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateApplicationRequest'
            examples:
              homeLoanSalaried:
                value:
                  applicant:
                    fullName: Rajesh Kumar
                    customerId: CUST-88291
                    mobileNumber: "+919876543210"
                    email: "rajesh.kumar@example.com"
                    panMasked: "ABCDE1234F"
                    employmentType: SALARIED
                  loan:
                    productType: HOME_LOAN
                    requestedAmount: 5000000
                    branchCode: BR001
                  intake:
                    channel: BRANCH
                    intakeDateTime: "2026-07-03T10:15:00Z"
      responses:
        '201':
          description: Application created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/ValidationError'

    get:
      tags: [Applications]
      summary: Search and list applications
      operationId: listApplications
      x-traceability:
        endpointId: API-02
        requirements: [FR-06, FR-08]
      parameters:
        - $ref: '#/components/parameters/PageNumber'
        - $ref: '#/components/parameters/PageSize'
        - in: query
          name: status
          schema:
            $ref: '#/components/schemas/ApplicationStatus'
        - in: query
          name: productType
          schema:
            $ref: '#/components/schemas/LoanProductType'
        - in: query
          name: ownerUserId
          schema:
            type: string
        - in: query
          name: branchCode
          schema:
            type: string
        - in: query
          name: completenessLevel
          schema:
            $ref: '#/components/schemas/CompletenessLevel'
        - in: query
          name: fromCreatedDate
          schema:
            type: string
            format: date
        - in: query
          name: toCreatedDate
          schema:
            type: string
            format: date
      responses:
        '200':
          description: Paginated application list
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationListResponse'

  /applications/{applicationId}:
    get:
      tags: [Applications]
      summary: Get application details
      operationId: getApplication
      x-traceability:
        endpointId: API-03
        requirements: [FR-01, FR-08]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      responses:
        '200':
          description: Application details
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationDetailResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/checklist/derive:
    post:
      tags: [Checklist]
      summary: Derive required document checklist for an application
      operationId: deriveChecklist
      x-traceability:
        endpointId: API-04
        requirements: [FR-02, FR-04]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      requestBody:
        required: false
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ChecklistDeriveRequest'
      responses:
        '200':
          description: Checklist derived successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/checklist:
    get:
      tags: [Checklist]
      summary: Get derived checklist and current fulfillment state
      operationId: getChecklist
      x-traceability:
        endpointId: API-05
        requirements: [FR-02, FR-04]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      responses:
        '200':
          description: Checklist with fulfillment details
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/documents:
    post:
      tags: [Documents]
      summary: Register uploaded or received document(s)
      operationId: registerDocuments
      x-traceability:
        endpointId: API-06
        requirements: [FR-03, FR-04]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RegisterDocumentsRequest'
      responses:
        '201':
          description: Documents registered
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/RegisterDocumentsResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '404':
          $ref: '#/components/responses/NotFound'
        '422':
          $ref: '#/components/responses/ValidationError'

  /applications/{applicationId}/documents/classify:
    post:
      tags: [Documents]
      summary: Classify submitted documents into document types
      operationId: classifyDocuments
      x-traceability:
        endpointId: API-07
        requirements: [FR-02, FR-03]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ClassifyDocumentsRequest'
      responses:
        '200':
          description: Classification completed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ClassifyDocumentsResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /documents/{documentSubmissionId}/validations:
    post:
      tags: [Validations]
      summary: Validate a submitted document
      operationId: validateDocument
      x-traceability:
        endpointId: API-08
        requirements: [FR-05]
      parameters:
        - $ref: '#/components/parameters/DocumentSubmissionIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/DocumentValidationRequest'
      responses:
        '201':
          description: Validation recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentValidationResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '422':
          $ref: '#/components/responses/ValidationError'

  /applications/{applicationId}/tasks:
    get:
      tags: [Tasks]
      summary: Get action items and pending tasks for an application
      operationId: getApplicationTasks
      x-traceability:
        endpointId: API-09
        requirements: [FR-06]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      responses:
        '200':
          description: Task list
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TaskListResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/assignments:
    post:
      tags: [Assignments]
      summary: Assign or reassign application owner
      operationId: assignApplication
      x-traceability:
        endpointId: API-10
        requirements: [FR-07]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AssignmentRequest'
      responses:
        '201':
          description: Assignment created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '422':
          $ref: '#/components/responses/ValidationError'

    get:
      tags: [Assignments]
      summary: Get assignment history for an application
      operationId: getAssignments
      x-traceability:
        endpointId: API-11
        requirements: [FR-07]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      responses:
        '200':
          description: Assignment history
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentListResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/status-transitions:
    post:
      tags: [Status]
      summary: Transition application status
      operationId: transitionApplicationStatus
      x-traceability:
        endpointId: API-12
        requirements: [FR-08]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/StatusTransitionRequest'
      responses:
        '201':
          description: Status transition applied
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusTransitionResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/ValidationError'

  /applications/{applicationId}/status-history:
    get:
      tags: [Status]
      summary: Get application status history
      operationId: getStatusHistory
      x-traceability:
        endpointId: API-13
        requirements: [FR-08]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      responses:
        '200':
          description: Status history
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusHistoryResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /ai/applications/{applicationId}/reminder-drafts:
    post:
      tags: [AI]
      summary: Generate AI reminder draft for missing documents
      operationId: generateReminderDraft
      x-traceability:
        endpointId: API-14
        requirements: [FR-09]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ReminderDraftRequest'
      responses:
        '200':
          description: Reminder draft generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AIReminderDraftResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '422':
          $ref: '#/components/responses/ValidationError'

  /ai/applications/{applicationId}/readiness-summaries:
    post:
      tags: [AI]
      summary: Generate AI readiness summary
      operationId: generateReadinessSummary
      x-traceability:
        endpointId: API-15
        requirements: [FR-10]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ReadinessSummaryRequest'
      responses:
        '200':
          description: Readiness summary generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AIReadinessSummaryResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /ai/outputs/{aiOutputId}/approvals:
    post:
      tags: [AI]
      summary: Approve or reject AI output
      operationId: approveAiOutput
      x-traceability:
        endpointId: API-16
        requirements: [FR-09, FR-10]
      parameters:
        - $ref: '#/components/parameters/AiOutputIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AIOutputApprovalRequest'
      responses:
        '201':
          description: AI output review recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AIOutputApprovalResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /reports/applications:
    get:
      tags: [Reports]
      summary: Get application operations report
      operationId: getApplicationReport
      x-traceability:
        endpointId: API-17
        requirements: [FR-11]
      parameters:
        - in: query
          name: branchCode
          schema:
            type: string
        - in: query
          name: productType
          schema:
            $ref: '#/components/schemas/LoanProductType'
        - in: query
          name: status
          schema:
            $ref: '#/components/schemas/ApplicationStatus'
        - in: query
          name: ownerUserId
          schema:
            type: string
        - in: query
          name: fromDate
          schema:
            type: string
            format: date
        - in: query
          name: toDate
          schema:
            type: string
            format: date
      responses:
        '200':
          description: Application report
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationReportResponse'

  /reports/applications/{applicationId}/readiness:
    get:
      tags: [Reports]
      summary: Get readiness report for a single application
      operationId: getReadinessReport
      x-traceability:
        endpointId: API-18
        requirements: [FR-10, FR-11]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      responses:
        '200':
          description: Readiness report
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ReadinessReportResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/closure:
    post:
      tags: [Closure]
      summary: Close application as completed, withdrawn, or abandoned
      operationId: closeApplication
      x-traceability:
        endpointId: API-19
        requirements: [FR-12]
      parameters:
        - $ref: '#/components/parameters/ApplicationIdPath'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ApplicationClosureRequest'
      responses:
        '201':
          description: Application closed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationClosureResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/ValidationError'

components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

  parameters:
    ApplicationIdPath:
      in: path
      name: applicationId
      required: true
      schema:
        type: string
        example: APP-20260703-0001
    DocumentSubmissionIdPath:
      in: path
      name: documentSubmissionId
      required: true
      schema:
        type: string
        example: DOCSUB-100045
    AiOutputIdPath:
      in: path
      name: aiOutputId
      required: true
      schema:
        type: string
        example: AIO-1045
    PageNumber:
      in: query
      name: page
      schema:
        type: integer
        minimum: 1
        default: 1
    PageSize:
      in: query
      name: pageSize
      schema:
        type: integer
        minimum: 1
        maximum: 100
        default: 20

  responses:
    BadRequest:
      description: Bad request
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    ValidationError:
      description: Validation failed
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    NotFound:
      description: Resource not found
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    Conflict:
      description: Business conflict
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'

  schemas:
    CreateApplicationRequest:
      type: object
      required: [applicant, loan, intake]
      properties:
        applicant:
          type: object
          required: [fullName, mobileNumber, employmentType]
          properties:
            fullName:
              type: string
              maxLength: 200
            customerId:
              type: string
            mobileNumber:
              type: string
            email:
              type: string
              format: email
            panMasked:
              type: string
            employmentType:
              $ref: '#/components/schemas/EmploymentType'
        loan:
          type: object
          required: [productType, requestedAmount, branchCode]
          properties:
            productType:
              $ref: '#/components/schemas/LoanProductType'
            requestedAmount:
              type: number
              format: double
              minimum: 1
            branchCode:
              type: string
              maxLength: 20
        intake:
          type: object
          required: [channel, intakeDateTime]
          properties:
            channel:
              $ref: '#/components/schemas/IntakeChannel'
            intakeDateTime:
              type: string
              format: date-time

    ApplicationResponse:
      type: object
      properties:
        applicationId:
          type: string
        applicationReferenceNumber:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        createdAt:
          type: string
          format: date-time

    ApplicationListItem:
      type: object
      properties:
        applicationId:
          type: string
        applicationReferenceNumber:
          type: string
        applicantName:
          type: string
        productType:
          $ref: '#/components/schemas/LoanProductType'
        requestedAmount:
          type: number
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessPercentage:
          type: number
        ownerUserId:
          type: string
          nullable: true
        branchCode:
          type: string
        createdAt:
          type: string
          format: date-time

    ApplicationListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationListItem'
        page:
          type: integer
        pageSize:
          type: integer
        totalRecords:
          type: integer

    ApplicationDetailResponse:
      type: object
      properties:
        application:
          $ref: '#/components/schemas/ApplicationDetail'
        checklistSummary:
          $ref: '#/components/schemas/ChecklistSummary'
        assignmentSummary:
          $ref: '#/components/schemas/AssignmentSummary'
        latestReadiness:
          $ref: '#/components/schemas/LatestReadinessSummary'

    ApplicationDetail:
      type: object
      properties:
        applicationId:
          type: string
        applicationReferenceNumber:
          type: string
        applicant:
          $ref: '#/components/schemas/Applicant'
        loan:
          $ref: '#/components/schemas/Loan'
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessLevel:
          $ref: '#/components/schemas/CompletenessLevel'
        completenessPercentage:
          type: number
        createdAt:
          type: string
          format: date-time
        updatedAt:
          type: string
          format: date-time

    Applicant:
      type: object
      properties:
        fullName:
          type: string
        customerId:
          type: string
          nullable: true
        mobileNumberMasked:
          type: string
        emailMasked:
          type: string
        panMasked:
          type: string
        employmentType:
          $ref: '#/components/schemas/EmploymentType'

    Loan:
      type: object
      properties:
        productType:
          $ref: '#/components/schemas/LoanProductType'
        requestedAmount:
          type: number
        branchCode:
          type: string

    ChecklistDeriveRequest:
      type: object
      properties:
        forceRefresh:
          type: boolean
          default: false
        ruleVersion:
          type: string
          nullable: true

    ChecklistResponse:
      type: object
      properties:
        applicationId:
          type: string
        derivedAt:
          type: string
          format: date-time
        checklistItems:
          type: array
          items:
            $ref: '#/components/schemas/ChecklistItem'
        summary:
          $ref: '#/components/schemas/ChecklistSummary'

    ChecklistItem:
      type: object
      properties:
        checklistItemId:
          type: string
        documentType:
          $ref: '#/components/schemas/DocumentType'
        required:
          type: boolean
        minimumRequiredCount:
          type: integer
        receivedCount:
          type: integer
        validCount:
          type: integer
        fulfillmentStatus:
          $ref: '#/components/schemas/ChecklistFulfillmentStatus'
        remarks:
          type: string
          nullable: true

    ChecklistSummary:
      type: object
      properties:
        totalRequired:
          type: integer
        totalSatisfied:
          type: integer
        totalMissing:
          type: integer
        totalPendingValidation:
          type: integer
        completenessPercentage:
          type: number

    RegisterDocumentsRequest:
      type: object
      required: [documents]
      properties:
        documents:
          type: array
          minItems: 1
          items:
            $ref: '#/components/schemas/DocumentRegistrationItem'

    DocumentRegistrationItem:
      type: object
      required:
        [documentType, fileName, receivedDate, source, uploaderUserId, versionNumber, storageReference]
      properties:
        documentType:
          $ref: '#/components/schemas/DocumentType'
        fileName:
          type: string
        receivedDate:
          type: string
          format: date
        source:
          $ref: '#/components/schemas/DocumentSource'
        uploaderUserId:
          type: string
        versionNumber:
          type: integer
          minimum: 1
        storageReference:
          type: string
        mimeType:
          type: string
        fileSizeBytes:
          type: integer
          minimum: 1

    RegisterDocumentsResponse:
      type: object
      properties:
        applicationId:
          type: string
        documentSubmissionIds:
          type: array
          items:
            type: string
        registeredCount:
          type: integer

    ClassifyDocumentsRequest:
      type: object
      required: [documentSubmissionIds]
      properties:
        documentSubmissionIds:
          type: array
          minItems: 1
          items:
            type: string
        classificationMode:
          type: string
          enum: [RULES_ONLY, AI_ASSISTED]
          default: AI_ASSISTED

    ClassifyDocumentsResponse:
      type: object
      properties:
        applicationId:
          type: string
        results:
          type: array
          items:
            $ref: '#/components/schemas/DocumentClassificationResult'

    DocumentClassificationResult:
      type: object
      properties:
        documentSubmissionId:
          type: string
        classifiedDocumentType:
          $ref: '#/components/schemas/DocumentType'
        confidenceScore:
          type: number
        modelVersion:
          type: string
          nullable: true
        reviewRequired:
          type: boolean

    DocumentValidationRequest:
      type: object
      required: [validationStatus, validatorUserId]
      properties:
        validationStatus:
          $ref: '#/components/schemas/DocumentValidationStatus'
        validatorUserId:
          type: string
        remarks:
          type: string
        checks:
          type: array
          items:
            $ref: '#/components/schemas/ValidationCheck'

    ValidationCheck:
      type: object
      properties:
        checkCode:
          type: string
          example: NAME_MATCH
        result:
          type: string
          enum: [PASS, FAIL, NOT_APPLICABLE]
        remarks:
          type: string
          nullable: true

    DocumentValidationResponse:
      type: object
      properties:
        validationId:
          type: string
        documentSubmissionId:
          type: string
        validationStatus:
          $ref: '#/components/schemas/DocumentValidationStatus'
        validatedAt:
          type: string
          format: date-time

    TaskListResponse:
      type: object
      properties:
        applicationId:
          type: string
        tasks:
          type: array
          items:
            $ref: '#/components/schemas/TaskItem'

    TaskItem:
      type: object
      properties:
        taskId:
          type: string
        taskType:
          type: string
          enum:
            [UPLOAD_PENDING_DOCUMENT, REVIEW_INVALID_DOCUMENT, REASSIGN_OWNER, STATUS_REVIEW, APPROVE_AI_OUTPUT]
        priority:
          type: string
          enum: [LOW, MEDIUM, HIGH, CRITICAL]
        dueDate:
          type: string
          format: date
          nullable: true
        status:
          type: string
          enum: [OPEN, IN_PROGRESS, COMPLETED, CANCELLED]
        remarks:
          type: string
          nullable: true

    AssignmentRequest:
      type: object
      required: [assigneeUserId, assignedByUserId]
      properties:
        assigneeUserId:
          type: string
        assignedByUserId:
          type: string
        assignmentRole:
          type: string
          enum: [PRIMARY_OWNER, SECONDARY_OWNER, REVIEWER]
        remarks:
          type: string
          nullable: true

    AssignmentResponse:
      type: object
      properties:
        assignmentId:
          type: string
        applicationId:
          type: string
        assigneeUserId:
          type: string
        assignmentRole:
          type: string
        assignedAt:
          type: string
          format: date-time
        active:
          type: boolean

    AssignmentListResponse:
      type: object
      properties:
        applicationId:
          type: string
        assignments:
          type: array
          items:
            $ref: '#/components/schemas/AssignmentHistoryItem'

    AssignmentHistoryItem:
      type: object
      properties:
        assignmentId:
          type: string
        assigneeUserId:
          type: string
        assignmentRole:
          type: string
        assignedByUserId:
          type: string
        assignedAt:
          type: string
          format: date-time
        unassignedAt:
          type: string
          format: date-time
          nullable: true
        remarks:
          type: string
          nullable: true

    AssignmentSummary:
      type: object
      properties:
        currentPrimaryOwnerUserId:
          type: string
          nullable: true
        currentReviewerUserId:
          type: string
          nullable: true

    StatusTransitionRequest:
      type: object
      required: [toStatus, transitionedByUserId]
      properties:
        toStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        transitionedByUserId:
          type: string
        reasonCode:
          type: string
        remarks:
          type: string
          nullable: true

    StatusTransitionResponse:
      type: object
      properties:
        statusHistoryId:
          type: string
        applicationId:
          type: string
        fromStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        toStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        transitionedAt:
          type: string
          format: date-time

    StatusHistoryResponse:
      type: object
      properties:
        applicationId:
          type: string
        history:
          type: array
          items:
            $ref: '#/components/schemas/StatusHistoryItem'

    StatusHistoryItem:
      type: object
      properties:
        statusHistoryId:
          type: string
        fromStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        toStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        transitionedByUserId:
          type: string
        transitionedAt:
          type: string
          format: date-time
        reasonCode:
          type: string
          nullable: true
        remarks:
          type: string
          nullable: true

    ReminderDraftRequest:
      type: object
      required: [requestedByUserId, languageCode, channel]
      properties:
        requestedByUserId:
          type: string
        languageCode:
          type: string
          example: en-IN
        channel:
          type: string
          enum: [SMS, EMAIL, WHATSAPP]
        tone:
          type: string
          enum: [FORMAL, FRIENDLY, URGENT]
          default: FORMAL

    AIReminderDraftResponse:
      type: object
      properties:
        aiOutputId:
          type: string
        applicationId:
          type: string
        promptTemplateId:
          type: string
        generatedText:
          type: string
        missingDocuments:
          type: array
          items:
            $ref: '#/components/schemas/DocumentType'
        reviewStatus:
          type: string
          enum: [PENDING_APPROVAL, APPROVED, REJECTED]
        generatedAt:
          type: string
          format: date-time

    ReadinessSummaryRequest:
      type: object
      required: [requestedByUserId]
      properties:
        requestedByUserId:
          type: string
        includeValidationFindings:
          type: boolean
          default: true
        includePendingItems:
          type: boolean
          default: true

    AIReadinessSummaryResponse:
      type: object
      properties:
        aiOutputId:
          type: string
        applicationId:
          type: string
        promptTemplateId:
          type: string
        generatedSummary:
          type: string
        readinessDecision:
          type: string
          enum: [READY_FOR_REVIEW, NOT_READY]
        keyGaps:
          type: array
          items:
            type: string
        reviewStatus:
          type: string
          enum: [PENDING_APPROVAL, APPROVED, REJECTED]
        generatedAt:
          type: string
          format: date-time

    LatestReadinessSummary:
      type: object
      nullable: true
      properties:
        aiOutputId:
          type: string
        readinessDecision:
          type: string
          enum: [READY_FOR_REVIEW, NOT_READY]
        reviewStatus:
          type: string
          enum: [PENDING_APPROVAL, APPROVED, REJECTED]
        generatedAt:
          type: string
          format: date-time

    AIOutputApprovalRequest:
      type: object
      required: [decision, reviewedByUserId]
      properties:
        decision:
          type: string
          enum: [APPROVED, REJECTED]
        reviewedByUserId:
          type: string
        remarks:
          type: string
          nullable: true

    AIOutputApprovalResponse:
      type: object
      properties:
        aiReviewId:
          type: string
        aiOutputId:
          type: string
        decision:
          type: string
          enum: [APPROVED, REJECTED]
        reviewedAt:
          type: string
          format: date-time

    ApplicationReportResponse:
      type: object
      properties:
        generatedAt:
          type: string
          format: date-time
        totals:
          $ref: '#/components/schemas/ApplicationReportTotals'
        items:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationReportItem'

    ApplicationReportTotals:
      type: object
      properties:
        totalApplications:
          type: integer
        readyForReviewCount:
          type: integer
        inProgressCount:
          type: integer
        missingDocumentsCount:
          type: integer
        overdueCount:
          type: integer

    ApplicationReportItem:
      type: object
      properties:
        applicationId:
          type: string
        applicationReferenceNumber:
          type: string
        applicantName:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessPercentage:
          type: number
        pendingDocumentCount:
          type: integer
        ownerUserId:
          type: string
          nullable: true
        ageInDays:
          type: integer

    ReadinessReportResponse:
      type: object
      properties:
        applicationId:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        checklistSummary:
          $ref: '#/components/schemas/ChecklistSummary'
        latestApprovedReadinessSummary:
          $ref: '#/components/schemas/ApprovedReadinessSummary'
        pendingItems:
          type: array
          items:
            type: string

    ApprovedReadinessSummary:
      type: object
      nullable: true
      properties:
        aiOutputId:
          type: string
        generatedSummary:
          type: string
        generatedAt:
          type: string
          format: date-time
        approvedByUserId:
          type: string

    ApplicationClosureRequest:
      type: object
      required: [closureReason, closedByUserId]
      properties:
        closureReason:
          type: string
          enum: [COMPLETED, WITHDRAWN_BY_CUSTOMER, ABANDONED, DUPLICATE]
        closedByUserId:
          type: string
        remarks:
          type: string
          nullable: true

    ApplicationClosureResponse:
      type: object
      properties:
        closureId:
          type: string
        applicationId:
          type: string
        finalStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        closedAt:
          type: string
          format: date-time

    ErrorResponse:
      type: object
      properties:
        errorCode:
          type: string
        message:
          type: string
        correlationId:
          type: string
        details:
          type: array
          items:
            type: string

    ApplicationStatus:
      type: string
      enum:
        - NEW
        - DOCUMENTS_PENDING
        - IN_VALIDATION
        - READY_FOR_REVIEW
        - UNDER_REVIEW
        - COMPLETED
        - WITHDRAWN
        - CLOSED

    LoanProductType:
      type: string
      enum:
        - HOME_LOAN
        - PERSONAL_LOAN
        - AUTO_LOAN
        - LAP

    EmploymentType:
      type: string
      enum:
        - SALARIED
        - SELF_EMPLOYED
        - PROFESSIONAL
        - RETIRED

    IntakeChannel:
      type: string
      enum:
        - BRANCH
        - DSA
        - DIGITAL

    CompletenessLevel:
      type: string
      enum:
        - NOT_STARTED
        - PARTIAL
        - MOSTLY_COMPLETE
        - COMPLETE

    DocumentType:
      type: string
      enum:
        - KYC
        - SALARY_SLIP
        - BANK_STATEMENT
        - ADDRESS_PROOF
        - INCOME_PROOF
        - EMPLOYMENT_PROOF
        - PHOTO
        - APPLICATION_FORM
        - OTHER

    ChecklistFulfillmentStatus:
      type: string
      enum:
        - MISSING
        - PARTIAL
        - RECEIVED_PENDING_VALIDATION
        - SATISFIED
        - INVALID_OR_EXPIRED

    DocumentSource:
      type: string
      enum:
        - CUSTOMER_UPLOAD
        - BRANCH_SCAN
        - EMAIL
        - RM_COLLECTION
        - OPS_UPLOAD

    DocumentValidationStatus:
      type: string
      enum:
        - VALID
        - INVALID
        - PENDING_REVIEW
        - RESUBMISSION_REQUIRED
```

## 28. Endpoint Validation and Business Rules Matrix

| Endpoint ID | Key Validations | Business Rule Notes |
|---|---|---|
| API-01 | Applicant full name mandatory; mobile required; requested amount > 0; valid product type | Generate unique application reference number on create |
| API-02 | `pageSize` <= 100; filter enums must be valid | Return masked customer data in list responses |
| API-03 | Valid existing `applicationId` | Expose latest checklist, owner, and readiness snapshot |
| API-04 | Checklist rules depend on product type + employment type | Re-derive only if rules changed or `forceRefresh=true` |
| API-05 | Valid existing `applicationId` | Fulfillment status must reflect latest document validation state |
| API-06 | At least one document required; file metadata mandatory; version >= 1 | Preserve version history; no overwrite of prior submissions |
| API-07 | Submission IDs must belong to the same application | Low-confidence AI classifications should set `reviewRequired=true` |
| API-08 | Non-valid outcomes require remarks | Validation outcome updates application completeness in near real time |
| API-09 | Valid existing `applicationId` | Tasks may be system-derived rather than user-created |
| API-10 | Assignee must be an active authorized user | Only one active primary owner at a time |
| API-11 | Valid existing `applicationId` | Assignment history immutable |
| API-12 | Transition must be allowed from current state | Ready-for-review requires no mandatory missing docs and no unresolved invalid mandatory docs |
| API-13 | Valid existing `applicationId` | Status history immutable and time ordered |
| API-14 | Missing document context must exist | AI draft must remain pending approval before send/use |
| API-15 | Application data and checklist must be available | AI summary cannot directly change application status |
| API-16 | AI output must exist and not already have terminal review | Approval/rejection must capture reviewer identity and timestamp |
| API-17 | Report date range must be valid | Intended for operational dashboards and export feeds |
| API-18 | Valid existing `applicationId` | Only approved AI readiness content should be surfaced as approved summary |
| API-19 | Closure only from terminally allowed workflow states | Closed applications become read-only except audit/report retrieval |

---

## 29. Standard Error Codes

| Error Code | HTTP Status | Meaning |
|---|---:|---|
| `APP-4001` | 400 | Malformed request payload |
| `APP-4002` | 400 | Invalid filter or query parameter |
| `APP-4040` | 404 | Application not found |
| `DOC-4040` | 404 | Document submission not found |
| `CHK-4090` | 409 | Checklist cannot be re-derived in current state |
| `DOC-4221` | 422 | Unsupported file type or invalid file metadata |
| `DOC-4222` | 422 | Validation remarks required for selected status |
| `ASN-4221` | 422 | Invalid assignee or assignment role |
| `WF-4091` | 409 | Invalid workflow transition |
| `WF-4092` | 409 | Application not eligible for closure |
| `AI-4040` | 404 | AI output not found |
| `AI-4091` | 409 | AI output already reviewed |
| `SEC-4030` | 403 | User not authorized for requested action |
| `RAT-4290` | 429 | Rate limit exceeded |
| `GEN-5000` | 500 | Unexpected internal server error |

---

## 30. API Security and Access Control

| Role | Key Permissions |
|---|---|
| Loan Officer | Create applications, register documents, view checklist, request AI reminder drafts |
| Operations User | View triage queue, assign owners, validate documents, transition statuses |
| Relationship Manager | View assigned applications, request reminder drafts, register customer-submitted documents |
| Reviewer | View full application, generate/read readiness summaries, approve/reject AI outputs |
| Branch Manager | View branch reports, reassign ownership, monitor overdue applications |
| Admin/Audit | Read audit-linked entities and traceability references; no business data mutation in normal operations |

### 30.1 Security Controls
- OAuth2/JWT or enterprise SSO bearer token required for all protected endpoints.
- Authorization must be enforced both at endpoint level and record/branch scope level.
- PII fields must be masked in non-privileged responses and logs.
- Uploaded file access must be indirect via secure object storage references, not direct public URLs.
- Audit events should capture actor, action, entity, before/after state where applicable, timestamp, and correlation ID.
- AI endpoints must record prompt template ID, model/version, input context reference, and reviewer outcome.

---

## 31. Sample API Payloads

### 31.1 Create Application Request
```json
{
  "applicant": {
    "fullName": "Rajesh Kumar",
    "customerId": "CUST-88291",
    "mobileNumber": "+919876543210",
    "email": "rajesh.kumar@example.com",
    "panMasked": "ABCDE1234F",
    "employmentType": "SALARIED"
  },
  "loan": {
    "productType": "HOME_LOAN",
    "requestedAmount": 5000000,
    "branchCode": "BR001"
  },
  "intake": {
    "channel": "BRANCH",
    "intakeDateTime": "2026-07-03T10:15:00Z"
  }
}
```

### 31.2 Create Application Response
```json
{
  "applicationId": "APP-20260703-0001",
  "applicationReferenceNumber": "HL-BR001-20260703-0001",
  "status": "NEW",
  "createdAt": "2026-07-03T10:15:12Z"
}
```

### 31.3 Register Documents Request
```json
{
  "documents": [
    {
      "documentType": "KYC",
      "fileName": "pan_card_rajesh.pdf",
      "receivedDate": "2026-07-03",
      "source": "BRANCH_SCAN",
      "uploaderUserId": "USR-104",
      "versionNumber": 1,
      "storageReference": "obj://docs/2026/07/03/pan_card_rajesh.pdf",
      "mimeType": "application/pdf",
      "fileSizeBytes": 245112
    },
    {
      "documentType": "SALARY_SLIP",
      "fileName": "salary_jun_2026.pdf",
      "receivedDate": "2026-07-03",
      "source": "BRANCH_SCAN",
      "uploaderUserId": "USR-104",
      "versionNumber": 1,
      "storageReference": "obj://docs/2026/07/03/salary_jun_2026.pdf",
      "mimeType": "application/pdf",
      "fileSizeBytes": 198421
    }
  ]
}
```

### 31.4 Document Validation Request
```json
{
  "validationStatus": "VALID",
  "validatorUserId": "USR-OPS-220",
  "remarks": "Name and recency checks passed",
  "checks": [
    {
      "checkCode": "NAME_MATCH",
      "result": "PASS",
      "remarks": "Applicant name matches application"
    },
    {
      "checkCode": "RECENCY",
      "result": "PASS",
      "remarks": "Document within acceptable period"
    }
  ]
}
```

### 31.5 AI Reminder Draft Response
```json
{
  "aiOutputId": "AIO-1045",
  "applicationId": "APP-20260703-0001",
  "promptTemplateId": "PRM-02",
  "generatedText": "Dear Mr. Rajesh Kumar, please share your latest bank statements and address proof to proceed with your home loan application.",
  "missingDocuments": ["BANK_STATEMENT", "ADDRESS_PROOF"],
  "reviewStatus": "PENDING_APPROVAL",
  "generatedAt": "2026-07-03T11:04:22Z"
}
```

---

## 32. API-to-Requirement Traceability Matrix

| Endpoint ID | Method | Path | Functional Requirements | Primary User Stories |
|---|---|---|---|---|
| API-01 | POST | `/applications` | FR-01 | Create loan application |
| API-02 | GET | `/applications` | FR-06, FR-08 | View triage queue |
| API-03 | GET | `/applications/{applicationId}` | FR-01, FR-08 | View application tracking detail |
| API-04 | POST | `/applications/{applicationId}/checklist/derive` | FR-02, FR-04 | Auto-identify required documents |
| API-05 | GET | `/applications/{applicationId}/checklist` | FR-02, FR-04 | Track checklist fulfillment |
| API-06 | POST | `/applications/{applicationId}/documents` | FR-03, FR-04 | Register received documents |
| API-07 | POST | `/applications/{applicationId}/documents/classify` | FR-02, FR-03 | Classify submitted documents |
| API-08 | POST | `/documents/{documentSubmissionId}/validations` | FR-05 | Validate documents |
| API-09 | GET | `/applications/{applicationId}/tasks` | FR-06 | View pending actions |
| API-10 | POST | `/applications/{applicationId}/assignments` | FR-07 | Assign ownership |
| API-11 | GET | `/applications/{applicationId}/assignments` | FR-07 | View assignment history |
| API-12 | POST | `/applications/{applicationId}/status-transitions` | FR-08 | Update workflow status |
| API-13 | GET | `/applications/{applicationId}/status-history` | FR-08 | View status audit trail |
| API-14 | POST | `/ai/applications/{applicationId}/reminder-drafts` | FR-09 | Draft customer reminder |
| API-15 | POST | `/ai/applications/{applicationId}/readiness-summaries` | FR-10 | Generate readiness summary |
| API-16 | POST | `/ai/outputs/{aiOutputId}/approvals` | FR-09, FR-10 | Approve AI-generated content |
| API-17 | GET | `/reports/applications` | FR-11 | View operational reporting |
| API-18 | GET | `/reports/applications/{applicationId}/readiness` | FR-10, FR-11 | View application readiness report |
| API-19 | POST | `/applications/{applicationId}/closure` | FR-12 | Close application |

---

## 33. Versioning Strategy

- Base path versioning is used: `/v1`.
- Non-breaking additive changes may include optional request fields, optional response fields, and new enum values only when clients are contractually prepared.
- Breaking changes require a new major version path such as `/v2`.
- Prompt template versions and AI model versions are versioned independently from API version.
- Deprecated endpoints should be supported for a defined transition window per bank governance standards.

---

## 34. Assumptions and Constraints

- This API spec covers internal bank application workflows and not direct customer self-service flows.
- Actual binary file transfer may be handled via pre-signed upload flow or document service integration; this spec models metadata registration after upload.
- AI-generated outputs are assistive only and require human review/approval before operational use where mandated.
- Checklist derivation rules are configurable and may evolve by product, geography, and policy.
- Branch/user/role master data is assumed to be sourced from enterprise identity/reference systems.
- Audit storage and observability platforms exist outside this API boundary but must receive correlation-compatible identifiers.

---

## 35. Completion Checklist

- [x] Core intake endpoint defined
- [x] Checklist derivation and retrieval endpoints defined
- [x] Document registration, classification, and validation endpoints defined
- [x] Assignment and workflow status endpoints defined
- [x] AI reminder and readiness summary endpoints defined
- [x] Reporting and closure endpoints defined
- [x] Standard schemas, error formats, and security model included
- [x] Traceability hooks included for requirements and AI governance
- [x] Sample payloads and OpenAPI contract included## 36. OpenAPI 3.0.3 Contract

```yaml
openapi: 3.0.3
info:
  title: Retail Banking Loan Document Validation & Processing Tracker API
  version: 1.0.0
  description: |
    Internal API for loan application intake, checklist tracking, document validation,
    workflow management, AI-assisted reminder drafting, and readiness reporting.
servers:
  - url: https://api.bank.internal/v1
    description: Production
  - url: https://sandbox.bank.internal/v1
    description: Sandbox

tags:
  - name: Applications
  - name: Checklist
  - name: Documents
  - name: Validation
  - name: Tasks
  - name: Assignments
  - name: Workflow
  - name: AI
  - name: Reports
  - name: Closure

security:
  - bearerAuth: []

paths:
  /applications:
    post:
      tags: [Applications]
      summary: Create loan application
      operationId: createApplication
      x-requirements: [FR-01]
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateApplicationRequest'
            examples:
              homeLoanIntake:
                value:
                  customer:
                    customerId: CUST-900112
                    fullName: Rajesh Kumar
                    mobile: "+919876543210"
                    email: "rajesh.kumar@example.com"
                  loan:
                    productType: HOME_LOAN
                    requestedAmount: 5000000
                    currency: INR
                    tenureMonths: 240
                  employment:
                    employmentType: SALARIED
                    employerName: "ABC Technologies Pvt Ltd"
                  sourcing:
                    branchCode: BR-MUM-001
                    relationshipManagerId: RM-1209
                  intakeChannel: BRANCH
      responses:
        '201':
          description: Application created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '409':
          $ref: '#/components/responses/Conflict'
        '500':
          $ref: '#/components/responses/InternalServerError'

    get:
      tags: [Applications]
      summary: Search or list applications
      operationId: listApplications
      x-requirements: [FR-06, FR-11]
      parameters:
        - in: query
          name: status
          schema:
            $ref: '#/components/schemas/ApplicationStatus'
        - in: query
          name: ownerUserId
          schema:
            type: string
        - in: query
          name: branchCode
          schema:
            type: string
        - in: query
          name: productType
          schema:
            $ref: '#/components/schemas/LoanProductType'
        - in: query
          name: completenessState
          schema:
            $ref: '#/components/schemas/CompletenessState'
        - in: query
          name: page
          schema:
            type: integer
            minimum: 1
            default: 1
        - in: query
          name: pageSize
          schema:
            type: integer
            minimum: 1
            maximum: 200
            default: 20
      responses:
        '200':
          description: Paginated applications
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationListResponse'

  /applications/{applicationId}:
    get:
      tags: [Applications]
      summary: Get application detail
      operationId: getApplication
      x-requirements: [FR-01, FR-08]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Application detail
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationDetailResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/checklist/derive:
    post:
      tags: [Checklist]
      summary: Derive required checklist
      operationId: deriveChecklist
      x-requirements: [FR-02, FR-04]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: false
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/DeriveChecklistRequest'
      responses:
        '200':
          description: Checklist derived
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'

  /applications/{applicationId}/checklist:
    get:
      tags: [Checklist]
      summary: Get application checklist
      operationId: getChecklist
      x-requirements: [FR-02, FR-04]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Checklist detail
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'

  /applications/{applicationId}/documents:
    post:
      tags: [Documents]
      summary: Register submitted document metadata
      operationId: registerDocument
      x-requirements: [FR-03, FR-04]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RegisterDocumentRequest'
            examples:
              salarySlip:
                value:
                  checklistItemCode: SALARY_SLIP
                  documentType: SALARY_SLIP
                  fileName: salary-slip-mar-2026.pdf
                  fileReference: docstore://upl/874334
                  mimeType: application/pdf
                  fileSizeBytes: 245812
                  receivedDate: '2026-03-28'
                  source: CUSTOMER_EMAIL
                  versionNumber: 1
                  uploadedByUserId: U-LO-1002
      responses:
        '201':
          description: Document registered
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentSubmissionResponse'
        '400':
          $ref: '#/components/responses/BadRequest'

  /applications/{applicationId}/documents/classify:
    post:
      tags: [Documents]
      summary: Classify documents for an application
      operationId: classifyDocuments
      x-requirements: [FR-02, FR-03]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ClassifyDocumentsRequest'
      responses:
        '200':
          description: Classification result
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentClassificationResponse'

  /documents/{documentSubmissionId}/validations:
    post:
      tags: [Validation]
      summary: Validate a submitted document
      operationId: validateDocument
      x-requirements: [FR-05]
      parameters:
        - $ref: '#/components/parameters/DocumentSubmissionId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ValidateDocumentRequest'
      responses:
        '201':
          description: Validation recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentValidationResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '403':
          $ref: '#/components/responses/Forbidden'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/tasks:
    get:
      tags: [Tasks]
      summary: List pending or completed tasks
      operationId: listTasks
      x-requirements: [FR-06]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
        - in: query
          name: status
          schema:
            $ref: '#/components/schemas/TaskStatus'
      responses:
        '200':
          description: Task list
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TaskListResponse'

  /applications/{applicationId}/assignments:
    post:
      tags: [Assignments]
      summary: Assign application ownership
      operationId: createAssignment
      x-requirements: [FR-07]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateAssignmentRequest'
      responses:
        '201':
          description: Assignment created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentResponse'

    get:
      tags: [Assignments]
      summary: Get assignment history
      operationId: listAssignments
      x-requirements: [FR-07]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Assignment history
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentListResponse'

  /applications/{applicationId}/status-transitions:
    post:
      tags: [Workflow]
      summary: Transition application workflow status
      operationId: transitionStatus
      x-requirements: [FR-08]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/StatusTransitionRequest'
      responses:
        '201':
          description: Status transitioned
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusTransitionResponse'
        '409':
          $ref: '#/components/responses/Conflict'

  /applications/{applicationId}/status-history:
    get:
      tags: [Workflow]
      summary: Get workflow status history
      operationId: getStatusHistory
      x-requirements: [FR-08]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Status history
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusHistoryResponse'

  /ai/applications/{applicationId}/reminder-drafts:
    post:
      tags: [AI]
      summary: Generate AI draft reminder for missing documents
      operationId: generateReminderDraft
      x-requirements: [FR-09]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GenerateReminderDraftRequest'
      responses:
        '201':
          description: Reminder draft generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutputResponse'

  /ai/applications/{applicationId}/readiness-summaries:
    post:
      tags: [AI]
      summary: Generate AI readiness summary
      operationId: generateReadinessSummary
      x-requirements: [FR-10]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: false
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GenerateReadinessSummaryRequest'
      responses:
        '201':
          description: Readiness summary generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutputResponse'

  /ai/outputs/{aiOutputId}/approvals:
    post:
      tags: [AI]
      summary: Approve or reject AI output
      operationId: approveAiOutput
      x-requirements: [FR-09, FR-10]
      parameters:
        - $ref: '#/components/parameters/AiOutputId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AiApprovalRequest'
      responses:
        '201':
          description: Approval recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiApprovalResponse'

  /reports/applications:
    get:
      tags: [Reports]
      summary: Operational report for applications
      operationId: getApplicationsReport
      x-requirements: [FR-11]
      parameters:
        - in: query
          name: fromDate
          schema:
            type: string
            format: date
        - in: query
          name: toDate
          schema:
            type: string
            format: date
        - in: query
          name: branchCode
          schema:
            type: string
        - in: query
          name: productType
          schema:
            $ref: '#/components/schemas/LoanProductType'
        - in: query
          name: groupBy
          schema:
            type: string
            enum: [BRANCH, PRODUCT, OWNER, STATUS, DAY]
      responses:
        '200':
          description: Aggregated operational report
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationsReportResponse'

  /reports/applications/{applicationId}/readiness:
    get:
      tags: [Reports]
      summary: Get application readiness report
      operationId: getReadinessReport
      x-requirements: [FR-10, FR-11]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Readiness report
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ReadinessReportResponse'

  /applications/{applicationId}/closure:
    post:
      tags: [Closure]
      summary: Close application
      operationId: closeApplication
      x-requirements: [FR-12]
      parameters:
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CloseApplicationRequest'
      responses:
        '201':
          description: Application closed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ClosureResponse'

components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

  parameters:
    ApplicationId:
      name: applicationId
      in: path
      required: true
      schema:
        type: string
      description: Internal application identifier
    DocumentSubmissionId:
      name: documentSubmissionId
      in: path
      required: true
      schema:
        type: string
    AiOutputId:
      name: aiOutputId
      in: path
      required: true
      schema:
        type: string

  responses:
    BadRequest:
      description: Invalid request
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    Forbidden:
      description: Access denied
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    NotFound:
      description: Resource not found
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    Conflict:
      description: Conflict with current state
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    InternalServerError:
      description: Unexpected error
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'

  schemas:
    CreateApplicationRequest:
      type: object
      required: [customer, loan, employment, sourcing, intakeChannel]
      properties:
        customer:
          $ref: '#/components/schemas/CustomerPayload'
        loan:
          $ref: '#/components/schemas/LoanPayload'
        employment:
          $ref: '#/components/schemas/EmploymentPayload'
        sourcing:
          $ref: '#/components/schemas/SourcingPayload'
        intakeChannel:
          type: string
          enum: [BRANCH, CALL_CENTER, RM_ASSISTED, OPERATIONS]
        externalReference:
          type: string

    CustomerPayload:
      type: object
      required: [fullName, mobile]
      properties:
        customerId:
          type: string
        fullName:
          type: string
          maxLength: 200
        mobile:
          type: string
        email:
          type: string
          format: email
        panMasked:
          type: string

    LoanPayload:
      type: object
      required: [productType, requestedAmount, currency]
      properties:
        productType:
          $ref: '#/components/schemas/LoanProductType'
        requestedAmount:
          type: number
          format: double
          minimum: 1
        currency:
          type: string
          example: INR
        tenureMonths:
          type: integer
          minimum: 1

    EmploymentPayload:
      type: object
      required: [employmentType]
      properties:
        employmentType:
          $ref: '#/components/schemas/EmploymentType'
        employerName:
          type: string
        businessName:
          type: string

    SourcingPayload:
      type: object
      required: [branchCode]
      properties:
        branchCode:
          type: string
        relationshipManagerId:
          type: string
        sourcedByUserId:
          type: string

    ApplicationResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              $ref: '#/components/schemas/Application'

    ApplicationListResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                items:
                  type: array
                  items:
                    $ref: '#/components/schemas/ApplicationSummary'
                page:
                  type: integer
                pageSize:
                  type: integer
                totalCount:
                  type: integer

    ApplicationDetailResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              allOf:
                - $ref: '#/components/schemas/Application'
                - type: object
                  properties:
                    checklistSummary:
                      $ref: '#/components/schemas/ChecklistSummary'
                    latestAssignment:
                      $ref: '#/components/schemas/Assignment'
                    pendingTasks:
                      type: array
                      items:
                        $ref: '#/components/schemas/Task'

    Application:
      type: object
      properties:
        applicationId:
          type: string
        applicationReference:
          type: string
        customer:
          $ref: '#/components/schemas/CustomerPayload'
        loan:
          $ref: '#/components/schemas/LoanPayload'
        employment:
          $ref: '#/components/schemas/EmploymentPayload'
        sourcing:
          $ref: '#/components/schemas/SourcingPayload'
        intakeChannel:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessState:
          $ref: '#/components/schemas/CompletenessState'
        createdAt:
          type: string
          format: date-time
        createdByUserId:
          type: string
        updatedAt:
          type: string
          format: date-time

    ApplicationSummary:
      type: object
      properties:
        applicationId:
          type: string
        applicationReference:
          type: string
        customerName:
          type: string
        productType:
          $ref: '#/components/schemas/LoanProductType'
        requestedAmount:
          type: number
        branchCode:
          type: string
        ownerUserId:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessState:
          $ref: '#/components/schemas/CompletenessState'
        ageInDays:
          type: integer

    DeriveChecklistRequest:
      type: object
      properties:
        forceRefresh:
          type: boolean
          default: false
        reasonCode:
          type: string
          enum: [INITIAL_DERIVATION, PROFILE_CHANGE, POLICY_REFRESH]

    ChecklistResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                applicationId:
                  type: string
                derivedAt:
                  type: string
                  format: date-time
                derivationVersion:
                  type: string
                items:
                  type: array
                  items:
                    $ref: '#/components/schemas/ChecklistItem'
                summary:
                  $ref: '#/components/schemas/ChecklistSummary'

    ChecklistItem:
      type: object
      properties:
        checklistItemCode:
          type: string
        documentType:
          $ref: '#/components/schemas/DocumentType'
        displayName:
          type: string
        category:
          type: string
        required:
          type: boolean
        minimumFilesRequired:
          type: integer
        receivedFilesCount:
          type: integer
        fulfillmentStatus:
          $ref: '#/components/schemas/ChecklistFulfillmentStatus'
        latestValidationStatus:
          $ref: '#/components/schemas/ValidationStatus'
        remarks:
          type: string

    ChecklistSummary:
      type: object
      properties:
        totalRequiredItems:
          type: integer
        completedItems:
          type: integer
        missingItems:
          type: integer
        invalidItems:
          type: integer
        pendingReviewItems:
          type: integer
        completenessPercent:
          type: number
          format: double
        completenessState:
          $ref: '#/components/schemas/CompletenessState'

    RegisterDocumentRequest:
      type: object
      required:
        - checklistItemCode
        - documentType
        - fileName
        - fileReference
        - mimeType
        - fileSizeBytes
        - receivedDate
        - source
        - versionNumber
        - uploadedByUserId
      properties:
        checklistItemCode:
          type: string
        documentType:
          $ref: '#/components/schemas/DocumentType'
        fileName:
          type: string
        fileReference:
          type: string
        mimeType:
          type: string
        fileSizeBytes:
          type: integer
          minimum: 1
        receivedDate:
          type: string
          format: date
        source:
          type: string
          enum: [CUSTOMER_EMAIL, BRANCH_SCAN, RM_UPLOAD, OPERATIONS_UPLOAD, SYSTEM_MIGRATION]
        versionNumber:
          type: integer
          minimum: 1
        uploadedByUserId:
          type: string
        notes:
          type: string

    DocumentSubmissionResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              $ref: '#/components/schemas/DocumentSubmission'

    DocumentSubmission:
      type: object
      properties:
        documentSubmissionId:
          type: string
        applicationId:
          type: string
        checklistItemCode:
          type: string
        documentType:
          $ref: '#/components/schemas/DocumentType'
        fileName:
          type: string
        fileReference:
          type: string
        mimeType:
          type: string
        fileSizeBytes:
          type: integer
        receivedDate:
          type: string
          format: date
        source:
          type: string
        versionNumber:
          type: integer
        classificationStatus:
          type: string
          enum: [UNCLASSIFIED, CLASSIFIED, OVERRIDDEN]
        validationStatus:
          $ref: '#/components/schemas/ValidationStatus'
        createdAt:
          type: string
          format: date-time

    ClassifyDocumentsRequest:
      type: object
      required: [documentSubmissionIds]
      properties:
        documentSubmissionIds:
          type: array
          minItems: 1
          items:
            type: string
        mode:
          type: string
          enum: [ASSISTED, FORCE_RECLASSIFY]
          default: ASSISTED

    DocumentClassificationResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                applicationId:
                  type: string
                results:
                  type: array
                  items:
                    type: object
                    properties:
                      documentSubmissionId:
                        type: string
                      predictedDocumentType:
                        $ref: '#/components/schemas/DocumentType'
                      confidenceScore:
                        type: number
                        format: double
                      classificationStatus:
                        type: string
                      rationale:
                        type: string

    ValidateDocumentRequest:
      type: object
      required: [validationStatus, validatedByUserId]
      properties:
        validationStatus:
          $ref: '#/components/schemas/ValidationStatus'
        validatedByUserId:
          type: string
        ruleResults:
          type: array
          items:
            $ref: '#/components/schemas/ValidationRuleResult'
        remarks:
          type: string

    ValidationRuleResult:
      type: object
      required: [ruleCode, outcome]
      properties:
        ruleCode:
          type: string
          enum:
            - LEGIBILITY
            - RECENCY
            - NAME_MATCH
            - MANDATORY_FIELDS
            - FILE_FORMAT
            - DUPLICATE_CHECK
        outcome:
          type: string
          enum: [PASS, FAIL, WARNING, NOT_APPLICABLE]
        message:
          type: string

    DocumentValidationResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                validationId:
                  type: string
                documentSubmissionId:
                  type: string
                validationStatus:
                  $ref: '#/components/schemas/ValidationStatus'
                remarks:
                  type: string
                validatedByUserId:
                  type: string
                validatedAt:
                  type: string
                  format: date-time

    TaskListResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                items:
                  type: array
                  items:
                    $ref: '#/components/schemas/Task'

    Task:
      type: object
      properties:
        taskId:
          type: string
        taskType:
          type: string
          enum: [FOLLOW_UP, VALIDATE_DOCUMENT, REVIEW_COMPLETENESS, ASSIGN_OWNER, STATUS_UPDATE]
        title:
          type: string
        status:
          $ref: '#/components/schemas/TaskStatus'
        dueAt:
          type: string
          format: date-time
        assignedToUserId:
          type: string
        createdAt:
          type: string
          format: date-time

    CreateAssignmentRequest:
      type: object
      required: [assigneeUserId, assignmentRole, assignedByUserId]
      properties:
        assigneeUserId:
          type: string
        assignmentRole:
          type: string
          enum: [PRIMARY_OWNER, SECONDARY_OWNER, REVIEWER, OPERATIONS_HANDLER]
        assignedByUserId:
          type: string
        reason:
          type: string

    AssignmentResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              $ref: '#/components/schemas/Assignment'

    AssignmentListResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                items:
                  type: array
                  items:
                    $ref: '#/components/schemas/Assignment'

    Assignment:
      type: object
      properties:
        assignmentId:
          type: string
        applicationId:
          type: string
        assigneeUserId:
          type: string
        assignmentRole:
          type: string
        assignedByUserId:
          type: string
        assignedAt:
          type: string
          format: date-time
        active:
          type: boolean
        reason:
          type: string

    StatusTransitionRequest:
      type: object
      required: [toStatus, changedByUserId]
      properties:
        toStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        changedByUserId:
          type: string
        reasonCode:
          type: string
          enum:
            - INTAKE_COMPLETED
            - DOCUMENTS_PENDING
            - VALIDATION_IN_PROGRESS
            - READY_FOR_REVIEW
            - SENT_BACK
            - CUSTOMER_WITHDREW
            - DUPLICATE_APPLICATION
            - EXPIRED
        remarks:
          type: string

    StatusTransitionResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                statusHistoryId:
                  type: string
                applicationId:
                  type: string
                fromStatus:
                  $ref: '#/components/schemas/ApplicationStatus'
                toStatus:
                  $ref: '#/components/schemas/ApplicationStatus'
                changedByUserId:
                  type: string
                changedAt:
                  type: string
                  format: date-time
                remarks:
                  type: string

    StatusHistoryResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                items:
                  type: array
                  items:
                    type: object
                    properties:
                      statusHistoryId:
                        type: string
                      fromStatus:
                        $ref: '#/components/schemas/ApplicationStatus'
                      toStatus:
                        $ref: '#/components/schemas/ApplicationStatus'
                      reasonCode:
                        type: string
                      remarks:
                        type: string
                      changedByUserId:
                        type: string
                      changedAt:
                        type: string
                        format: date-time

    GenerateReminderDraftRequest:
      type: object
      properties:
        channel:
          type: string
          enum: [SMS, EMAIL, WHATSAPP]
        tone:
          type: string
          enum: [FORMAL, FRIENDLY, URGENT]
        language:
          type: string
          enum: [en-IN, hi-IN]
        includeChecklist:
          type: boolean
          default: true

    GenerateReadinessSummaryRequest:
      type: object
      properties:
        audience:
          type: string
          enum: [REVIEWER, MANAGER, OPERATIONS]
        includeRisks:
          type: boolean
          default: true

    AiOutputResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              $ref: '#/components/schemas/AiOutput'

    AiOutput:
      type: object
      properties:
        aiOutputId:
          type: string
        applicationId:
          type: string
        outputType:
          type: string
          enum: [REMINDER_DRAFT, READINESS_SUMMARY]
        promptTemplateVersion:
          type: string
        modelName:
          type: string
        modelVersion:
          type: string
        generatedText:
          type: string
        generatedStructuredData:
          type: object
          additionalProperties: true
        status:
          type: string
          enum: [GENERATED, APPROVED, REJECTED, SUPERSEDED]
        generatedAt:
          type: string
          format: date-time
        generatedByUserId:
          type: string

    AiApprovalRequest:
      type: object
      required: [decision, reviewedByUserId]
      properties:
        decision:
          type: string
          enum: [APPROVE, REJECT]
        reviewedByUserId:
          type: string
        comments:
          type: string

    AiApprovalResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                approvalId:
                  type: string
                aiOutputId:
                  type: string
                decision:
                  type: string
                reviewedByUserId:
                  type: string
                reviewedAt:
                  type: string
                  format: date-time
                comments:
                  type: string

    ApplicationsReportResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                generatedAt:
                  type: string
                  format: date-time
                filters:
                  type: object
                  additionalProperties: true
                rows:
                  type: array
                  items:
                    type: object
                    additionalProperties: true

    ReadinessReportResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                applicationId:
                  type: string
                status:
                  $ref: '#/components/schemas/ApplicationStatus'
                completenessSummary:
                  $ref: '#/components/schemas/ChecklistSummary'
                missingDocuments:
                  type: array
                  items:
                    type: string
                invalidDocuments:
                  type: array
                  items:
                    type: string
                readinessDecision:
                  type: string
                  enum: [READY, NOT_READY, CONDITIONAL]
                latestAiSummary:
                  $ref: '#/components/schemas/AiOutput'

    CloseApplicationRequest:
      type: object
      required: [closureReason, closedByUserId]
      properties:
        closureReason:
          type: string
          enum: [READY_FOR_REVIEW, CUSTOMER_WITHDREW, REJECTED_PRE_SCREEN, DUPLICATE, EXPIRED]
        closedByUserId:
          type: string
        remarks:
          type: string

    ClosureResponse:
      allOf:
        - $ref: '#/components/schemas/ApiEnvelope'
        - type: object
          properties:
            data:
              type: object
              properties:
                closureId:
                  type: string
                applicationId:
                  type: string
                closureReason:
                  type: string
                closedByUserId:
                  type: string
                closedAt:
                  type: string
                  format: date-time

    ApiEnvelope:
      type: object
      properties:
        meta:
          type: object
          properties:
            correlationId:
              type: string
            timestamp:
              type: string
              format: date-time
            version:
              type: string

    ErrorResponse:
      type: object
      properties:
        error:
          type: object
          properties:
            code:
              type: string
            message:
              type: string
            details:
              type: array
              items:
                type: object
                properties:
                  field:
                    type: string
                  issue:
                    type: string
            correlationId:
              type: string

    LoanProductType:
      type: string
      enum: [HOME_LOAN, PERSONAL_LOAN, LAP, AUTO_LOAN]

    EmploymentType:
      type: string
      enum: [SALARIED, SELF_EMPLOYED, PROFESSIONAL, PENSIONER]

    DocumentType:
      type: string
      enum:
        - KYC_ID
        - KYC_ADDRESS
        - SALARY_SLIP
        - BANK_STATEMENT
        - ADDRESS_PROOF
        - INCOME_PROOF
        - EMPLOYMENT_PROOF
        - PROPERTY_DOCUMENT
        - PHOTO
        - OTHER

    ValidationStatus:
      type: string
      enum: [PENDING_REVIEW, VALID, INVALID, RESUBMISSION_REQUIRED]

    ApplicationStatus:
      type: string
      enum:
        - NEW
        - INTAKE_COMPLETED
        - DOCUMENTS_PENDING
        - VALIDATION_IN_PROGRESS
        - READY_FOR_REVIEW
        - ON_HOLD
        - CLOSED

    CompletenessState:
      type: string
      enum: [NOT_STARTED, PARTIAL, COMPLETE, BLOCKED]

    ChecklistFulfillmentStatus:
      type: string
      enum: [MISSING, PARTIAL, RECEIVED, VALIDATED, INVALID, PENDING_REVIEW]

    TaskStatus:
      type: string
      enum: [OPEN, IN_PROGRESS, COMPLETED, CANCELLED]
```

---

## 37. Example Endpoint Interactions

### 37.1 Create Application

**Request**
```http
POST /v1/applications
Authorization: Bearer <token>
Content-Type: application/json
X-Correlation-Id: 5a595415-e4f9-4d4b-9d4b-1ea2ab1da881

{
  "customer": {
    "customerId": "CUST-900112",
    "fullName": "Rajesh Kumar",
    "mobile": "+919876543210",
    "email": "rajesh.kumar@example.com"
  },
  "loan": {
    "productType": "HOME_LOAN",
    "requestedAmount": 5000000,
    "currency": "INR",
    "tenureMonths": 240
  },
  "employment": {
    "employmentType": "SALARIED",
    "employerName": "ABC Technologies Pvt Ltd"
  },
  "sourcing": {
    "branchCode": "BR-MUM-001",
    "relationshipManagerId": "RM-1209"
  },
  "intakeChannel": "BRANCH"
}
```

**Response**
```json
{
  "meta": {
    "correlationId": "5a595415-e4f9-4d4b-9d4b-1ea2ab1da881",
    "timestamp": "2026-04-02T10:15:44Z",
    "version": "1.0"
  },
  "data": {
    "applicationId": "APP-20260402-000145",
    "applicationReference": "HL-MUM-2026-000145",
    "customer": {
      "customerId": "CUST-900112",
      "fullName": "Rajesh Kumar",
      "mobile": "+919876543210",
      "email": "rajesh.kumar@example.com"
    },
    "loan": {
      "productType": "HOME_LOAN",
      "requestedAmount": 5000000,
      "currency": "INR",
      "tenureMonths": 240
    },
    "employment": {
      "employmentType": "SALARIED",
      "employerName": "ABC Technologies Pvt Ltd"
    },
    "sourcing": {
      "branchCode": "BR-MUM-001",
      "relationshipManagerId": "RM-1209"
    },
    "intakeChannel": "BRANCH",
    "status": "NEW",
    "completenessState": "NOT_STARTED",
    "createdAt": "2026-04-02T10:15:44Z",
    "createdByUserId": "U-LO-1002",
    "updatedAt": "2026-04-02T10:15:44Z"
  }
}
```

### 37.2 Derive Checklist

**Request**
```http
POST /v1/applications/APP-20260402-000145/checklist/derive
Authorization: Bearer <token>
Content-Type: application/json

{
  "forceRefresh": false,
  "reasonCode": "INITIAL_DERIVATION"
}
```

**Response**
```json
{
  "meta": {
    "correlationId": "6f5583db-6373-49af-988d-cd6ceaf1c1bd",
    "timestamp": "2026-04-02T10:16:12Z",
    "version": "1.0"
  },
  "data": {
    "applicationId": "APP-20260402-000145",
    "derivedAt": "2026-04-02T10:16:12Z",
    "derivationVersion": "CHK-HL-SALARIED-v4",
    "items": [
      {
        "checklistItemCode": "KYC_ID",
        "documentType": "KYC_ID",
        "displayName": "Identity Proof",
        "category": "KYC",
        "required": true,
        "minimumFilesRequired": 1,
        "receivedFilesCount": 0,
        "fulfillmentStatus": "MISSING",
        "latestValidationStatus": "PENDING_REVIEW"
      },
      {
        "checklistItemCode": "SALARY_SLIP",
        "documentType": "SALARY_SLIP",
        "displayName": "Latest Salary Slips",
        "category": "INCOME",
        "required": true,
        "minimumFilesRequired": 3,
        "receivedFilesCount": 0,
        "fulfillmentStatus": "MISSING",
        "latestValidationStatus": "PENDING_REVIEW"
      },
      {
        "checklistItemCode": "BANK_STATEMENT",
        "documentType": "BANK_STATEMENT",
        "displayName": "Last 6 Months Bank Statement",
        "category": "BANKING",
        "required": true,
        "minimumFilesRequired": 1,
        "receivedFilesCount": 0,
        "fulfillmentStatus": "MISSING",
        "latestValidationStatus": "PENDING_REVIEW"
      },
      {
        "checklistItemCode": "ADDRESS_PROOF",
        "documentType": "ADDRESS_PROOF",
        "displayName": "Current Address Proof",
        "category": "KYC",
        "required": true,
        "minimumFilesRequired": 1,
        "receivedFilesCount": 0,
        "fulfillmentStatus": "MISSING",
        "latestValidationStatus": "PENDING_REVIEW"
      }
    ],
    "summary": {
      "totalRequiredItems": 4,
      "completedItems": 0,
      "missingItems": 4,
      "invalidItems": 0,
      "pendingReviewItems": 0,
      "completenessPercent": 0,
      "completenessState": "NOT_STARTED"
    }
  }
}
```

### 37.3 Register Document

**Request**
```http
POST /v1/applications/APP-20260402-000145/documents
Authorization: Bearer <token>
Content-Type: application/json

{
  "checklistItemCode": "SALARY_SLIP",
  "documentType": "SALARY_SLIP",
  "fileName": "salary-slip-mar-2026.pdf",
  "fileReference": "docstore://upl/874334",
  "mimeType": "application/pdf",
  "fileSizeBytes": 245812,
  "receivedDate": "2026-04-02",
  "source": "CUSTOMER_EMAIL",
  "versionNumber": 1,
  "uploadedByUserId": "U-LO-1002"
}
```

**Response**
```json
{
  "meta": {
    "correlationId": "82d762d2-f18f-4fe0-9658-fca161dfd772",
    "timestamp": "2026-04-02T10:19:04Z",
    "version": "1.0"
  },
  "data": {
    "documentSubmissionId": "DOCSUB-000991",
    "applicationId": "APP-20260402-000145",
    "checklistItemCode": "SALARY_SLIP",
    "documentType": "SALARY_SLIP",
    "fileName": "salary-slip-mar-2026.pdf",
    "fileReference": "docstore://upl/874334",
    "mimeType": "application/pdf",
    "fileSizeBytes": 245812,
    "receivedDate": "2026-04-02",
    "source": "CUSTOMER_EMAIL",
    "versionNumber": 1,
    "classificationStatus": "CLASSIFIED",
    "validationStatus": "PENDING_REVIEW",
    "createdAt": "2026-04-02T10:19:04Z"
  }
}
```

### 37.4 Validate Document

**Request**
```http
POST /v1/documents/DOCSUB-000991/validations
Authorization: Bearer <token>
Content-Type: application/json

{
  "validationStatus": "VALID",
  "validatedByUserId": "U-OPS-2011",
  "ruleResults": [
    {
      "ruleCode": "LEGIBILITY",
      "outcome": "PASS",
      "message": "Document is readable"
    },
    {
      "ruleCode": "NAME_MATCH",
      "outcome": "PASS",
      "message": "Applicant name matches application"
    }
  ],
  "remarks": "Salary slip accepted"
}
```

**Response**
```json
{
  "meta": {
    "correlationId": "8e17ddaa-4172-40c3-8415-9bcb00c7cb7f",
    "timestamp": "2026-04-02T10:23:11Z",
    "version": "1.0"
  },
  "data": {
    "validationId": "VAL-000551",
    "documentSubmissionId": "DOCSUB-000991",
    "validationStatus": "VALID",
    "remarks": "Salary slip accepted",
    "validatedByUserId": "U-OPS-2011",
    "validatedAt": "2026-04-02T10:23:11Z"
  }
}
```

### 37.5 Generate Reminder Draft

**Request**
```http
POST /v1/ai/applications/APP-20260402-000145/reminder-drafts
Authorization: Bearer <token>
Content-Type: application/json

{
  "channel": "EMAIL",
  "tone": "FORMAL",
  "language": "en-IN",
  "includeChecklist": true
}
```

**Response**
```json
{
  "meta": {
    "correlationId": "9f0a8754-4ad3-49fb-9d98-5db8c818f5ce",
    "timestamp": "2026-04-02T10:30:22Z",
    "version": "1.0"
  },
  "data": {
    "aiOutputId": "AIO-000145",
    "applicationId": "APP-20260402-000145",
    "outputType": "REMINDER_DRAFT",
    "promptTemplateVersion": "reminder-v3.2",
    "modelName": "gpt-bank-internal",
    "modelVersion": "2026-03",
    "generatedText": "Dear Mr. Rajesh Kumar, this is a reminder to submit the pending documents for your home loan application: Bank Statement and Address Proof. Kindly share them at the earliest to proceed further.",
    "generatedStructuredData": {
      "missingDocuments": [
        "Bank Statement",
        "Address Proof"
      ],
      "channel": "EMAIL",
      "language": "en-IN"
    },
    "status": "GENERATED",
    "generatedAt": "2026-04-02T10:30:22Z",
    "generatedByUserId": "U-RM-1010"
  }
}
```

### 37.6 Readiness Report

**Response**
```json
{
  "meta": {
    "correlationId": "3f9f2b37-a814-4d6b-b2f8-e119f3c5241b",
    "timestamp": "2026-04-04T16:10:10Z",
    "version": "1.0"
  },
  "data": {
    "applicationId": "APP-20260402-000145",
    "status": "VALIDATION_IN_PROGRESS",
    "completenessSummary": {
      "totalRequiredItems": 4,
      "completedItems": 2,
      "missingItems": 2,
      "invalidItems": 0,
      "pendingReviewItems": 0,
      "completenessPercent": 50,
      "completenessState": "PARTIAL"
    },
    "missingDocuments": [
      "Bank Statement",
      "Address Proof"
    ],
    "invalidDocuments": [],
    "readinessDecision": "NOT_READY",
    "latestAiSummary": {
      "aiOutputId": "AIO-000152",
      "applicationId": "APP-20260402-000145",
      "outputType": "READINESS_SUMMARY",
      "promptTemplateVersion": "readiness-v2.1",
      "modelName": "gpt-bank-internal",
      "modelVersion": "2026-03",
      "generatedText": "Application is not yet ready for review because bank statement and address proof are pending.",
      "generatedStructuredData": {
        "readinessDecision": "NOT_READY",
        "riskFlags": [
          "PENDING_REQUIRED_DOCUMENTS"
        ]
      },
      "status": "APPROVED",
      "generatedAt": "2026-04-04T16:08:50Z",
      "generatedByUserId": "U-REV-3001"
    }
  }
}
```

---

## 38. Error Catalog

| Error Code | HTTP Status | Scenario | Notes |
|---|---:|---|---|
| APP-400-001 | 400 | Missing mandatory intake field | Return field-level validation details |
| APP-400-002 | 400 | Invalid loan amount/currency | Enforce positive amount and supported currency |
| APP-404-001 | 404 | Application not found | For unknown `applicationId` |
| CHK-409-001 | 409 | Checklist already derived and refresh not allowed | Use `forceRefresh=true` if authorized |
| DOC-400-001 | 400 | Unsupported file metadata | Invalid mime type, size, or missing reference |
| DOC-404-001 | 404 | Document submission not found | For unknown `documentSubmissionId` |
| DOC-409-001 | 409 | Duplicate version number for checklist item | Prevent overwrite of prior document version |
| VAL-400-001 | 400 | Invalid validation outcome | Non-valid outcomes require remarks |
| VAL-403-001 | 403 | User not authorized to validate | Role-based access control failure |
| WF-409-001 | 409 | Invalid status transition | Attempted transition violates workflow rules |
| AI-409-001 | 409 | AI output already approved/rejected | Approval is single-final per output |
| AI-422-001 | 422 | Prompt guardrail violation | Generated output blocked pending manual handling |
| RPT-400-001 | 400 | Invalid report filter range | Example: fromDate after toDate |
| CLS-409-001 | 409 | Application already closed | Closure is idempotent only for same request |

---

## 39. Status Transition Matrix

| From Status | To Status | Allowed | Conditions |
|---|---|---|---|
| NEW | INTAKE_COMPLETED | Yes | Mandatory intake fields captured |
| INTAKE_COMPLETED | DOCUMENTS_PENDING | Yes | Checklist derived |
| DOCUMENTS_PENDING | VALIDATION_IN_PROGRESS | Yes | At least one document received |
| VALIDATION_IN_PROGRESS | DOCUMENTS_PENDING | Yes | Additional required docs missing or resubmission requested |
| VALIDATION_IN_PROGRESS | READY_FOR_REVIEW | Yes | All mandatory docs received and valid |
| READY_FOR_REVIEW | CLOSED | Yes | Closure reason `READY_FOR_REVIEW` or downstream handoff completed |
| ANY_OPEN_STATUS | ON_HOLD | Yes | Manual hold reason recorded |
| ON_HOLD | DOCUMENTS_PENDING | Yes | Hold removed and follow-up resumed |
| ANY_OPEN_STATUS | CLOSED | Yes | Withdrawal, duplicate, expiry, or rejection reason recorded |
| CLOSED | * | No | Closed applications are terminal within this API |

**Notes**
- `ANY_OPEN_STATUS` means any status except `CLOSED`.
- Direct transition from `NEW` to `READY_FOR_REVIEW` is not permitted.
- System should reject readiness transition if checklist summary has missing, invalid, or pending-review required items.

---

## 40. AI Governance API Notes

- Every AI generation request must persist:
  - application identifier
  - requesting user identifier
  - prompt template version
  - model name/version
  - request parameters
  - generated output text/structured payload
  - review/approval outcome
- AI outputs must be traceable and immutable after approval except by superseding with a new output record.
- Personally identifiable information included in prompts must be minimized to operationally necessary fields.
- The API should support moderation or guardrail failure recording before output is shown to end users.
- Approval endpoint must capture reviewer identity and timestamp for compliance evidence.

---

## 41. Non-Functional API Considerations

| Category | Requirement |
|---|---|
| Performance | Standard read APIs should respond within 2 seconds p95 under normal operating load |
| Performance | AI generation APIs may respond asynchronously in future; current synchronous target is 15 seconds p95 |
| Availability | Internal API target availability 99.5% monthly excluding approved maintenance |
| Idempotency | Intake, document registration, assignment, status transition, AI generation, and closure should support idempotency key headers where feasible |
| Auditability | All write APIs must create auditable records with actor and timestamp |
| Observability | Correlation IDs, structured logs, metrics, and error taxonomies required |
| Security | JWT auth, TLS in transit, RBAC authorization, and data masking in logs mandatory |
| Data Retention | Retain operational and audit records per bank policy and applicable regulation |
| Localization | Reminder drafting should support at least English and Hindi variants |
| Scalability | Design should tolerate branch-scale burst loads during business hours |

---

## 42. Suggested Idempotency Header Behavior

- Header: `Idempotency-Key`
- Applicable endpoints:
  - `POST /applications`
  - `POST /applications/{applicationId}/documents`
  - `POST /applications/{applicationId}/assignments`
  - `POST /applications/{applicationId}/status-transitions`
  - `POST /ai/applications/{applicationId}/reminder-drafts`
  - `POST /ai/applications/{applicationId}/readiness-summaries`
  - `POST /applications/{applicationId}/closure`
- Same key + same normalized request body within retention window should return the original successful response.
- Same key + different request body should return `409 Conflict`.

---

## 43. Traceability Notes for API Layer

| Trace Artifact | Linkage Guidance |
|---|---|
| Requirement IDs | Use `x-requirements` vendor extension in OpenAPI operations |
| User stories | Map in implementation backlog and test case metadata |
| DB entities | Maintain operation-to-table impact matrix in service design |
| AI prompts | Store prompt template version in `ai_output` and return in API |
| Test evidence | Capture request/response examples and correlation IDs in test reports |
| Demo evidence | Reuse Rajesh Kumar scenario payloads for walkthrough consistency |

---

## 44. Appendix A: Minimal Operation-to-Entity Mapping

| API ID | Primary Entities Touched |
|---|---|
| API-01 | application, applicant, loan_request |
| API-02 | application |
| API-03 | application, application_status_history, assignment, task, checklist_item |
| API-04 | application, checklist_item, checklist_rule_version |
| API-05 | checklist_item, document_submission, document_validation |
| API-06 | document_submission |
| API-07 | document_submission, ai_output |
| API-08 | document_validation, document_submission |
| API-09 | task |
| API-10 | assignment |
| API-11 | assignment |
| API-12 | application, application_status_history, task |
| API-13 | application_status_history |
| API-14 | ai_output, checklist_item |
| API-15 | ai_output, checklist_item, document_submission, document_validation |
| API-16 | ai_output, ai_output_review |
| API-17 | application, assignment, checklist_item, document_submission |
| API-18 | application, checklist_item, ai_output |
| API-19 | application, application_closure, application_status_history |

---

## 45. Appendix B: Future Extension Points

- Async generation pattern using `202 Accepted` with polling endpoint for AI workloads.
- Bulk document registration and bulk validation endpoints for operations teams.
- Webhook/event publication for downstream loan origination systems.
- SLA and aging breach endpoints for supervisor dashboards.
- OCR extraction endpoints for structured field capture from uploaded documents.
- Customer communication dispatch integration after AI draft approval.

---## 46. Appendix C: OpenAPI Skeleton

```yaml
openapi: 3.0.3
info:
  title: AI-Assisted Retail Banking Loan Document Validation & Processing Tracker API
  version: 1.0.0
  description: |
    REST API for loan application intake, document tracking, validation, assignments,
    AI-assisted reminder drafting, readiness summaries, and closure.
servers:
  - url: https://api.bank.example.com
    description: Production
  - url: https://sandbox.bank.example.com
    description: Sandbox
tags:
  - name: Applications
  - name: Documents
  - name: Validation
  - name: Tasks
  - name: Assignments
  - name: Status
  - name: AI
  - name: Reporting
  - name: Closure
security:
  - bearerAuth: []
paths:
  /applications:
    post:
      tags: [Applications]
      summary: Create application
      operationId: createApplication
      x-api-id: API-01
      x-requirements: [FR-01, FR-02, FR-04]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateApplicationRequest'
      responses:
        '201':
          description: Created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationDetail'
        '400':
          $ref: '#/components/responses/BadRequest'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/UnprocessableEntity'
    get:
      tags: [Applications]
      summary: List applications
      operationId: listApplications
      x-api-id: API-02
      x-requirements: [FR-06, FR-08]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/Page'
        - $ref: '#/components/parameters/PageSize'
        - $ref: '#/components/parameters/Sort'
        - name: status
          in: query
          schema:
            type: string
        - name: productType
          in: query
          schema:
            type: string
        - name: branchCode
          in: query
          schema:
            type: string
        - name: ownerUserId
          in: query
          schema:
            type: string
        - name: completeness
          in: query
          schema:
            type: string
      responses:
        '200':
          description: Paged result
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationListResponse'
  /applications/{applicationId}:
    get:
      tags: [Applications]
      summary: Get application detail
      operationId: getApplication
      x-api-id: API-03
      x-requirements: [FR-04, FR-06, FR-08]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Application detail
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationDetail'
        '404':
          $ref: '#/components/responses/NotFound'
  /applications/{applicationId}/checklist:
    get:
      tags: [Applications]
      summary: Get checklist status
      operationId: getChecklist
      x-api-id: API-04
      x-requirements: [FR-02, FR-04]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Checklist
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'
  /applications/{applicationId}/documents:
    post:
      tags: [Documents]
      summary: Register document
      operationId: registerDocument
      x-api-id: API-05
      x-requirements: [FR-03, FR-04]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RegisterDocumentRequest'
      responses:
        '201':
          description: Document registered
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentSubmission'
    get:
      tags: [Documents]
      summary: List documents
      operationId: listDocuments
      x-api-id: API-06
      x-requirements: [FR-03, FR-04]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - name: documentType
          in: query
          schema:
            type: string
        - name: latestOnly
          in: query
          schema:
            type: boolean
            default: false
      responses:
        '200':
          description: Documents
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentListResponse'
  /applications/{applicationId}/documents/{documentId}:
    get:
      tags: [Documents]
      summary: Get document detail
      operationId: getDocument
      x-api-id: API-07
      x-requirements: [FR-03, FR-05]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/DocumentId'
      responses:
        '200':
          description: Document detail
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentSubmission'
  /applications/{applicationId}/documents/{documentId}/validations:
    post:
      tags: [Validation]
      summary: Validate document
      operationId: validateDocument
      x-api-id: API-08
      x-requirements: [FR-05]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/DocumentId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/DocumentValidationRequest'
      responses:
        '201':
          description: Validation recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentValidation'
  /applications/{applicationId}/tasks:
    get:
      tags: [Tasks]
      summary: List tasks for application
      operationId: listTasks
      x-api-id: API-09
      x-requirements: [FR-06, FR-07]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Tasks
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TaskListResponse'
  /applications/{applicationId}/assignments:
    post:
      tags: [Assignments]
      summary: Create assignment
      operationId: createAssignment
      x-api-id: API-10
      x-requirements: [FR-07]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateAssignmentRequest'
      responses:
        '201':
          description: Assignment created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Assignment'
  /applications/{applicationId}/assignments/current:
    get:
      tags: [Assignments]
      summary: Get current assignment
      operationId: getCurrentAssignment
      x-api-id: API-11
      x-requirements: [FR-07]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Current assignment
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Assignment'
  /applications/{applicationId}/status-transitions:
    post:
      tags: [Status]
      summary: Transition application status
      operationId: transitionApplicationStatus
      x-api-id: API-12
      x-requirements: [FR-08]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/StatusTransitionRequest'
      responses:
        '201':
          description: Status transition recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationStatusHistory'
  /applications/{applicationId}/status-history:
    get:
      tags: [Status]
      summary: Get status history
      operationId: getStatusHistory
      x-api-id: API-13
      x-requirements: [FR-08]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Status history
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusHistoryResponse'
  /ai/applications/{applicationId}/reminder-drafts:
    post:
      tags: [AI]
      summary: Generate reminder draft
      operationId: generateReminderDraft
      x-api-id: API-14
      x-requirements: [FR-09]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ReminderDraftRequest'
      responses:
        '201':
          description: Reminder draft generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutput'
  /ai/applications/{applicationId}/readiness-summaries:
    post:
      tags: [AI]
      summary: Generate readiness summary
      operationId: generateReadinessSummary
      x-api-id: API-15
      x-requirements: [FR-10]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: false
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ReadinessSummaryRequest'
      responses:
        '201':
          description: Summary generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutput'
  /ai/outputs/{aiOutputId}/reviews:
    post:
      tags: [AI]
      summary: Review AI output
      operationId: reviewAiOutput
      x-api-id: API-16
      x-requirements: [FR-09, FR-10]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/AiOutputId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AiOutputReviewRequest'
      responses:
        '201':
          description: Review recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiOutputReview'
  /reports/applications/readiness:
    get:
      tags: [Reporting]
      summary: Readiness report
      operationId: getReadinessReport
      x-api-id: API-17
      x-requirements: [FR-06, FR-10]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - name: branchCode
          in: query
          schema:
            type: string
        - name: ownerUserId
          in: query
          schema:
            type: string
        - name: status
          in: query
          schema:
            type: string
      responses:
        '200':
          description: Report
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ReadinessReportResponse'
  /reports/applications/pending-documents:
    get:
      tags: [Reporting]
      summary: Pending documents report
      operationId: getPendingDocumentsReport
      x-api-id: API-18
      x-requirements: [FR-04, FR-06]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - name: branchCode
          in: query
          schema:
            type: string
        - name: overdueOnly
          in: query
          schema:
            type: boolean
            default: false
      responses:
        '200':
          description: Report
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/PendingDocumentsReportResponse'
  /applications/{applicationId}/closure:
    post:
      tags: [Closure]
      summary: Close application
      operationId: closeApplication
      x-api-id: API-19
      x-requirements: [FR-11]
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ApplicationClosureRequest'
      responses:
        '201':
          description: Closed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationClosure'
components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
  parameters:
    CorrelationId:
      name: X-Correlation-Id
      in: header
      required: false
      schema:
        type: string
        maxLength: 64
    IdempotencyKey:
      name: Idempotency-Key
      in: header
      required: false
      schema:
        type: string
        maxLength: 128
    ApplicationId:
      name: applicationId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    DocumentId:
      name: documentId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    AiOutputId:
      name: aiOutputId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    Page:
      name: page
      in: query
      schema:
        type: integer
        minimum: 1
        default: 1
    PageSize:
      name: pageSize
      in: query
      schema:
        type: integer
        minimum: 1
        maximum: 100
        default: 20
    Sort:
      name: sort
      in: query
      schema:
        type: string
  responses:
    BadRequest:
      description: Bad request
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    Conflict:
      description: Conflict
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    NotFound:
      description: Not found
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    UnprocessableEntity:
      description: Validation failed
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
  schemas:
    CreateApplicationRequest:
      type: object
      required:
        - applicant
        - loanRequest
        - intake
      properties:
        applicant:
          $ref: '#/components/schemas/Applicant'
        loanRequest:
          $ref: '#/components/schemas/LoanRequest'
        intake:
          type: object
          required: [branchCode, channel, intakeDate]
          properties:
            branchCode:
              type: string
            channel:
              type: string
              enum: [BRANCH, RM, DIGITAL, OTHER]
            intakeDate:
              type: string
              format: date
    Applicant:
      type: object
      required: [fullName, mobileNumber]
      properties:
        customerId:
          type: string
        fullName:
          type: string
        mobileNumber:
          type: string
        email:
          type: string
          format: email
        employmentType:
          type: string
          enum: [SALARIED, SELF_EMPLOYED, OTHER]
    LoanRequest:
      type: object
      required: [productType, amount, currency]
      properties:
        productType:
          type: string
          enum: [HOME_LOAN, PERSONAL_LOAN, AUTO_LOAN, LAP, OTHER]
        amount:
          type: number
          format: double
        currency:
          type: string
          example: INR
        tenureMonths:
          type: integer
    ApplicationSummary:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        applicationRefNo:
          type: string
        applicantName:
          type: string
        productType:
          type: string
        requestedAmount:
          type: number
        currency:
          type: string
        status:
          type: string
        completenessPercent:
          type: integer
        pendingDocumentCount:
          type: integer
        ownerUserId:
          type: string
        branchCode:
          type: string
        createdAt:
          type: string
          format: date-time
    ApplicationListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationSummary'
        page:
          type: integer
        pageSize:
          type: integer
        totalCount:
          type: integer
    ApplicationDetail:
      allOf:
        - $ref: '#/components/schemas/ApplicationSummary'
        - type: object
          properties:
            applicant:
              $ref: '#/components/schemas/Applicant'
            loanRequest:
              $ref: '#/components/schemas/LoanRequest'
            checklist:
              type: array
              items:
                $ref: '#/components/schemas/ChecklistItem'
            currentAssignment:
              $ref: '#/components/schemas/Assignment'
    ChecklistItem:
      type: object
      properties:
        checklistItemId:
          type: string
          format: uuid
        documentType:
          type: string
        required:
          type: boolean
        status:
          type: string
          enum: [MISSING, PARTIAL, RECEIVED, VALID, INVALID, PENDING_REVIEW, WAIVED]
        requiredCount:
          type: integer
        receivedCount:
          type: integer
        latestDueDate:
          type: string
          format: date
        remarks:
          type: string
    ChecklistResponse:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        completenessPercent:
          type: integer
        items:
          type: array
          items:
            $ref: '#/components/schemas/ChecklistItem'
    RegisterDocumentRequest:
      type: object
      required: [documentType, fileName, receivedDate, source]
      properties:
        documentType:
          type: string
        fileName:
          type: string
        fileStorageRef:
          type: string
        mimeType:
          type: string
        fileSizeBytes:
          type: integer
        receivedDate:
          type: string
          format: date
        source:
          type: string
          enum: [CUSTOMER_UPLOAD, EMAIL, BRANCH_SCAN, RM_UPLOAD, OTHER]
        versionNumber:
          type: integer
        relatedChecklistItemId:
          type: string
          format: uuid
    DocumentSubmission:
      type: object
      properties:
        documentId:
          type: string
          format: uuid
        applicationId:
          type: string
          format: uuid
        documentType:
          type: string
        fileName:
          type: string
        versionNumber:
          type: integer
        receivedDate:
          type: string
          format: date
        source:
          type: string
        validationStatus:
          type: string
        createdAt:
          type: string
          format: date-time
    DocumentListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/DocumentSubmission'
    DocumentValidationRequest:
      type: object
      required: [outcome]
      properties:
        outcome:
          type: string
          enum: [VALID, INVALID, PENDING_REVIEW, RESUBMISSION_REQUIRED]
        remarks:
          type: string
        checks:
          type: object
          properties:
            legible:
              type: boolean
            recencyOk:
              type: boolean
            applicantNameMatch:
              type: boolean
            mandatoryFieldsPresent:
              type: boolean
            acceptableFormat:
              type: boolean
    DocumentValidation:
      type: object
      properties:
        validationId:
          type: string
          format: uuid
        documentId:
          type: string
          format: uuid
        outcome:
          type: string
        remarks:
          type: string
        validatedBy:
          type: string
        validatedAt:
          type: string
          format: date-time
    Task:
      type: object
      properties:
        taskId:
          type: string
          format: uuid
        taskType:
          type: string
        status:
          type: string
        dueDate:
          type: string
          format: date
        assignedTo:
          type: string
    TaskListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/Task'
    CreateAssignmentRequest:
      type: object
      required: [ownerUserId, roleCode]
      properties:
        ownerUserId:
          type: string
        roleCode:
          type: string
        reason:
          type: string
    Assignment:
      type: object
      properties:
        assignmentId:
          type: string
          format: uuid
        applicationId:
          type: string
          format: uuid
        ownerUserId:
          type: string
        roleCode:
          type: string
        assignedAt:
          type: string
          format: date-time
        assignedBy:
          type: string
        active:
          type: boolean
    StatusTransitionRequest:
      type: object
      required: [toStatus]
      properties:
        toStatus:
          type: string
          enum: [NEW, IN_PROGRESS, PENDING_CUSTOMER, READY_FOR_REVIEW, CLOSED]
        reasonCode:
          type: string
        remarks:
          type: string
    ApplicationStatusHistory:
      type: object
      properties:
        historyId:
          type: string
          format: uuid
        applicationId:
          type: string
          format: uuid
        fromStatus:
          type: string
        toStatus:
          type: string
        reasonCode:
          type: string
        remarks:
          type: string
        changedBy:
          type: string
        changedAt:
          type: string
          format: date-time
    StatusHistoryResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationStatusHistory'
    ReminderDraftRequest:
      type: object
      properties:
        language:
          type: string
          enum: [EN, HI]
        tone:
          type: string
          enum: [FORMAL, FRIENDLY, URGENT]
        channel:
          type: string
          enum: [SMS, EMAIL, WHATSAPP]
    ReadinessSummaryRequest:
      type: object
      properties:
        includeDocumentDetails:
          type: boolean
          default: true
    AiOutput:
      type: object
      properties:
        aiOutputId:
          type: string
          format: uuid
        applicationId:
          type: string
          format: uuid
        outputType:
          type: string
          enum: [REMINDER_DRAFT, READINESS_SUMMARY]
        modelName:
          type: string
        promptTemplateVersion:
          type: string
        content:
          type: string
        language:
          type: string
        reviewStatus:
          type: string
          enum: [PENDING_REVIEW, APPROVED, REJECTED]
        generatedAt:
          type: string
          format: date-time
    AiOutputReviewRequest:
      type: object
      required: [decision]
      properties:
        decision:
          type: string
          enum: [APPROVED, REJECTED]
        remarks:
          type: string
    AiOutputReview:
      type: object
      properties:
        reviewId:
          type: string
          format: uuid
        aiOutputId:
          type: string
          format: uuid
        decision:
          type: string
        remarks:
          type: string
        reviewedBy:
          type: string
        reviewedAt:
          type: string
          format: date-time
    ReadinessReportResponse:
      type: object
      properties:
        generatedAt:
          type: string
          format: date-time
        items:
          type: array
          items:
            type: object
            properties:
              applicationId:
                type: string
              applicationRefNo:
                type: string
              status:
                type: string
              completenessPercent:
                type: integer
              pendingDocumentCount:
                type: integer
              ownerUserId:
                type: string
    PendingDocumentsReportResponse:
      type: object
      properties:
        generatedAt:
          type: string
          format: date-time
        items:
          type: array
          items:
            type: object
            properties:
              applicationId:
                type: string
              applicationRefNo:
                type: string
              documentType:
                type: string
              checklistStatus:
                type: string
              dueDate:
                type: string
                format: date
              ownerUserId:
                type: string
    ApplicationClosureRequest:
      type: object
      required: [closureReason]
      properties:
        closureReason:
          type: string
          enum: [READY_FOR_REVIEW_HANDOFF, CUSTOMER_WITHDREW, DUPLICATE, CANCELLED, EXPIRED]
        remarks:
          type: string
    ApplicationClosure:
      type: object
      properties:
        closureId:
          type: string
          format: uuid
        applicationId:
          type: string
          format: uuid
        closureReason:
          type: string
        remarks:
          type: string
        closedBy:
          type: string
        closedAt:
          type: string
          format: date-time
    ErrorResponse:
      type: object
      properties:
        errorCode:
          type: string
        message:
          type: string
        correlationId:
          type: string
        details:
          type: array
          items:
            type: object
            properties:
              field:
                type: string
              issue:
                type: string
```

---

## 47. Example Payloads

### 47.1 Create Application Request

```json
{
  "applicant": {
    "customerId": "CUST-998877",
    "fullName": "Rajesh Kumar",
    "mobileNumber": "9876543210",
    "email": "rajesh.kumar@example.com",
    "employmentType": "SALARIED"
  },
  "loanRequest": {
    "productType": "HOME_LOAN",
    "amount": 5000000,
    "currency": "INR",
    "tenureMonths": 240
  },
  "intake": {
    "branchCode": "DEL001",
    "channel": "BRANCH",
    "intakeDate": "2026-07-03"
  }
}
```

### 47.2 Create Application Response

```json
{
  "applicationId": "9d7d6f82-cf47-46be-b8f2-fdfb8209d0d3",
  "applicationRefNo": "HL-DEL001-20260703-000123",
  "applicantName": "Rajesh Kumar",
  "productType": "HOME_LOAN",
  "requestedAmount": 5000000,
  "currency": "INR",
  "status": "NEW",
  "completenessPercent": 40,
  "pendingDocumentCount": 2,
  "ownerUserId": null,
  "branchCode": "DEL001",
  "createdAt": "2026-07-03T10:15:30Z",
  "applicant": {
    "customerId": "CUST-998877",
    "fullName": "Rajesh Kumar",
    "mobileNumber": "9876543210",
    "email": "rajesh.kumar@example.com",
    "employmentType": "SALARIED"
  },
  "loanRequest": {
    "productType": "HOME_LOAN",
    "amount": 5000000,
    "currency": "INR",
    "tenureMonths": 240
  },
  "checklist": [
    {
      "checklistItemId": "4cd7de68-93c5-4a99-8d15-c7b6d332c251",
      "documentType": "KYC",
      "required": true,
      "status": "RECEIVED",
      "requiredCount": 1,
      "receivedCount": 1,
      "latestDueDate": null,
      "remarks": null
    },
    {
      "checklistItemId": "de1a65c2-e6ee-4781-b6d0-bfbf1d41070d",
      "documentType": "SALARY_SLIPS",
      "required": true,
      "status": "RECEIVED",
      "requiredCount": 3,
      "receivedCount": 3,
      "latestDueDate": null,
      "remarks": null
    },
    {
      "checklistItemId": "2c3a26f6-f9dd-401e-b3a3-a12977f4be8e",
      "documentType": "BANK_STATEMENTS",
      "required": true,
      "status": "MISSING",
      "requiredCount": 6,
      "receivedCount": 0,
      "latestDueDate": "2026-07-08",
      "remarks": "Latest 6 months required"
    },
    {
      "checklistItemId": "3b31e1bf-c44c-4680-9269-0de2d62ca71b",
      "documentType": "ADDRESS_PROOF",
      "required": true,
      "status": "MISSING",
      "requiredCount": 1,
      "receivedCount": 0,
      "latestDueDate": "2026-07-08",
      "remarks": "Any accepted proof of current residence"
    }
  ],
  "currentAssignment": null
}
```

### 47.3 Register Document Request

```json
{
  "documentType": "BANK_STATEMENTS",
  "fileName": "rajesh_bank_statement_jan_jun_2026.pdf",
  "fileStorageRef": "s3://loan-docs/2026/07/03/rajesh-bankstmt.pdf",
  "mimeType": "application/pdf",
  "fileSizeBytes": 845231,
  "receivedDate": "2026-07-04",
  "source": "BRANCH_SCAN",
  "versionNumber": 1,
  "relatedChecklistItemId": "2c3a26f6-f9dd-401e-b3a3-a12977f4be8e"
}
```

### 47.4 Validate Document Request

```json
{
  "outcome": "VALID",
  "remarks": "Name matched and statement period complete",
  "checks": {
    "legible": true,
    "recencyOk": true,
    "applicantNameMatch": true,
    "mandatoryFieldsPresent": true,
    "acceptableFormat": true
  }
}
```

### 47.5 Reminder Draft Response

```json
{
  "aiOutputId": "cb2a7f4c-f676-441e-b6ca-85157cfd0532",
  "applicationId": "9d7d6f82-cf47-46be-b8f2-fdfb8209d0d3",
  "outputType": "REMINDER_DRAFT",
  "modelName": "gpt-4.1-mini",
  "promptTemplateVersion": "reminder_v1.2",
  "content": "Dear Mr. Rajesh Kumar, we have received your KYC and salary slips. Kindly share your latest 6 months bank statements and current address proof to progress your home loan application.",
  "language": "EN",
  "reviewStatus": "PENDING_REVIEW",
  "generatedAt": "2026-07-04T09:20:12Z"
}
```

### 47.6 Readiness Summary Response

```json
{
  "aiOutputId": "1ca5185a-0f8b-4626-8dab-37dbb6206440",
  "applicationId": "9d7d6f82-cf47-46be-b8f2-fdfb8209d0d3",
  "outputType": "READINESS_SUMMARY",
  "modelName": "gpt-4.1-mini",
  "promptTemplateVersion": "readiness_v1.0",
  "content": "Application is not yet ready for review. KYC and salary slips are available. Bank statements and address proof remain pending.",
  "language": "EN",
  "reviewStatus": "PENDING_REVIEW",
  "generatedAt": "2026-07-04T09:22:47Z"
}
```

---

## 48. Error Catalog

| Error Code | HTTP Status | When Returned |
|---|---:|---|
| APP-400-001 | 400 | Malformed JSON or invalid request format |
| APP-400-002 | 400 | Missing mandatory header where enforced |
| APP-401-001 | 401 | Missing, expired, or invalid JWT |
| APP-403-001 | 403 | User lacks permission for requested action |
| APP-404-001 | 404 | Application not found |
| APP-404-002 | 404 | Document not found for application |
| APP-404-003 | 404 | AI output not found |
| APP-409-001 | 409 | Idempotency key reused with different payload |
| APP-409-002 | 409 | Invalid state transition |
| APP-409-003 | 409 | Application already closed |
| APP-409-004 | 409 | Active assignment already exists and replacement rule violated |
| APP-422-001 | 422 | Business validation failed for intake fields |
| APP-422-002 | 422 | Document registration metadata invalid |
| APP-422-003 | 422 | Validation remarks required for non-valid outcome |
| APP-422-004 | 422 | Closure reason not allowed from current status |
| APP-429-001 | 429 | Rate limit exceeded |
| APP-500-001 | 500 | Unexpected internal server error |
| APP-503-001 | 503 | AI provider unavailable or timed out |

---

## 49. RBAC Matrix

| Operation | Loan Officer | Operations User | Relationship Manager | Reviewer | Supervisor | Admin |
|---|---|---|---|---|---|---|
| Create application | Y | Y | N | N | N | Y |
| View application | Y | Y | Y | Y | Y | Y |
| Register document | Y | Y | Y | N | Y | Y |
| Validate document | Y | Y | N | Y | Y | Y |
| Create/update assignment | N | Y | N | N | Y | Y |
| Transition status | Y | Y | N | Y | Y | Y |
| Generate reminder draft | Y | N | Y | N | Y | Y |
| Review AI output | Y | N | Y | Y | Y | Y |
| Generate readiness summary | Y | Y | N | Y | Y | Y |
| Close application | Y | Y | N | Y | Y | Y |
| View reports | N | Y | N | Y | Y | Y |

---

## 50. Prompt/AI Metadata Return Requirements

- Every AI generation response should return:
  - `aiOutputId`
  - `outputType`
  - `modelName`
  - `promptTemplateVersion`
  - `generatedAt`
  - `reviewStatus`
- Prompt body need not be returned to clients, but version and model metadata must be persisted.
- AI-generated content must remain editable in UI before external dispatch.
- Human review is required before customer-facing reminder dispatch.
- Readiness summaries may be system-visible without customer dispatch, but review logging is still required.

---

## 51. Rate Limiting Guidance

- Default authenticated rate limit: 120 requests/minute/user.
- AI generation endpoints: 20 requests/minute/user.
- Reporting endpoints: 30 requests/minute/user.
- Return `429 Too Many Requests` with retry guidance header if limit exceeded.
- Branch-service accounts may use separate quotas under administrative policy.

---

## 52. Caching Guidance

- Do not cache authenticated write responses at intermediary proxies.
- Application list and report reads may use short-lived private caching where permitted.
- Checklist and detail endpoints should prefer fresh reads after document registration or validation.
- AI output retrieval, if later added, should be cache-controlled as private and short-lived.

---

## 53. Contract Test Focus Areas

- Intake request with Rajesh Kumar baseline data returns deterministic checklist categories.
- Duplicate create request with same idempotency key returns same `applicationId`.
- Duplicate create request with different payload and same key returns `409`.
- Registering document increments received counts correctly for mapped checklist item.
- Validation with `INVALID` and blank remarks returns `422`.
- Transition to `READY_FOR_REVIEW` fails when required checklist items remain missing or invalid.
- Reminder draft in Hindi returns `language=HI`.
- AI review updates review status audit trail.
- Closure blocks any further status transition or document registration if policy so configured.
- Report filters return only authorized branch-visible records.

---

## 54. Appendix D: Suggested Naming and Enum Conventions

- Status enums: uppercase snake case, e.g., `READY_FOR_REVIEW`
- Error codes: domain-prefixed, e.g., `APP-422-003`
- Resource identifiers: UUIDs for internal IDs, human-readable reference number for application display
- Date/time: ISO 8601, UTC for timestamps
- Currency: ISO 4217 codes, e.g., `INR`
- Language enums for initial scope: `EN`, `HI`
- Role codes should align with enterprise IAM role catalog where available

---

## 55. Appendix E: Definition of Done for API Implementation

- OpenAPI contract published and versioned.
- All 19 APIs implemented or explicitly stubbed with agreed backlog tags.
- AuthN/AuthZ enforced for every endpoint.
- Audit trail generated for every write operation.
- Correlation ID logged and echoed where applicable.
- Validation errors mapped to structured error response.
- Idempotency implemented for designated POST endpoints.
- Contract tests and negative tests automated in CI.
- Example payloads aligned with Rajesh Kumar walkthrough.
- AI metadata persisted and review workflow operational.## 56. Appendix F: OpenAPI 3.0.3 Specification

```yaml
openapi: 3.0.3
info:
  title: AI-Assisted Retail Banking Loan Document Validation & Processing Tracker API
  version: 1.0.0
  description: >
    API contract for intake, checklist tracking, document registration, validation,
    assignment, workflow, AI-assisted reminder drafting, readiness summaries,
    reporting, and closure for retail banking loan document processing.
servers:
  - url: https://api.bank.example.com/loan-doc-tracker/v1
    description: Production
  - url: https://sandbox.bank.example.com/loan-doc-tracker/v1
    description: Sandbox

tags:
  - name: Applications
  - name: Checklist
  - name: Documents
  - name: Validation
  - name: Assignment
  - name: Workflow
  - name: AI
  - name: Reports
  - name: Reference Data
  - name: Audit

security:
  - bearerAuth: []

paths:
  /applications:
    post:
      tags: [Applications]
      summary: Create loan application
      operationId: createApplication
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateApplicationRequest'
            examples:
              rajeshKumar:
                value:
                  applicant:
                    firstName: Rajesh
                    lastName: Kumar
                    dateOfBirth: '1989-02-14'
                    pan: ABCPK1234Q
                    mobile: '9876543210'
                    email: rajesh.kumar@example.com
                    address:
                      line1: 221 MG Road
                      city: Bengaluru
                      state: KA
                      postalCode: '560001'
                      country: IN
                  loan:
                    productType: HOME_LOAN
                    requestedAmount: 5000000
                    currency: INR
                    employmentType: SALARIED
                    branchCode: BLR001
                  intake:
                    intakeChannel: BRANCH
                    intakeDate: '2026-07-03'
                  initialDocuments:
                    - checklistCode: KYC_ID
                      receivedCount: 1
                    - checklistCode: SALARY_SLIP
                      receivedCount: 3
      responses:
        '201':
          description: Application created
          headers:
            X-Correlation-Id:
              $ref: '#/components/headers/CorrelationId'
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationCreateResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/ValidationError'
        '429':
          $ref: '#/components/responses/TooManyRequests'

    get:
      tags: [Applications]
      summary: List applications
      operationId: listApplications
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/Page'
        - $ref: '#/components/parameters/PageSize'
        - name: branchCode
          in: query
          schema:
            type: string
        - name: ownerUserId
          in: query
          schema:
            type: string
            format: uuid
        - name: status
          in: query
          schema:
            $ref: '#/components/schemas/ApplicationStatus'
        - name: productType
          in: query
          schema:
            $ref: '#/components/schemas/LoanProductType'
        - name: completenessState
          in: query
          schema:
            $ref: '#/components/schemas/CompletenessState'
        - name: applicantName
          in: query
          schema:
            type: string
        - name: referenceNumber
          in: query
          schema:
            type: string
        - name: createdFrom
          in: query
          schema:
            type: string
            format: date
        - name: createdTo
          in: query
          schema:
            type: string
            format: date
        - name: sort
          in: query
          schema:
            type: string
            example: createdAt:desc
      responses:
        '200':
          description: Paged application list
          headers:
            X-Correlation-Id:
              $ref: '#/components/headers/CorrelationId'
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationListResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '429':
          $ref: '#/components/responses/TooManyRequests'

  /applications/{applicationId}:
    get:
      tags: [Applications]
      summary: Get application detail
      operationId: getApplication
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Application detail
          headers:
            X-Correlation-Id:
              $ref: '#/components/headers/CorrelationId'
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationDetail'
        '404':
          $ref: '#/components/responses/NotFound'
        '429':
          $ref: '#/components/responses/TooManyRequests'

  /applications/{applicationId}/checklist:
    get:
      tags: [Checklist]
      summary: Get required checklist and completion status
      operationId: getApplicationChecklist
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Checklist status
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/documents:
    post:
      tags: [Documents]
      summary: Register received document
      operationId: registerDocument
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RegisterDocumentRequest'
      responses:
        '201':
          description: Document registered
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentRegistrationResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/ValidationError'
        '429':
          $ref: '#/components/responses/TooManyRequests'

    get:
      tags: [Documents]
      summary: List registered documents for application
      operationId: listDocuments
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - name: checklistCode
          in: query
          schema:
            type: string
        - name: validationStatus
          in: query
          schema:
            $ref: '#/components/schemas/DocumentValidationStatus'
      responses:
        '200':
          description: Document list
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentListResponse'
        '404':
          $ref: '#/components/responses/NotFound'

  /applications/{applicationId}/documents/{documentId}/validation:
    post:
      tags: [Validation]
      summary: Validate a registered document
      operationId: validateDocument
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - $ref: '#/components/parameters/DocumentId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/DocumentValidationRequest'
      responses:
        '200':
          description: Document validation recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentValidationResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '422':
          $ref: '#/components/responses/ValidationError'

  /applications/{applicationId}/assignment:
    put:
      tags: [Assignment]
      summary: Assign or reassign application owner
      operationId: assignApplication
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AssignmentRequest'
      responses:
        '200':
          description: Assignment updated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssignmentResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '422':
          $ref: '#/components/responses/ValidationError'

  /applications/{applicationId}/status-transitions:
    post:
      tags: [Workflow]
      summary: Transition application status
      operationId: transitionApplicationStatus
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/StatusTransitionRequest'
      responses:
        '200':
          description: Status transitioned
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusTransitionResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/ValidationError'

  /applications/{applicationId}/reminders/generate:
    post:
      tags: [AI]
      summary: Generate AI reminder draft for missing or invalid documents
      operationId: generateReminderDraft
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GenerateReminderRequest'
      responses:
        '200':
          description: Reminder draft generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ReminderGenerationResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '422':
          $ref: '#/components/responses/ValidationError'
        '429':
          $ref: '#/components/responses/TooManyRequests'

  /applications/{applicationId}/readiness-summary/generate:
    post:
      tags: [AI]
      summary: Generate AI readiness summary
      operationId: generateReadinessSummary
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      responses:
        '200':
          description: Readiness summary generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ReadinessSummaryResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '429':
          $ref: '#/components/responses/TooManyRequests'

  /ai-outputs/{aiOutputId}/review:
    post:
      tags: [AI]
      summary: Review AI-generated output
      operationId: reviewAiOutput
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/AiOutputId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AiReviewRequest'
      responses:
        '200':
          description: AI output review recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AiReviewResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '422':
          $ref: '#/components/responses/ValidationError'

  /applications/{applicationId}/closure:
    post:
      tags: [Workflow]
      summary: Close application
      operationId: closeApplication
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CloseApplicationRequest'
      responses:
        '200':
          description: Application closed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/CloseApplicationResponse'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/ValidationError'

  /reports/application-summary:
    get:
      tags: [Reports]
      summary: Get aggregated application processing summary
      operationId: getApplicationSummaryReport
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - name: branchCode
          in: query
          schema:
            type: string
        - name: productType
          in: query
          schema:
            $ref: '#/components/schemas/LoanProductType'
        - name: status
          in: query
          schema:
            $ref: '#/components/schemas/ApplicationStatus'
        - name: ownerUserId
          in: query
          schema:
            type: string
            format: uuid
        - name: dateFrom
          in: query
          schema:
            type: string
            format: date
        - name: dateTo
          in: query
          schema:
            type: string
            format: date
      responses:
        '200':
          description: Summary report
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApplicationSummaryReportResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '429':
          $ref: '#/components/responses/TooManyRequests'

  /reports/aging:
    get:
      tags: [Reports]
      summary: Get aging report for in-flight applications
      operationId: getAgingReport
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - name: branchCode
          in: query
          schema:
            type: string
        - name: status
          in: query
          schema:
            $ref: '#/components/schemas/ApplicationStatus'
        - name: minAgeDays
          in: query
          schema:
            type: integer
            minimum: 0
      responses:
        '200':
          description: Aging report
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AgingReportResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '429':
          $ref: '#/components/responses/TooManyRequests'

  /reference-data/checklist-rules:
    get:
      tags: [Reference Data]
      summary: List checklist determination rules
      operationId: listChecklistRules
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - name: productType
          in: query
          schema:
            $ref: '#/components/schemas/LoanProductType'
        - name: employmentType
          in: query
          schema:
            $ref: '#/components/schemas/EmploymentType'
      responses:
        '200':
          description: Checklist rule list
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChecklistRuleListResponse'

  /applications/{applicationId}/audit-events:
    get:
      tags: [Audit]
      summary: Get application audit trail
      operationId: getApplicationAuditEvents
      parameters:
        - $ref: '#/components/parameters/CorrelationId'
        - $ref: '#/components/parameters/ApplicationId'
        - name: eventType
          in: query
          schema:
            type: string
        - name: occurredFrom
          in: query
          schema:
            type: string
            format: date-time
        - name: occurredTo
          in: query
          schema:
            type: string
            format: date-time
      responses:
        '200':
          description: Audit events
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AuditEventListResponse'
        '404':
          $ref: '#/components/responses/NotFound'

components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

  parameters:
    CorrelationId:
      name: X-Correlation-Id
      in: header
      required: false
      schema:
        type: string
        maxLength: 64
    IdempotencyKey:
      name: Idempotency-Key
      in: header
      required: true
      schema:
        type: string
        maxLength: 128
    ApplicationId:
      name: applicationId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    DocumentId:
      name: documentId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    AiOutputId:
      name: aiOutputId
      in: path
      required: true
      schema:
        type: string
        format: uuid
    Page:
      name: page
      in: query
      schema:
        type: integer
        minimum: 1
        default: 1
    PageSize:
      name: pageSize
      in: query
      schema:
        type: integer
        minimum: 1
        maximum: 100
        default: 20

  headers:
    CorrelationId:
      description: Correlation identifier for traceability
      schema:
        type: string

  responses:
    BadRequest:
      description: Bad request
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    ValidationError:
      description: Validation error
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    Conflict:
      description: Conflict
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    NotFound:
      description: Resource not found
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
    TooManyRequests:
      description: Rate limit exceeded
      headers:
        Retry-After:
          schema:
            type: integer
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'

  schemas:
    LoanProductType:
      type: string
      enum: [HOME_LOAN, PERSONAL_LOAN, AUTO_LOAN, LAP]
    EmploymentType:
      type: string
      enum: [SALARIED, SELF_EMPLOYED, PENSIONER]
    ApplicationStatus:
      type: string
      enum:
        - DRAFT
        - INTAKE_COMPLETED
        - DOCUMENTS_PENDING
        - IN_VERIFICATION
        - READY_FOR_REVIEW
        - CLOSED
    CompletenessState:
      type: string
      enum: [COMPLETE, PARTIAL, MISSING, INVALID_PRESENT]
    DocumentValidationStatus:
      type: string
      enum: [PENDING_REVIEW, VALID, INVALID, RESUBMISSION_REQUIRED]
    ClosureReason:
      type: string
      enum: [WITHDRAWN_BY_CUSTOMER, DUPLICATE_APPLICATION, STALE_NO_RESPONSE, REJECTED_PRE_SCREEN, OTHER]
    ReminderChannel:
      type: string
      enum: [SMS, EMAIL, WHATSAPP]
    LanguageCode:
      type: string
      enum: [EN, HI]
    AiReviewStatus:
      type: string
      enum: [PENDING_REVIEW, APPROVED, REJECTED, EDITED_APPROVED]

    Applicant:
      type: object
      required: [firstName, lastName, mobile]
      properties:
        firstName:
          type: string
          maxLength: 100
        lastName:
          type: string
          maxLength: 100
        dateOfBirth:
          type: string
          format: date
        pan:
          type: string
          pattern: '^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
        mobile:
          type: string
          pattern: '^[0-9]{10}$'
        email:
          type: string
          format: email
        address:
          $ref: '#/components/schemas/Address'

    Address:
      type: object
      properties:
        line1:
          type: string
          maxLength: 200
        line2:
          type: string
          maxLength: 200
        city:
          type: string
          maxLength: 100
        state:
          type: string
          maxLength: 50
        postalCode:
          type: string
          maxLength: 12
        country:
          type: string
          maxLength: 2

    LoanRequest:
      type: object
      required: [productType, requestedAmount, currency, employmentType, branchCode]
      properties:
        productType:
          $ref: '#/components/schemas/LoanProductType'
        requestedAmount:
          type: number
          format: double
          minimum: 1
        currency:
          type: string
          example: INR
        employmentType:
          $ref: '#/components/schemas/EmploymentType'
        branchCode:
          type: string
          maxLength: 20

    IntakeInfo:
      type: object
      required: [intakeChannel, intakeDate]
      properties:
        intakeChannel:
          type: string
          enum: [BRANCH, CALL_CENTER, RM_ASSISTED, WEB]
        intakeDate:
          type: string
          format: date

    InitialDocumentHint:
      type: object
      required: [checklistCode, receivedCount]
      properties:
        checklistCode:
          type: string
        receivedCount:
          type: integer
          minimum: 0

    CreateApplicationRequest:
      type: object
      required: [applicant, loan, intake]
      properties:
        applicant:
          $ref: '#/components/schemas/Applicant'
        loan:
          $ref: '#/components/schemas/LoanRequest'
        intake:
          $ref: '#/components/schemas/IntakeInfo'
        initialDocuments:
          type: array
          items:
            $ref: '#/components/schemas/InitialDocumentHint'

    ApplicationCreateResponse:
      type: object
      required:
        - applicationId
        - referenceNumber
        - status
        - checklist
        - completenessPercent
      properties:
        applicationId:
          type: string
          format: uuid
        referenceNumber:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessPercent:
          type: integer
          minimum: 0
          maximum: 100
        checklist:
          type: array
          items:
            $ref: '#/components/schemas/ChecklistItem'
        createdAt:
          type: string
          format: date-time

    ChecklistItem:
      type: object
      required:
        - checklistCode
        - checklistName
        - required
        - expectedCount
        - receivedCount
        - state
      properties:
        checklistCode:
          type: string
        checklistName:
          type: string
        category:
          type: string
        required:
          type: boolean
        expectedCount:
          type: integer
        receivedCount:
          type: integer
        validCount:
          type: integer
        invalidCount:
          type: integer
        pendingReviewCount:
          type: integer
        state:
          type: string
          enum: [MISSING, PARTIAL, RECEIVED_PENDING_VALIDATION, VALID_COMPLETE, INVALID_PRESENT]
        remarks:
          type: string

    ApplicationSummary:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        referenceNumber:
          type: string
        applicantName:
          type: string
        productType:
          $ref: '#/components/schemas/LoanProductType'
        branchCode:
          type: string
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessPercent:
          type: integer
        ownerUserId:
          type: string
          format: uuid
        ownerName:
          type: string
        createdAt:
          type: string
          format: date-time
        ageDays:
          type: integer

    ApplicationListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/ApplicationSummary'
        page:
          type: integer
        pageSize:
          type: integer
        totalRecords:
          type: integer
        totalPages:
          type: integer

    ApplicationDetail:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        referenceNumber:
          type: string
        applicant:
          $ref: '#/components/schemas/Applicant'
        loan:
          $ref: '#/components/schemas/LoanRequest'
        intake:
          $ref: '#/components/schemas/IntakeInfo'
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        completenessPercent:
          type: integer
        owner:
          $ref: '#/components/schemas/OwnerSummary'
        checklist:
          type: array
          items:
            $ref: '#/components/schemas/ChecklistItem'
        closure:
          $ref: '#/components/schemas/ClosureInfo'
        createdAt:
          type: string
          format: date-time
        updatedAt:
          type: string
          format: date-time

    OwnerSummary:
      type: object
      properties:
        userId:
          type: string
          format: uuid
        userName:
          type: string
        roleCode:
          type: string

    ClosureInfo:
      type: object
      nullable: true
      properties:
        closedAt:
          type: string
          format: date-time
        closedBy:
          type: string
          format: uuid
        reason:
          $ref: '#/components/schemas/ClosureReason'
        remarks:
          type: string

    ChecklistResponse:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        referenceNumber:
          type: string
        completenessPercent:
          type: integer
        items:
          type: array
          items:
            $ref: '#/components/schemas/ChecklistItem'

    RegisterDocumentRequest:
      type: object
      required:
        - checklistCode
        - documentType
        - fileName
        - fileStorageId
        - mimeType
        - receivedDate
        - source
        - version
      properties:
        checklistCode:
          type: string
        documentType:
          type: string
        fileName:
          type: string
        fileStorageId:
          type: string
        mimeType:
          type: string
        fileSizeBytes:
          type: integer
          minimum: 1
        receivedDate:
          type: string
          format: date
        source:
          type: string
          enum: [CUSTOMER_UPLOAD, BRANCH_SCAN, EMAIL_RECEIVED, RM_COLLECTED]
        version:
          type: integer
          minimum: 1
        documentDate:
          type: string
          format: date
        remarks:
          type: string
          maxLength: 1000

    DocumentRegistrationResponse:
      type: object
      properties:
        documentId:
          type: string
          format: uuid
        applicationId:
          type: string
          format: uuid
        checklistCode:
          type: string
        version:
          type: integer
        validationStatus:
          $ref: '#/components/schemas/DocumentValidationStatus'
        checklistState:
          type: string
        registeredAt:
          type: string
          format: date-time

    DocumentRecord:
      type: object
      properties:
        documentId:
          type: string
          format: uuid
        checklistCode:
          type: string
        documentType:
          type: string
        fileName:
          type: string
        fileStorageId:
          type: string
        mimeType:
          type: string
        fileSizeBytes:
          type: integer
        source:
          type: string
        version:
          type: integer
        receivedDate:
          type: string
          format: date
        validationStatus:
          $ref: '#/components/schemas/DocumentValidationStatus'
        validationRemarks:
          type: string
        validatedAt:
          type: string
          format: date-time
        uploadedBy:
          type: string
          format: uuid

    DocumentListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/DocumentRecord'

    DocumentValidationRequest:
      type: object
      required: [validationStatus]
      properties:
        validationStatus:
          $ref: '#/components/schemas/DocumentValidationStatus'
        remarks:
          type: string
          maxLength: 1000
        ruleResults:
          type: array
          items:
            $ref: '#/components/schemas/ValidationRuleResult'

    ValidationRuleResult:
      type: object
      properties:
        ruleCode:
          type: string
        ruleName:
          type: string
        outcome:
          type: string
          enum: [PASS, FAIL, NOT_APPLICABLE]
        remarks:
          type: string

    DocumentValidationResponse:
      type: object
      properties:
        documentId:
          type: string
          format: uuid
        validationStatus:
          $ref: '#/components/schemas/DocumentValidationStatus'
        remarks:
          type: string
        validatedBy:
          type: string
          format: uuid
        validatedAt:
          type: string
          format: date-time

    AssignmentRequest:
      type: object
      required: [ownerUserId]
      properties:
        ownerUserId:
          type: string
          format: uuid
        assignmentRemarks:
          type: string
          maxLength: 500

    AssignmentResponse:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        owner:
          $ref: '#/components/schemas/OwnerSummary'
        assignedAt:
          type: string
          format: date-time
        assignedBy:
          type: string
          format: uuid

    StatusTransitionRequest:
      type: object
      required: [targetStatus]
      properties:
        targetStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        remarks:
          type: string
          maxLength: 1000

    StatusTransitionResponse:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        previousStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        currentStatus:
          $ref: '#/components/schemas/ApplicationStatus'
        transitionedAt:
          type: string
          format: date-time
        transitionedBy:
          type: string
          format: uuid

    GenerateReminderRequest:
      type: object
      required: [channel, language]
      properties:
        channel:
          $ref: '#/components/schemas/ReminderChannel'
        language:
          $ref: '#/components/schemas/LanguageCode'
        tone:
          type: string
          enum: [PROFESSIONAL, FRIENDLY, URGENT]
        includeInvalidReasons:
          type: boolean
          default: true

    AiMetadata:
      type: object
      required:
        - aiOutputId
        - outputType
        - modelName
        - promptTemplateVersion
        - generatedAt
        - reviewStatus
      properties:
        aiOutputId:
          type: string
          format: uuid
        outputType:
          type: string
          enum: [REMINDER_DRAFT, READINESS_SUMMARY]
        modelName:
          type: string
        promptTemplateVersion:
          type: string
        generatedAt:
          type: string
          format: date-time
        reviewStatus:
          $ref: '#/components/schemas/AiReviewStatus'

    ReminderGenerationResponse:
      allOf:
        - $ref: '#/components/schemas/AiMetadata'
        - type: object
          properties:
            applicationId:
              type: string
              format: uuid
            channel:
              $ref: '#/components/schemas/ReminderChannel'
            language:
              $ref: '#/components/schemas/LanguageCode'
            subject:
              type: string
            body:
              type: string
            editable:
              type: boolean
              example: true

    ReadinessSummaryResponse:
      allOf:
        - $ref: '#/components/schemas/AiMetadata'
        - type: object
          properties:
            applicationId:
              type: string
              format: uuid
            summaryText:
              type: string
            readinessDecision:
              type: string
              enum: [READY, NOT_READY, NEEDS_REVIEW]
            blockers:
              type: array
              items:
                type: string

    AiReviewRequest:
      type: object
      required: [reviewStatus]
      properties:
        reviewStatus:
          $ref: '#/components/schemas/AiReviewStatus'
        editedContent:
          type: string
        reviewRemarks:
          type: string
          maxLength: 1000

    AiReviewResponse:
      type: object
      properties:
        aiOutputId:
          type: string
          format: uuid
        reviewStatus:
          $ref: '#/components/schemas/AiReviewStatus'
        reviewedBy:
          type: string
          format: uuid
        reviewedAt:
          type: string
          format: date-time

    CloseApplicationRequest:
      type: object
      required: [reason]
      properties:
        reason:
          $ref: '#/components/schemas/ClosureReason'
        remarks:
          type: string
          maxLength: 1000

    CloseApplicationResponse:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        closedAt:
          type: string
          format: date-time
        closedBy:
          type: string
          format: uuid
        reason:
          $ref: '#/components/schemas/ClosureReason'

    ApplicationSummaryReportResponse:
      type: object
      properties:
        generatedAt:
          type: string
          format: date-time
        filtersApplied:
          type: object
          additionalProperties: true
        totals:
          type: object
          properties:
            totalApplications:
              type: integer
            byStatus:
              type: object
              additionalProperties:
                type: integer
            readyForReviewCount:
              type: integer
            closedCount:
              type: integer
            avgCompletenessPercent:
              type: number
              format: double

    AgingReportRow:
      type: object
      properties:
        applicationId:
          type: string
          format: uuid
        referenceNumber:
          type: string
        branchCode:
          type: string
        ownerUserId:
          type: string
          format: uuid
        status:
          $ref: '#/components/schemas/ApplicationStatus'
        ageDays:
          type: integer
        missingChecklistCount:
          type: integer
        invalidChecklistCount:
          type: integer

    AgingReportResponse:
      type: object
      properties:
        generatedAt:
          type: string
          format: date-time
        items:
          type: array
          items:
            $ref: '#/components/schemas/AgingReportRow'

    ChecklistRule:
      type: object
      properties:
        ruleId:
          type: string
          format: uuid
        productType:
          $ref: '#/components/schemas/LoanProductType'
        employmentType:
          $ref: '#/components/schemas/EmploymentType'
        checklistCode:
          type: string
        checklistName:
          type: string
        required:
          type: boolean
        expectedCount:
          type: integer

    ChecklistRuleListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/ChecklistRule'

    AuditEvent:
      type: object
      properties:
        auditEventId:
          type: string
          format: uuid
        applicationId:
          type: string
          format: uuid
        eventType:
          type: string
        eventAction:
          type: string
        actorUserId:
          type: string
          format: uuid
        actorRoleCode:
          type: string
        occurredAt:
          type: string
          format: date-time
        correlationId:
          type: string
        entityType:
          type: string
        entityId:
          type: string
        beforeJson:
          type: object
          nullable: true
          additionalProperties: true
        afterJson:
          type: object
          nullable: true
          additionalProperties: true

    AuditEventListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/AuditEvent'

    ErrorDetail:
      type: object
      properties:
        field:
          type: string
        issue:
          type: string
        message:
          type: string

    ErrorResponse:
      type: object
      required: [code, message, timestamp]
      properties:
        code:
          type: string
        message:
          type: string
        details:
          type: array
          items:
            $ref: '#/components/schemas/ErrorDetail'
        correlationId:
          type: string
        timestamp:
          type: string
          format: date-time
```

---

## 57. Endpoint Inventory and Requirement Traceability

| API # | Method | Path | Purpose | Primary Requirements Covered |
|---|---|---|---|---|
| 1 | POST | `/applications` | Create loan application and derive checklist | FR-1, FR-2, FR-4 |
| 2 | GET | `/applications` | List and filter applications / triage queue | FR-6, FR-9 |
| 3 | GET | `/applications/{applicationId}` | Retrieve full application detail | FR-1, FR-4, FR-9 |
| 4 | GET | `/applications/{applicationId}/checklist` | Retrieve checklist completion state | FR-2, FR-4 |
| 5 | POST | `/applications/{applicationId}/documents` | Register received document metadata | FR-3, FR-4 |
| 6 | GET | `/applications/{applicationId}/documents` | List registered documents and versions | FR-3, FR-4 |
| 7 | POST | `/applications/{applicationId}/documents/{documentId}/validation` | Record validation outcome | FR-5 |
| 8 | PUT | `/applications/{applicationId}/assignment` | Assign or reassign owner | FR-7 |
| 9 | POST | `/applications/{applicationId}/status-transitions` | Move application through lifecycle | FR-8 |
| 10 | POST | `/applications/{applicationId}/reminders/generate` | Generate AI reminder draft | FR-10 |
| 11 | POST | `/applications/{applicationId}/readiness-summary/generate` | Generate AI readiness summary | FR-11 |
| 12 | POST | `/ai-outputs/{aiOutputId}/review` | Capture human review of AI output | FR-10, FR-11, FR-13 |
| 13 | POST | `/applications/{applicationId}/closure` | Close application | FR-12 |
| 14 | GET | `/reports/application-summary` | Aggregated operational reporting | FR-9 |
| 15 | GET | `/reports/aging` | Aging and exception report | FR-6, FR-9 |
| 16 | GET | `/reference-data/checklist-rules` | Expose checklist rule reference | FR-2 |
| 17 | GET | `/applications/{applicationId}/audit-events` | Retrieve audit trail | FR-13 |
| 18 | GET | `/applications` with status/action filters | Triage action views via query params | FR-6, FR-9 |
| 19 | GET | `/applications/{applicationId}` with embedded AI/closure/checklist context | Consolidated processing view | FR-4, FR-8, FR-12 |

---

## 58. Example Error Catalog

| HTTP | Code | Scenario | Message |
|---|---|---|---|
| 400 | APP-400-001 | Malformed JSON or unsupported field type | Request payload is invalid. |
| 401 | APP-401-001 | Missing or invalid bearer token | Authentication is required. |
| 403 | APP-403-001 | User lacks role permission for endpoint | You are not authorized to perform this action. |
| 404 | APP-404-001 | Application not found | Application not found. |
| 404 | APP-404-002 | Document not found for application | Document not found. |
| 404 | APP-404-003 | AI output not found | AI output not found. |
| 409 | APP-409-001 | Idempotency key reused with different payload | Idempotency key conflict. |
| 409 | APP-409-002 | Invalid status transition | Target status is not allowed from current status. |
| 409 | APP-409-003 | Operation attempted on closed application | Application is already closed. |
| 422 | APP-422-001 | Mandatory field missing | One or more required fields are missing. |
| 422 | APP-422-002 | PAN format invalid | PAN format is invalid. |
| 422 | APP-422-003 | Remarks required for non-valid validation outcome | Remarks are required for this validation status. |
| 422 | APP-422-004 | Ready-for-review blocked by incomplete checklist | Application cannot be marked ready for review. |
| 422 | APP-422-005 | AI review edited content required for EDITED_APPROVED | Edited content must be provided. |
| 429 | APP-429-001 | Rate limit exceeded | Too many requests. Please retry later. |

---

## 59. Example Successful Payloads

### 59.1 Create Application Response Example

```json
{
  "applicationId": "4a39bb4f-f630-4d8d-a91c-1f8f4d4f8748",
  "referenceNumber": "HL-BLR001-20260703-000145",
  "status": "DOCUMENTS_PENDING",
  "completenessPercent": 40,
  "checklist": [
    {
      "checklistCode": "KYC_ID",
      "checklistName": "Identity Proof",
      "category": "KYC",
      "required": true,
      "expectedCount": 1,
      "receivedCount": 1,
      "validCount": 0,
      "invalidCount": 0,
      "pendingReviewCount": 1,
      "state": "RECEIVED_PENDING_VALIDATION"
    },
    {
      "checklistCode": "SALARY_SLIP",
      "checklistName": "Last 3 Salary Slips",
      "category": "INCOME",
      "required": true,
      "expectedCount": 3,
      "receivedCount": 3,
      "validCount": 0,
      "invalidCount": 0,
      "pendingReviewCount": 3,
      "state": "RECEIVED_PENDING_VALIDATION"
    },
    {
      "checklistCode": "BANK_STATEMENT",
      "checklistName": "Last 6 Months Bank Statements",
      "category": "BANKING",
      "required": true,
      "expectedCount": 6,
      "receivedCount": 0,
      "validCount": 0,
      "invalidCount": 0,
      "pendingReviewCount": 0,
      "state": "MISSING"
    },
    {
      "checklistCode": "ADDRESS_PROOF",
      "checklistName": "Current Address Proof",
      "category": "KYC",
      "required": true,
      "expectedCount": 1,
      "receivedCount": 0,
      "validCount": 0,
      "invalidCount": 0,
      "pendingReviewCount": 0,
      "state": "MISSING"
    }
  ],
  "createdAt": "2026-07-03T10:15:12Z"
}
```

### 59.2 Register Document Response Example

```json
{
  "documentId": "f6d547fa-4cb0-45af-b383-46cb5f98df35",
  "applicationId": "4a39bb4f-f630-4d8d-a91c-1f8f4d4f8748",
  "checklistCode": "BANK_STATEMENT",
  "version": 1,
  "validationStatus": "PENDING_REVIEW",
  "checklistState": "PARTIAL",
  "registeredAt": "2026-07-03T11:00:00Z"
}
```

### 59.3 Validate Document Response Example

```json
{
  "documentId": "f6d547fa-4cb0-45af-b383-46cb5f98df35",
  "validationStatus": "INVALID",
  "remarks": "Statement pages 2 and 3 are unreadable; please resubmit clearer copy.",
  "validatedBy": "6f29fa34-c1e0-4c51-992f-8f59ab8d2813",
  "validatedAt": "2026-07-03T11:15:20Z"
}
```

### 59.4 Reminder Generation Response Example

```json
{
  "aiOutputId": "b74f5183-29ff-463d-9ffc-e9d8f93581a5",
  "outputType": "REMINDER_DRAFT",
  "modelName": "gpt-4.1",
  "promptTemplateVersion": "reminder-v3.2",
  "generatedAt": "2026-07-03T11:30:05Z",
  "reviewStatus": "PENDING_REVIEW",
  "applicationId": "4a39bb4f-f630-4d8d-a91c-1f8f4d4f8748",
  "channel": "EMAIL",
  "language": "HI",
  "subject": "होम लोन आवेदन हेतु लंबित दस्तावेज़",
  "body": "प्रिय श्री राजेश कुमार, आपके होम लोन आवेदन को आगे बढ़ाने के लिए कृपया बैंक स्टेटमेंट और पता प्रमाण दस्तावेज़ साझा करें। धन्यवाद।",
  "editable": true
}
```

### 59.5 Readiness Summary Example

```json
{
  "aiOutputId": "e02cc971-8be4-4e56-a00a-c7378ce82f16",
  "outputType": "READINESS_SUMMARY",
  "modelName": "gpt-4.1",
  "promptTemplateVersion": "readiness-v2.1",
  "generatedAt": "2026-07-03T12:10:00Z",
  "reviewStatus": "PENDING_REVIEW",
  "applicationId": "4a39bb4f-f630-4d8d-a91c-1f8f4d4f8748",
  "summaryText": "KYC and salary slips are received. Bank statements and address proof remain pending, so the file is not yet ready for review.",
  "readinessDecision": "NOT_READY",
  "blockers": [
    "Missing bank statements",
    "Missing address proof"
  ]
}
```

---

## 60. Validation Rules by Endpoint

### 60.1 POST `/applications`

- `applicant.firstName`, `applicant.lastName`, `applicant.mobile`, `loan.productType`, `loan.requestedAmount`, `loan.currency`, `loan.employmentType`, `loan.branchCode`, `intake.intakeChannel`, and `intake.intakeDate` are mandatory.
- `loan.requestedAmount` must be greater than zero.
- `applicant.pan`, if supplied, must match PAN format.
- `initialDocuments.receivedCount` cannot be negative.
- Unknown `checklistCode` in `initialDocuments` should return `422` unless configuration allows soft mapping.

### 60.2 POST `/applications/{applicationId}/documents`

- `version` must be greater than or equal to 1.
- `receivedDate` cannot be in the future.
- `fileSizeBytes`, if supplied, must be positive.
- `mimeType` must be one of the allowed enterprise-safe types.
- Registration is blocked when application is `CLOSED`.
- If `checklistCode` is not applicable for the application, return `422`.

### 60.3 POST `/applications/{applicationId}/documents/{documentId}/validation`

- `validationStatus` is mandatory.
- `remarks` is mandatory when `validationStatus` is `INVALID` or `RESUBMISSION_REQUIRED`.
- Validation against a non-existent or non-associated document returns `404`.
- Validation is blocked for closed applications unless administrative override policy exists.

### 60.4 PUT `/applications/{applicationId}/assignment`

- `ownerUserId` must resolve to an active, assignable user.
- Assignment may be restricted to same branch or permitted supervisory branch span based on policy.
- Closed applications cannot be reassigned.

### 60.5 POST `/applications/{applicationId}/status-transitions`

- `targetStatus` must be a valid next state from current state.
- Transition to `READY_FOR_REVIEW` requires:
  - all required checklist items present,
  - no required checklist item in `MISSING`,
  - no required checklist item with unresolved invalid/resubmission state,
  - optional policy: minimum one owner assigned.
- No transitions allowed after `CLOSED`.

### 60.6 POST `/applications/{applicationId}/reminders/generate`

- `channel` and `language` are mandatory.
- Draft generation should include only unresolved checklist gaps and invalid/re-submission items.
- Reminder generation may be blocked for `CLOSED` applications.

### 60.7 POST `/ai-outputs/{aiOutputId}/review`

- `reviewStatus` is mandatory.
- If `reviewStatus = EDITED_APPROVED`, `editedContent` is mandatory.
- Review operation must record reviewer identity, timestamp, and final dispatched/approved content version.

### 60.8 POST `/applications/{applicationId}/closure`

- `reason` is mandatory.
- Application can be closed from any non-closed state if caller is authorized by policy.
- Closure should stamp actor, timestamp, and reason, and should lock future mutable operations.

---

## 61. State Transition Matrix

| Current Status | Target Status | Allowed | Notes |
|---|---|---:|---|
| DRAFT | INTAKE_COMPLETED | Y | Intake minimum fields complete |
| DRAFT | DOCUMENTS_PENDING | Y | If checklist derived immediately at create |
| DRAFT | READY_FOR_REVIEW | N | Checklist and validations incomplete |
| INTAKE_COMPLETED | DOCUMENTS_PENDING | Y | Normal post-intake state |
| INTAKE_COMPLETED | IN_VERIFICATION | Y | If documents already registered |
| DOCUMENTS_PENDING | IN_VERIFICATION | Y | Triggered when documents under validation |
| DOCUMENTS_PENDING | READY_FOR_REVIEW | N | Cannot skip validation requirements |
| IN_VERIFICATION | DOCUMENTS_PENDING | Y | If resubmission or missing items discovered |
| IN_VERIFICATION | READY_FOR_REVIEW | Y | All required items valid and complete |
| READY_FOR_REVIEW | IN_VERIFICATION | Y | Reviewer requests corrections |
| READY_FOR_REVIEW | CLOSED | Y | Administrative or business closure |
| DOCUMENTS_PENDING | CLOSED | Y | Customer withdrew / stale case |
| IN_VERIFICATION | CLOSED | Y | Closure allowed by policy |
| CLOSED | any non-CLOSED | N | Terminal state |

---

## 62. Non-Functional API Acceptance Criteria

| Area | Acceptance Criterion |
|---|---|
| Availability | Target 99.5% monthly availability for internal users excluding planned maintenance |
| Performance | P95 read endpoints under 800 ms under expected load; write endpoints under 1200 ms excluding file upload backend latency |
| AI Latency | P95 AI generation initiation response under 8 seconds for synchronous MVP flow |
| Security | All endpoints require authenticated identity except none are public in MVP |
| Auditability | Every write endpoint emits auditable event with actor, timestamp, entity, and before/after context where applicable |
| Observability | Correlation ID propagated through API gateway, service logs, and downstream integrations |
| Reliability | Idempotent POST behavior for designated endpoints verified in automated tests |
| Data Integrity | Foreign keys, unique constraints, and application-status guards enforced server-side |
| Privacy | PII masked in logs and report exports per bank policy |
| Localization | Reminder content supports at least English and Hindi |

---

## 63. Postman / QA Collection Suggested Variables

| Variable | Example |
|---|---|
| `baseUrl` | `https://sandbox.bank.example.com/loan-doc-tracker/v1` |
| `bearerToken` | `<jwt-token>` |
| `correlationId` | `corr-rajesh-001` |
| `idempotencyKeyCreate` | `idem-create-rajesh-001` |
| `idempotencyKeyDoc1` | `idem-doc-bankstmt-001` |
| `applicationId` | `4a39bb4f-f630-4d8d-a91c-1f8f4d4f8748` |
| `documentId` | `f6d547fa-4cb0-45af-b383-46cb5f98df35` |
| `aiOutputId` | `b74f5183-29ff-463d-9ffc-e9d8f93581a5` |

---

## 64. Minimal Sequence Notes for Integrators

1. Create application via `POST /applications`.
2. Retrieve derived checklist via create response or `GET /applications/{applicationId}/checklist`.
3. Register incoming documents via `POST /applications/{applicationId}/documents`.
4. Validate each received document via `POST /applications/{applicationId}/documents/{documentId}/validation`.
5. Assign owner using `PUT /applications/{applicationId}/assignment`.
6. Transition workflow using `POST /applications/{applicationId}/status-transitions`.
7. Generate reminder draft for unresolved gaps using `POST /applications/{applicationId}/reminders/generate`.
8. Review AI reminder using `POST /ai-outputs/{aiOutputId}/review` before customer dispatch.
9. Generate readiness summary using `POST /applications/{applicationId}/readiness-summary/generate`.
10. Close application when applicable using `POST /applications/{applicationId}/closure`.

---

## 65. Open Questions / Backlog Flags

- Whether file binary upload is handled by this service directly or by pre-signed object storage URL flow.
- Whether readiness summary generation should be synchronous or converted to async job for larger future payloads.
- Whether reminder dispatch itself should be added as a separate API after human approval.
- Whether branch hierarchies and cross-branch reassignment need dedicated reference-data APIs.
- Whether document OCR extraction and field-level validation APIs are in MVP or later phase.
- Whether closure should permit privileged reopening in exceptional operations flow.
- Whether checklist expected counts for statements/slips are represented as items or period-based completeness logic.