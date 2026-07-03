# Wireframes / Screen Designs  
**AI-Assisted Retail Banking Loan Document Validation & Processing Tracker**

This screen specification aligns to the prior artifacts: intake, checklist derivation, missing-document tracking, assignment, status workflow, reminders, AI summary, reporting, closure, RBAC, and auditability.

---

# 1. Intake View

## Purpose
Used primarily by **Loan Officers** to create a new retail loan application, derive the required document checklist, register received documents, and immediately see missing items.

## Role Access
- **Loan Officer:** Create/edit before submission to triage, upload documents
- **Operations User:** View, limited edit depending on permissions
- **Relationship Manager:** View assigned applications only
- **Reviewer:** Read-only until review phase
- **Unauthorized roles:** No create access

## ASCII Wireframe Layout

```text
+------------------------------------------------------------------------------------------------------------------+
| Loan Document Tracker                                                                 [User: Asha / Loan Officer] |
| Home > Applications > Create New Application                                                                   |
+------------------------------------------------------------------------------------------------------------------+

+------------------------------------------- Application Intake ---------------------------------------------------+
| Application Ref No: [AUTO-GENERATED AFTER SAVE]         Status: [Draft]        Intake Date: [03-07-2026 v]     |
| Branch: [Mumbai Main Branch          v]                 Loan Product: [Home Loan                  v]            |
| Requested Amount (₹): [5000000           ]              Currency: [INR v]                                      |
| Employment Type: [Salaried            v]                Applicant Profile: [Individual           v]             |
+------------------------------------------------------------------------------------------------------------------+

+--------------------------------------------- Applicant Details --------------------------------------------------+
| Full Name *               [Rajesh Kumar                                   ]                                     |
| Mobile Number *           [9876543210                                     ]                                     |
| Email Address             [rajesh.kumar@email.com                         ]                                     |
| Customer ID / CIF         [CIF102938                                      ]                                     |
| DOB                       [12-08-1988 v]                                                                        |
| Address Line 1 *          [Flat 12, Green Residency                       ]                                     |
| Address Line 2            [Andheri East                                   ]                                     |
| City *                    [Mumbai                    ]  State * [Maharashtra         ]  Postal Code * [400069] |
+------------------------------------------------------------------------------------------------------------------+

+--------------------------------------- Initial Documents Received ----------------------------------------------+
| [Upload Files] [Register Without File]                                                                          |
|                                                                                                                  |
| Received Docs Table                                                                                              |
| +----+------------------+------------------------+------------+-----------+------------------+----------------+ |
| |Sel | Document Type    | File Name              | Source     | Recv Date  | Validation Stat  | Version        | |
| +----+------------------+------------------------+------------+-----------+------------------+----------------+ |
| |[ ] | KYC              | Aadhaar_Rajesh.pdf     | Branch Scan| 03-07-2026| Pending Review    | v1             | |
| |[ ] | Salary Slips     | Salary_Jun_2026.pdf    | Email      | 03-07-2026| Pending Review    | v1             | |
| +----+------------------+------------------------+------------+-----------+------------------+----------------+ |
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------- Derived Required Checklist ---------------------------------------------+
| Trigger: [Derive Checklist]   Completeness: [ 50% ]   Pending Mandatory Docs: [2]                              |
|                                                                                                                  |
| +----+-------------------+-----------+----------+-----------+----------------------+--------------------------+ |
| | #  | Document Type     | Mandatory | Required | Received  | Status               | Notes                    | |
| +----+-------------------+-----------+----------+-----------+----------------------+--------------------------+ |
| | 1  | KYC               | Yes       | 1        | 1         | Received / Pending   | Uploaded, not validated  | |
| | 2  | Salary Slips      | Yes       | 1        | 1         | Received / Pending   | Uploaded, not validated  | |
| | 3  | Bank Statements   | Yes       | 1        | 0         | Missing              | Last 6 months required   | |
| | 4  | Address Proof     | Yes       | 1        | 0         | Missing              | Utility bill / passport  | |
| +----+-------------------+-----------+----------+-----------+----------------------+--------------------------+ |
| AI Insight: "Application is incomplete. Missing bank statements and address proof."                             |
+------------------------------------------------------------------------------------------------------------------+

+------------------------------------------- Actions --------------------------------------------------------------+
| [Save Draft] [Save & Derive Checklist] [Submit to Triage] [Cancel]                                              |
+------------------------------------------------------------------------------------------------------------------+

Validation Messages:
- Full Name is required.
- Mobile Number must be a valid 10-digit number.
- Requested Amount must be within configured product limits.
- Branch is required.
- Loan Product is required.
- Employment Type is required.
- Postal Code must be a valid 6-digit code.
- You do not have permission to create applications.   (RBAC)
```

## Fields
### Header / Application
- Application Ref No (read-only, system generated after save)
- Status
- Intake Date
- Branch
- Loan Product
- Requested Amount
- Currency
- Employment Type
- Applicant Profile

### Applicant
- Full Name
- Mobile Number
- Email Address
- Customer ID / CIF
- DOB
- Address Line 1/2
- City
- State
- Postal Code

### Document Registration
- Upload Files
- Document Type
- File Name
- Source
- Received Date
- Version
- Validation Status

### Checklist Area
- Document Type
- Mandatory Flag
- Required Count
- Received Count
- Status
- Notes
- Completeness %
- Pending Mandatory Count

## Buttons / Actions
- **Save Draft**
- **Save & Derive Checklist**
- **Submit to Triage**
- **Upload Files**
- **Register Without File**
- **Cancel**

## Key Validation Rules
- Required fields must be completed before save
- Amount must be positive and within product rules
- Unsupported file types rejected
- Duplicate overwrite not allowed; new version created
- Submit to Triage blocked unless application minimally saved
- Checklist auto-derived from product + employment type + applicant profile

---

# 2. Triage View

## Purpose
Used by **Operations Users** to monitor newly created and in-progress applications, prioritize action, and route cases appropriately.

## Role Access
- **Operations User:** Full access
- **Supervisor/Admin:** Full access plus bulk assignment
- **Loan Officer:** Limited own-branch/own-case visibility if configured
- **Reviewer/RM:** No bulk triage operations unless permitted

## ASCII Wireframe Layout

```text
+------------------------------------------------------------------------------------------------------------------+
| Loan Document Tracker > Triage Queue                                                      [Role: Operations User]|
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------------- Filters -----------------------------------------------------------+
| Product [Home Loan v]  Branch [All v]  Owner [Unassigned v]  Status [Open v]  Completeness [0-75% v]          |
| Age [0-7 days v]  Pending Docs [2+ v]  SLA Risk [High v]  Search [Rajesh / Ref No______________] [Apply]      |
| [Clear Filters] [Save View] [Export CSV]                                                                       |
+------------------------------------------------------------------------------------------------------------------+

+--------------------------------------------- Bulk Actions -------------------------------------------------------+
| Select: [All on page v]    [Assign Owner] [Assign RM] [Set Priority] [Send Reminder Batch] [Export Selected]   |
+------------------------------------------------------------------------------------------------------------------+

+------------------------------------------------ Queue -----------------------------------------------------------+
| Legend: 🔴 High Priority  🟠 Medium  🟢 Low   ⚠ SLA Risk   ✓ Ready Candidate                                     |
|                                                                                                                  |
| +----+-------------+---------------+------------+---------------+---------+---------+----------+------+--------+ |
| |Sel | Priority    | App Ref No    | Applicant  | Product       | Branch  | Owner   | Status   | Age  | Comp % | |
| +----+-------------+---------------+------------+---------------+---------+---------+----------+------+--------+ |
| |[ ] | 🔴⚠         | HL-2026-00045 | Rajesh K.  | Home Loan     | Mumbai  | None    | Docs Pend| 2d   | 50%    | |
| |[ ] | 🟠          | HL-2026-00046 | N. Sharma  | Home Loan     | Pune    | Rakesh  | Awaiting | 5d   | 75%    | |
| |[ ] | 🟢✓         | HL-2026-00047 | P. Singh   | Auto Loan     | Delhi   | Sneha   | Under Val| 1d   | 100%   | |
| +----+-------------+---------------+------------+---------------+---------+---------+----------+------+--------+ |
|                                                                                                                  |
| Expanded Row: HL-2026-00045                                                                                     |
| Pending Docs: Bank Statements, Address Proof                                                                     |
| Current RM: Unassigned | Current Owner: Unassigned | Last Activity: 03-07-2026 10:22                            |
| SLA: 1 day to customer follow-up target                                                                          |
| [Open] [Assign] [Generate Reminder] [View Audit]                                                                 |
+------------------------------------------------------------------------------------------------------------------+

+----------------------------------------- Priority Logic Panel ---------------------------------------------------+
| Priority Score = Pending Docs Weight + Aging Weight + SLA Proximity                                               |
| Current Rule Snapshot:                                                                                           |
| - >2 pending docs = +30                                                                                            |
| - Age >3 days = +20                                                                                                |
| - SLA <24h = +40                                                                                                   |
| - Unassigned = +25                                                                                                 |
+------------------------------------------------------------------------------------------------------------------+
```

## Queue Layout Elements
- Search/filter row
- Bulk action toolbar
- Queue grid with sortable columns
- Priority visual indicators
- Expanded quick-detail panel
- Export and saved views

## Core Columns
- Selection checkbox
- Priority
- Application Ref No
- Applicant
- Product
- Branch
- Owner
- Status
- Age
- Completeness %
- Pending Docs Count
- SLA Risk
- Last Activity

## Bulk Actions
- Assign Owner
- Assign Relationship Manager
- Set Priority
- Send Reminder Batch
- Export Selected

## Priority Indicators
- **🔴 High** = urgent due to missing docs + aging + SLA risk
- **🟠 Medium**
- **🟢 Low**
- **⚠** = breach risk
- **✓** = likely ready candidate

---

# 3. Assignment View

## Purpose
Used by **Operations Users/Supervisors** to assign or reassign ownership and maintain accountability history.

## Role Access
- **Operations User:** Assign/reassign
- **Supervisor/Admin:** Override and bulk assignment
- **Loan Officer/RM/Reviewer:** Read-only unless explicitly authorized

## ASCII Wireframe Layout

```text
+------------------------------------------------------------------------------------------------------------------+
| Application: HL-2026-00045 - Rajesh Kumar > Assignment                                                           |
+------------------------------------------------------------------------------------------------------------------+

+-------------------------------------------- Current Ownership ----------------------------------------------------+
| Primary Owner           : [Unassigned                     v]                                                      |
| Relationship Manager    : [Neha Verma                     v]                                                      |
| Reviewer (optional)     : [Not Assigned                   v]                                                      |
| Assignment Effective On : [03-07-2026 14:00]                                                                    |
| Work Queue / Team       : [Retail Home Loans Ops          v]                                                      |
+------------------------------------------------------------------------------------------------------------------+

+--------------------------------------------- Assignment Controls -------------------------------------------------+
| Assignment Type         : [Initial Assignment v]                                                                  |
| Reason                  : [New application entered triage______________________________]                          |
| Notify Assignee         : [x] Yes    Notification Channel: [In-app v] [Email v]                                 |
| Due Date / Response SLA : [04-07-2026]                                                                           |
| [Save Assignment] [Reassign] [Cancel]                                                                            |
+------------------------------------------------------------------------------------------------------------------+

+-------------------------------------------- Capacity Snapshot ----------------------------------------------------+
| Selected Owner: Neha Verma                                                                                        |
| Open Cases: 18    Overdue: 3    Avg Aging: 2.4 days    Home Loan Expertise: Yes                                 |
| Suggested by system: "Balanced workload; within branch and product specialization."                              |
+------------------------------------------------------------------------------------------------------------------+

+------------------------------------------- Assignment History ----------------------------------------------------+
| +----+-------------------+----------------+----------------+---------------------+------------------------------+ |
| | #  | Role              | Assigned To    | Assigned By    | Timestamp           | Reason                       | |
| +----+-------------------+----------------+----------------+---------------------+------------------------------+ |
| | 1  | Relationship Mgr  | Neha Verma     | Amit Ops       | 03-07-2026 14:02    | Customer follow-up owner     | |
| | 2  | Primary Owner     | Suresh Iyer    | Amit Ops       | 03-07-2026 14:03    | Document tracking ownership  | |
| +----+-------------------+----------------+----------------+---------------------+------------------------------+ |
+------------------------------------------------------------------------------------------------------------------+

+------------------------------------------ Accountability Notes ---------------------------------------------------+
| Reassignment requires mandatory reason.                                                                           |
| Current accountable owner appears in queue, dashboard, tasks, and reminders.                                     |
| All assignment actions are written to immutable audit trail.                                                      |
+------------------------------------------------------------------------------------------------------------------+
```

## Key Fields
- Primary Owner
- Relationship Manager
- Reviewer (optional)
- Effective Date/Time
- Queue/Team
- Assignment Type
- Reason
- Notify Assignee
- Due Date / SLA

## Business Rules Reflected
- Reassignment reason mandatory
- Assignment history immutable
- Current owner surfaces in reports and dashboards
- Only eligible users shown by branch/role/activity

---

# 4. Status Tracking View

## Purpose
Displays application workflow progress, pending conditions, status history, tasks, SLA health, and recent activity.

## Role Access
- **All authorized roles:** View
- **Authorized status-change roles only:** transition actions
- **Reviewer/Operations:** can confirm readiness where permitted

## ASCII Wireframe Layout

```text
+------------------------------------------------------------------------------------------------------------------+
| Application Tracker: HL-2026-00045 - Rajesh Kumar                                                                |
+------------------------------------------------------------------------------------------------------------------+

+--------------------------------------------- Status Summary -----------------------------------------------------+
| Current Status: [Documents Pending]   Completeness: [50%]   Pending Docs: [2]   Owner: [Suresh Iyer]           |
| SLA Health: [⚠ Follow-up due in 1 day]   Ready for Review: [No]   Last Updated: [03-07-2026 16:12]           |
+------------------------------------------------------------------------------------------------------------------+

+------------------------------------------- Workflow Timeline -----------------------------------------------------+
| [Draft] ----> [Documents Pending] ----> [Under Validation] ----> [Awaiting Customer Response] ---->             |
|                                        [Ready for Review] ----> [Sent for Review] ----> [Closed/Cancelled]      |
|                                                                                                                  |
| Current Step Highlight: [Documents Pending]                                                                      |
| Allowed Next Actions: [Move to Awaiting Customer Response] [Move to Under Validation]                            |
| Blocked Actions: [Ready for Review] -> "Mandatory documents missing"                                             |
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------------- Checklist & Tasks --------------------------------------------------+
| Checklist Status                                                                                                  |
| - KYC: Received / Pending Validation                                                                              |
| - Salary Slips: Received / Pending Validation                                                                     |
| - Bank Statements: Missing                                                                                         |
| - Address Proof: Missing                                                                                            |
|                                                                                                                  |
| Open Tasks                                                                                                        |
| +----+--------------------------+-----------+----------+------------+-------------------------------------------+ |
| | #  | Task Type                | Priority  | Owner    | Due Date   | Status                                    | |
| +----+--------------------------+-----------+----------+------------+-------------------------------------------+ |
| | 1  | Missing Bank Statements  | High      | Neha     | 04-07-2026 | Open                                      | |
| | 2  | Missing Address Proof    | High      | Neha     | 04-07-2026 | Open                                      | |
| +----+--------------------------+-----------+----------+------------+-------------------------------------------+ |
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------------- Activity Log ------------------------------------------------------+
| Timestamp           | User          | Action                                | Details                           |
|--------------------|---------------|----------------------------------------|-----------------------------------|
| 03-07-2026 10:22   | Asha          | Application Created                    | Draft saved                       |
| 03-07-2026 10:24   | Asha          | Checklist Derived                      | Home Loan / Salaried rule applied |
| 03-07-2026 10:28   | Asha          | Documents Uploaded                     | KYC, Salary Slip                  |
| 03-07-2026 14:03   | Amit Ops      | Assignment Completed                   | Owner=Suresh, RM=Neha             |
| 03-07-2026 16:12   | System        | Completeness Recalculated              | 50%, 2 missing docs               |
+------------------------------------------------------------------------------------------------------------------+

+------------------------------------------- Status Transition Panel ----------------------------------------------+
| New Status [Awaiting Customer Response v]   Reason [Reminder to customer for missing docs___________]            |
| [Validate Transition] [Apply Status Change]                                                                       |
| Workflow Validation Result: PASS                                                                                  |
+------------------------------------------------------------------------------------------------------------------+
```

## Screen Features
- Status chips/timeline
- Checklist state snapshot
- Open tasks panel
- Activity log
- SLA countdown
- Transition guard messaging

## Validation / Workflow Messaging Examples
- “Cannot move to Ready for Review until all mandatory documents are Valid or Waived.”
- “Status transition not permitted for your role.”
- “AI summary approval required before AI-assisted readiness update.”

---

# 5. Communication Drafting View

## Purpose
Used by **Relationship Managers** and authorized users to generate AI-assisted customer reminders for missing or invalid documents.

## Role Access
- **Relationship Manager:** Generate/edit/send reminder drafts
- **Loan Officer:** Generate/edit if permitted
- **Operations User:** View/generate in some setups
- **Reviewer:** Usually read-only

## ASCII Wireframe Layout

```text
+------------------------------------------------------------------------------------------------------------------+
| Application: HL-2026-00045 - Rajesh Kumar > Customer Communication Draft                                         |
+------------------------------------------------------------------------------------------------------------------+

+-------------------------------------------- Pending Items Context ------------------------------------------------+
| Customer: Rajesh Kumar                                                                                            |
| Contact: +91 9876543210 | rajesh.kumar@email.com                                                                  |
| Pending Documents: Bank Statements, Address Proof                                                                  |
| Due Date: 04-07-2026                                                                                               |
| Preferred Channel: [Email v]                                                                                       |
| Tone: [Professional Banking v]   Language: [English v]   Template: [Missing Docs Reminder v]                     |
+------------------------------------------------------------------------------------------------------------------+

+----------------------------------------------- AI Draft Panel ---------------------------------------------------+
| Prompt Inputs Used (masked/minimized):                                                                            |
| - Applicant first name: Rajesh                                                                                    |
| - Product: Home Loan                                                                                              |
| - Pending docs: Bank Statements (last 6 months), Address Proof                                                    |
| - Submission due date: 04-07-2026                                                                                 |
| - Submission method: Branch / secure portal / email as applicable                                                 |
|                                                                                                                  |
| [Generate Draft] [Regenerate] [Use Alternate Tone]                                                                |
|                                                                                                                  |
| Draft Output:                                                                                                     |
| --------------------------------------------------------------------------------------------------------------   |
| Subject: Home Loan Application HL-2026-00045 - Pending Documents                                                  |
|                                                                                                                  |
| Dear Mr. Rajesh Kumar,                                                                                            |
|                                                                                                                  |
| Thank you for your Home Loan application. To proceed further, we request you to kindly submit the following      |
| pending documents by 04-07-2026:                                                                                 |
| 1. Bank statements for the last 6 months                                                                          |
| 2. Valid address proof                                                                                            |
|                                                                                                                  |
| You may submit these through your branch representative or via the approved submission channel. If already       |
| shared, please ignore this message or contact your Relationship Manager.                                          |
|                                                                                                                  |
| Regards,                                                                                                          |
| Retail Banking Team                                                                                               |
| --------------------------------------------------------------------------------------------------------------   |
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------------- Edit / Send -------------------------------------------------------+
| [Editable Message Body                                                                                           ]|
| [                                                                                                                ]|
| [Send Test] [Save Draft] [Approve for Send] [Send Reminder]                                                      |
| Send Channel: [Email v]   Attach Checklist Snapshot: [x] Yes   Log as Activity: [x] Yes                         |
+------------------------------------------------------------------------------------------------------------------+

+--------------------------------------------- Template Variables --------------------------------------------------+
| {{customer_name}} {{application_ref_no}} {{loan_product}} {{pending_documents}} {{due_date}}                    |
| {{submission_instructions}} {{relationship_manager_name}}                                                         |
+------------------------------------------------------------------------------------------------------------------+

+----------------------------------------------- Reminder History --------------------------------------------------+
| Date/Time           | Channel | Generated By | Sent By   | Status   | Notes                                     |
|--------------------|---------|--------------|-----------|----------|-------------------------------------------|
| 03-07-2026 16:30   | Email   | Neha         | Neha      | Draft    | Initial AI draft created                  |
+------------------------------------------------------------------------------------------------------------------+
```

## Key Elements
- Pending item context
- Prompt input transparency
- AI-generated draft
- User edit area
- Approval before send
- Reminder history

## AI Governance Hooks
- Prompt payload minimized and masked
- User must review before sending
- Generated output logged with timestamp, model ID, user
- Final sent content stored separately from raw AI draft if edited

---

# 6. Reporting View

## Purpose
Provides operational visibility across volume, completeness, aging, ownership, reminder activity, and readiness distribution.

## Role Access
- **Operations User:** Full operational reports
- **Supervisor/Admin:** Full + export
- **Loan Officer/RM:** Scoped views
- **Reviewer:** Readiness-focused reporting

## ASCII Wireframe Layout

```text
+------------------------------------------------------------------------------------------------------------------+
| Reporting Dashboard                                                                                               |
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------------- Filters -----------------------------------------------------------+
| Date Range [01-07-2026 to 31-07-2026]  Branch [All v]  Product [All v]  Status [All v]  Owner [All v]          |
| Completeness [All v]  Export Format [CSV v] [Apply] [Reset] [Export]                                            |
+------------------------------------------------------------------------------------------------------------------+

+--------------------------------------------- Summary Cards ------------------------------------------------------+
| +----------------------+ +----------------------+ +----------------------+ +----------------------+               |
| | Total Applications   | | Avg Completeness     | | Overdue Tasks        | | Ready for Review     |               |
| | 186                  | | 68%                  | | 27                   | | 49                   |               |
| +----------------------+ +----------------------+ +----------------------+ +----------------------+               |
| +----------------------+ +----------------------+ +----------------------+ +----------------------+               |
| | Docs Pending         | | Awaiting Customer    | | Under Validation     | | Reminder Sent Today  |               |
| | 73                   | | 41                   | | 23                   | | 35                   |               |
| +----------------------+ +----------------------+ +----------------------+ +----------------------+               |
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------------- Charts / Tables ---------------------------------------------------+
| Readiness Distribution                                                                                           |
| Draft: 12 | Docs Pending: 73 | Under Validation: 23 | Awaiting Customer: 41 | Ready: 49 | Closed: 18           |
|                                                                                                                  |
| Owner Workload                                                                                                   |
| +----------------+------------+----------+--------------+------------------------------------------------------+ |
| | Owner          | Open Cases | Overdue  | Avg Aging    | Ready Candidates                                     | |
| +----------------+------------+----------+--------------+------------------------------------------------------+ |
| | Suresh Iyer    | 25         | 4        | 2.1 days     | 6                                                    | |
| | Neha Verma     | 18         | 3        | 2.4 days     | 5                                                    | |
| +----------------+------------+----------+--------------+------------------------------------------------------+ |
|                                                                                                                  |
| Application Detail Report                                                                                        |
| +-------------+---------------+------------+----------+----------+----------------------+----------------------+ |
| | App Ref No  | Applicant      | Product    | Owner    | Status   | Pending Docs         | Last Reminder       | |
| +-------------+---------------+------------+----------+----------+----------------------+----------------------+ |
| | HL-2026-45  | Rajesh Kumar   | Home Loan  | Suresh   | Docs Pend| Bank Stmt, Addr Pf   | 03-07-2026 16:30   | |
| +-------------+---------------+------------+----------+----------+----------------------+----------------------+ |
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------------- Insights Panel ----------------------------------------------------+
| Top Delay Causes:                                                                                                 |
| 1. Bank statements not received                                                                                   |
| 2. Address proof invalid / outdated                                                                               |
| 3. Validation backlog for uploaded salary slips                                                                   |
|                                                                                                                  |
| AI-Assist Usage:                                                                                                  |
| Reminder Drafts Generated: 122                                                                                    |
| Readiness Summaries Generated: 57                                                                                 |
| Human Approval Rate: 100% required, 96% completed                                                                 |
+------------------------------------------------------------------------------------------------------------------+
```

## Key Metrics
- Total application volume
- Completeness %
- Overdue tasks
- Ready for Review count
- Aging by owner
- Pending docs breakdown
- Reminder activity
- AI usage / approval metrics

## Export Actions
- Export CSV
- Export filtered report
- Export owner workload
- Export readiness list

---

# 7. Closure View

## Purpose
Allows authorized users to complete final readiness confirmation or close the case with an alternate closure outcome.

## Role Access
- **Reviewer:** Mark Ready for Review / Sent for Review as permitted
- **Operations/Supervisor:** Close incomplete/cancelled/rejected prescreen outcomes
- **Loan Officer/RM:** Usually no final closure rights unless configured

## ASCII Wireframe Layout

```text
+------------------------------------------------------------------------------------------------------------------+
| Application: HL-2026-00045 - Rajesh Kumar > Closure / Readiness Confirmation                                     |
+------------------------------------------------------------------------------------------------------------------+

+------------------------------------------- Closure Readiness Checklist ------------------------------------------+
| Mandatory Document Status                                                                                        |
| [x] KYC received and validated                                                                                   |
| [x] Salary slips received and validated                                                                          |
| [x] Bank statements received and validated                                                                       |
| [x] Address proof received and validated                                                                         |
| [ ] Waivers present (if any) reviewed                                                                            |
| [x] All mandatory checklist items satisfied                                                                      |
| [x] All validation decisions completed                                                                           |
| [x] AI readiness summary reviewed by human                                                                       |
+------------------------------------------------------------------------------------------------------------------+

+--------------------------------------------- AI Readiness Summary ------------------------------------------------+
| [Generate Summary] [Refresh Summary]                                                                             |
|                                                                                                                  |
| Summary Output:                                                                                                  |
| "Application HL-2026-00045 for Rajesh Kumar is complete for pre-review. All mandatory documents for a salaried  |
| Home Loan applicant have been received and validated. No open missing items remain. No active waivers are       |
| recorded. Residual risk appears low from a document completeness perspective. Recommendation: Ready for Review." |
|                                                                                                                  |
| Human Review Confirmation: [x] I confirm this AI summary has been reviewed and accepted.                         |
+------------------------------------------------------------------------------------------------------------------+

+----------------------------------------------- Final Decision ---------------------------------------------------+
| Final Action              : [Ready for Review v]                                                                  |
| Alternate Outcomes        : [Cancelled by Customer / Rejected at Pre-Screen / Incomplete-Closed]                |
| Closure Reason *          : [All required documents collected and validated______________]                        |
| Closure Date              : [03-07-2026]                                                                         |
| Change Status To          : [Ready for Review]                                                                   |
| [Validate Readiness] [Confirm Closure] [Cancel]                                                                  |
+------------------------------------------------------------------------------------------------------------------+

+---------------------------------------------- Audit Confirmation -------------------------------------------------+
| This action will record:                                                                                          |
| - final status/outcome                                                                                           |
| - user identity                                                                                                  |
| - timestamp                                                                                                      |
| - AI summary reference (if used)                                                                                 |
| - supporting checklist state snapshot                                                                            |
| - closure reason                                                                                                 |
|                                                                                                                  |
| Audit Record Preview ID: AUD-CL-2026-009812                                                                      |
+------------------------------------------------------------------------------------------------------------------+
```

## Closure Rules Reflected
- Ready for Review only if all mandatory documents satisfied and validations done or waived
- AI summary cannot auto-update status without human confirmation
- Closure reason mandatory
- Alternate closure outcomes available
- Audit evidence preview shown before commit

---

# 8. Navigation & Screen Flow

```mermaid
flowchart TD
    A[Login] --> B[Dashboard]

    B --> C[Intake View]
    B --> D[Triage View]
    B --> E[Reporting View]

    C --> C1[Create Application]
    C1 --> C2[Save Draft]
    C2 --> C3[Derive Checklist]
    C3 --> C4[Register Initial Documents]
    C4 --> C5[Submit to Triage]

    C5 --> D
    D --> D1[Open Application]
    D1 --> F[Assignment View]
    D1 --> G[Status Tracking View]

    F --> G
    G --> H[Document Upload / Validation Actions]
    H --> G

    G --> I[Communication Drafting View]
    I --> I1[Generate AI Reminder]
    I1 --> I2[User Edit / Approve]
    I2 --> I3[Send / Log Reminder]
    I3 --> G

    G --> J[AI Readiness Summary]
    J --> K[Closure View]
    K --> K1[Ready for Review]
    K --> K2[Incomplete-Closed]
    K --> K3[Cancelled]
    K --> K4[Rejected at Pre-Screen]

    K1 --> E
    K2 --> E
    K3 --> E
    K4 --> E

    E --> B
```

---

# Cross-Screen Design Notes

## Common Header / Navigation
```text
[Dashboard] [Applications] [Triage] [Tasks] [Reporting] [Admin] [Profile] [Logout]
```

## Common Side Panel on Application Screens
```text
Application Summary
- Ref No
- Applicant
- Product
- Amount
- Branch
- Current Status
- Owner
- RM
- Completeness %
- Pending Docs
- Last Reminder
- Last Updated
```

## Shared UI Behaviors
- Status chips color-coded
- Completeness indicator visible on all application screens
- Audit trail access from all major transaction screens
- Masked PII in queue/reporting where full detail unnecessary
- Tooltips for business-rule reasons when actions are blocked
- Every AI panel includes:
  - prompt context summary
  - generated timestamp
  - model reference
  - human approval checkpoint

## Traceability Hooks on Screens
Every screen should display or log:
- Application Ref No
- Record ID
- Acting User
- Timestamp
- Event Type
- Related Requirement/Spec Hook IDs in hidden metadata or audit payloads

Example hidden traceability metadata:
```text
Screen ID: SCR-INT-001
Spec Ref: US-001, US-002, US-003, US-004
API Hooks: POST /applications, POST /applications/{id}/documents
DB Hooks: loan_application, application_checklist_item, document_submission
Test Hooks: TC-INT-001 to TC-INT-012
```

If you want, I can next produce:
1. a **full screen-by-screen field specification table**,  
2. a **clickable frontend implementation scaffold**, or  
3. a **requirements-to-screen traceability matrix**.---

# 9. Screen-to-Requirement Traceability Matrix

| Screen ID | Screen Name | Primary Purpose | Key Requirement Coverage | Primary User Roles | Key APIs / Data Hooks |
|-----------|-------------|-----------------|--------------------------|--------------------|-----------------------|
| SCR-INT-001 | Application Intake | Create and save new loan application | FR-1, FR-2, FR-3 | Loan Officer | POST /applications, GET /checklists/derive |
| SCR-INT-002 | Initial Document Registration | Register first set of received documents | FR-3, FR-4 | Loan Officer | POST /applications/{id}/documents |
| SCR-TRG-001 | Triage Queue | Filter and prioritize applications | FR-6 | Operations User, Loan Officer | GET /applications/queue |
| SCR-ASN-001 | Assignment View | Assign/reassign owner and RM | FR-6 | Operations User | POST /applications/{id}/assign |
| SCR-STS-001 | Status Tracking | Review completeness and next actions | FR-4, FR-6 | Loan Officer, Operations User | GET /applications/{id}, GET /applications/{id}/checklist |
| SCR-DOC-001 | Document Validation | Validate submissions and capture remarks | FR-5 | Loan Officer, Reviewer | POST /documents/{id}/validate |
| SCR-COM-001 | Communication Drafting | Generate and send reminders | FR-7 | Relationship Manager, Loan Officer | POST /applications/{id}/reminders/generate, POST /communications/send |
| SCR-AI-001 | AI Readiness Summary | Summarize document completeness | FR-8 | Reviewer, Loan Officer | POST /applications/{id}/ai-summary |
| SCR-CLS-001 | Closure View | Mark final pre-review disposition | FR-9 | Reviewer, Operations User | POST /applications/{id}/closure |
| SCR-RPT-001 | Reporting Dashboard | View operational metrics and bottlenecks | FR-10 | Operations User, Manager | GET /reports/completeness, GET /reports/aging |

---

# 10. Responsive Wireframe Notes

## Desktop
- Three-column layouts allowed for queue, status, and validation workflows
- Sticky action bars on long forms
- Side summary panel always visible on application detail pages
- AI panels docked right where available

## Tablet
- Side summary panel collapses into expandable drawer
- Queue filters move into top slide-over panel
- Validation actions stack under document preview
- Tables switch to condensed columns with row expansion

## Mobile
- Queue presented as cards rather than dense tables
- Critical fields prioritized: Ref No, Applicant, Status, Pending Docs, Owner
- Multi-step intake form split into sections
- Audit preview shown as accordion
- AI outputs hidden behind explicit “View Draft” action
- File uploads support camera capture and gallery selection

---

# 11. Accessibility & Usability Notes

## Accessibility
- WCAG-aligned contrast for status chips and validation states
- All actionable icons accompanied by text labels or accessible names
- Keyboard navigable queue, forms, and validation actions
- Screen-reader announcements for status changes and upload completion
- Error summaries at top of forms with anchor links to invalid fields
- Required fields not indicated by color alone
- AI-generated content explicitly labeled as machine-generated

## Usability
- Default sort in queue by urgency and aging
- Autosave on intake and communication drafts
- Unsaved changes warning on navigation away
- Inline validation for numeric, date, and mandatory fields
- “Why blocked?” helper for disabled submit / closure buttons
- Reminder history visible before drafting a new reminder
- Recent actions timeline visible on status tracking and closure screens

---

# 12. Key UI States & Exception States

## Empty States
```text
No applications found.
Try adjusting filters or create a new application.

[Clear Filters] [Create Application]
```

```text
No documents registered yet.
Upload or register the first document to start completeness tracking.

[Register Document]
```

```text
No reminder history available.
Generate the first reminder for this application.

[Generate Reminder]
```

## Loading States
- Skeleton rows for queue
- Spinner with “Deriving checklist…” during checklist classification
- Progress bar during file upload
- Placeholder shimmer for AI summary generation
- Disabled action buttons while save/submit requests are in progress

## Error States
```text
Checklist service unavailable.
Required documents could not be derived automatically.

[Retry] [Save as Draft] [Assign Manual Checklist]
```

```text
File upload failed.
The selected file exceeds size limit or network transfer was interrupted.

[Retry Upload] [Remove File]
```

```text
Reminder generation failed.
AI service did not return a usable draft.

[Retry Generate] [Draft Manually]
```

```text
Closure blocked.
Mandatory checklist items remain unresolved.

Outstanding:
- Bank Statements (Missing)
- Address Proof (Pending Validation)

[Return to Status Tracking]
```

## Conflict / Concurrency States
- Show warning if another user updated assignment/status after page load
- Present refresh-and-merge prompt for intake draft collisions
- Prevent duplicate closure submission via idempotent button lock
- Display latest audit event if validation changed by another user

---

# 13. Annotation Legend for Engineering Handoff

| Tag | Meaning |
|-----|---------|
| UI-FLD | User-entered or displayed data field |
| UI-ACT | User action control |
| UI-VAL | Validation behavior |
| UI-AI | AI-assisted component |
| UI-AUD | Audit or traceability element |
| UI-BR | Business-rule-driven state |
| UI-INT | Integration-triggering action |
| UI-SEC | Security/privacy behavior |

Example annotation:
```text
[UI-FLD] Applicant Name
[UI-VAL] Mandatory; alphabetic + spaces; max 120 chars
[UI-INT] Saved via POST /applications
[UI-AUD] creation_event_id attached after successful save
```

---

# 14. Wireframe Inventory Checklist

| Area | Covered | Notes |
|------|---------|-------|
| Intake form | Yes | Applicant, product, amount, branch, employment, contact |
| Checklist derivation | Yes | Auto-derived + editable with reason where permitted |
| Initial document registration | Yes | Multi-file, metadata, version-aware |
| Triage queue | Yes | Filters, aging, priority, status |
| Assignment | Yes | Owner and RM assignment with capacity hint |
| Status tracking | Yes | Checklist state, completeness, timeline |
| Document validation | Yes | Valid/Invalid/Pending/Re-submission with remarks |
| Communication drafting | Yes | AI reminder with human approval |
| AI readiness summary | Yes | Human-reviewed summary before closure |
| Closure outcomes | Yes | Ready for Review and alternate outcomes |
| Reporting | Yes | Included in navigation/traceability coverage |
| Audit preview | Yes | Explicitly shown on closure |
| Shared traceability hooks | Yes | Embedded metadata guidance provided |

---

# 15. Suggested Component Breakdown for Frontend Build

## Reusable Components
- AppHeader
- LeftNav
- ApplicationSummaryCard
- StatusChip
- CompletenessProgressBar
- ChecklistTable
- DocumentUploadWidget
- ValidationActionPanel
- ReminderDraftPanel
- AIOutputCard
- AuditTrailDrawer
- FilterBar
- QueueTable
- MetricCard
- ClosureOutcomeSelector
- ConfirmationModal
- ErrorBanner
- EmptyStateCard

## Form Components
- ApplicantDetailsForm
- LoanDetailsForm
- EmploymentProfileForm
- ContactDetailsForm
- DocumentMetadataForm
- AssignmentForm
- ValidationRemarksForm
- ClosureReasonForm

## Utility Components
- MaskedField
- DateTimeBadge
- FileTypeIcon
- RuleTooltip
- RequiredIndicator
- SaveDraftFooter
- TraceabilityMetaInjector

---

# 16. Handoff Notes for Prototype / Build

## Suggested Screen Build Order
1. Intake form
2. Checklist derivation + initial document registration
3. Triage queue
4. Assignment
5. Status tracking
6. Document validation
7. Communication drafting
8. AI readiness summary
9. Closure
10. Reporting

## Highest-Risk Interactions to Prototype Early
- Checklist derivation after intake save
- Multi-file registration with versioning
- Real-time completeness recalculation
- AI reminder generation with mandatory approval
- AI readiness summary tied to closure gating
- Audit preview confirmation before final closure

## Data Dependencies
- Product-to-checklist rules
- Document type master
- Validation status master
- Branch/user/role directory
- AI model metadata for generated content
- Closure reason catalog
- Reporting aggregates / materialized views if used

## Test Focus from Wireframes
- Mandatory field enforcement on intake and closure
- Blocked transitions when required docs missing
- Validation remark enforcement for non-valid outcomes
- Reminder approval required before send
- AI content clearly separated from human-confirmed actions
- Queue filtering and masked PII behavior
- Audit record generation on each critical action

---

# 17. Appendix: Compact Low-Fidelity End-to-End Storyboard

```text
(1) Dashboard
    |
    v
(2) Create Application
    - enter applicant + loan info
    - save draft / submit
    |
    v
(3) Checklist Derived
    - system marks required docs:
      KYC = received
      Salary Slips = received
      Bank Statements = missing
      Address Proof = missing
    |
    v
(4) Submit to Triage
    - app appears in queue with completeness < 100%
    |
    v
(5) Assign Owner
    - operations user assigns loan officer / RM
    |
    v
(6) Status Tracking
    - pending docs visible
    - reminder due indicator
    |
    v
(7) Draft Reminder
    - AI drafts customer message
    - user edits and approves
    - send and log
    |
    v
(8) Receive New Docs
    - register/upload bank statements and address proof
    |
    v
(9) Validate Docs
    - mark valid / request resubmission if needed
    |
    v
(10) AI Readiness Summary
    - summarize complete vs pending issues
    - human reviews summary
    |
    v
(11) Closure
    - select Ready for Review
    - review audit preview
    - confirm closure
    |
    v
(12) Reporting
    - application visible in ready/review pipeline metrics
```

# 18. Sign-Off Criteria for Wireframes

- All requested screens represented
- All mandatory workflow transitions visualized
- AI assistance points explicitly marked with human approval checkpoints
- Closure gating rules reflected in UI
- Shared navigation and metadata conventions defined
- Traceability hooks included for downstream API/DB/test mapping
- Exception and empty states documented
- Responsive/accessibility expectations noted
- Ready for frontend scaffold and detailed field specification

---## 19. Traceability Hooks Embedded in Wireframes

### Screen-to-Requirement Mapping
| Screen ID | Primary Requirements Covered | Key User Stories | Core Data Objects | Candidate Test IDs |
|---|---|---|---|---|
| WF-01 Dashboard | FR-6, FR-10 | US-QueueMonitor, US-OperationsView | application, reporting_snapshot | TC-DASH-001..008 |
| WF-02 Create Application Intake | FR-1, FR-2 | US-CreateApplication | application, applicant, loan_request | TC-INT-001..020 |
| WF-03 Derived Checklist & Document Register | FR-2, FR-3, FR-4 | US-AutoChecklist, US-RegisterDocs | checklist_item, document, document_version | TC-CHK-001..018 |
| WF-04 Triage Queue | FR-6, FR-4 | US-TriagePrioritize | application, assignment, checklist_status | TC-TRI-001..020 |
| WF-05 Assignment Modal / Panel | FR-6, FR-7 | US-AssignOwner | assignment, user, role | TC-ASN-001..012 |
| WF-06 Application Status Tracker | FR-4, FR-7 | US-TrackProgress | application_status_history, reminder_log | TC-STAT-001..016 |
| WF-07 Document Validation Workspace | FR-3, FR-5 | US-ValidateDocument | document, validation_result, audit_event | TC-VAL-001..030 |
| WF-08 Reminder Draft & Approval | FR-8 | US-AIReminderDraft | communication_draft, communication_approval, audit_event | TC-COMM-001..025 |
| WF-09 AI Readiness Summary | FR-9 | US-ReadinessSummary | ai_summary, checklist_item, validation_result | TC-AI-001..018 |
| WF-10 Closure & Audit Preview | FR-9, FR-11 | US-MarkReadyForReview | closure_decision, audit_event | TC-CLOSE-001..020 |
| WF-11 Reporting & Metrics | FR-10 | US-ReportingView | reporting_snapshot, application | TC-RPT-001..015 |

### Screen-to-API Hints
| Screen ID | Likely API Group | Primary Actions |
|---|---|---|
| WF-02 | `/applications` | create draft, submit intake |
| WF-03 | `/applications/{id}/checklist`, `/documents` | derive checklist, register docs, upload versions |
| WF-04 | `/queues/triage` | list, sort, filter |
| WF-05 | `/assignments` | assign, reassign |
| WF-06 | `/applications/{id}/timeline` | fetch status history |
| WF-07 | `/documents/{id}/validation` | submit validation outcome |
| WF-08 | `/communications/reminders` | generate draft, approve, send |
| WF-09 | `/ai/readiness-summary` | generate summary, retrieve version |
| WF-10 | `/applications/{id}/closure` | precheck, preview audit, confirm |
| WF-11 | `/reports/loan-doc-tracker` | fetch aggregates, export |

### Screen-to-Audit Hooks
| Screen ID | Audit Event Examples |
|---|---|
| WF-02 | APPLICATION_CREATED, APPLICATION_SUBMITTED |
| WF-03 | CHECKLIST_DERIVED, DOCUMENT_REGISTERED, DOCUMENT_VERSION_UPLOADED |
| WF-05 | APPLICATION_ASSIGNED, APPLICATION_REASSIGNED |
| WF-07 | DOCUMENT_VALIDATED, VALIDATION_REMARK_CAPTURED |
| WF-08 | REMINDER_DRAFT_GENERATED, REMINDER_APPROVED, REMINDER_SENT |
| WF-09 | AI_SUMMARY_GENERATED, AI_SUMMARY_VIEWED |
| WF-10 | CLOSURE_PRECHECK_RUN, CLOSURE_CONFIRMED |

---

## 20. Open Questions / Assumptions for Next Design Pass

### Assumptions Used
- One primary applicant per application in current scope; co-applicant support deferred.
- Document storage is external/object-based, while metadata remains in relational storage.
- Reminder delivery may be email/SMS/WhatsApp but UI abstracts channel as configurable option.
- AI-generated content is advisory only and never commits state without explicit user action.
- Closure state “Ready for Review” is a business state, not final loan approval.
- PII masking varies by role and branch permissions.

### Open Questions
- Is co-applicant/joint application handling required in MVP?
- Are there product-specific validation rules beyond checklist derivation?
- Should the system support OCR extraction in validation workspace or only file preview?
- Is customer-facing acknowledgement of reminder delivery required?
- Are expired documents recalculated nightly or on every read/write event?
- Can one application have multiple concurrent owners by responsibility type?
- Which reporting periods are mandatory: daily, weekly, month-to-date, branch-wise?
- Must AI outputs retain prompt/version lineage in UI or only in backend audit?
- Is branch-level segregation sufficient, or is region/business-unit hierarchy needed?
- Should closure allow exceptions/waivers with approval workflow?

---

## 21. Out-of-Scope for Current Wireframe Pack

- Full loan underwriting decisioning
- Bureau checks and score ingestion
- OCR extraction UX beyond placeholder hook
- Customer self-service upload portal
- Multi-applicant household financial aggregation
- Waiver/exception approval workflow
- Core banking integration execution details
- Notification template administration console
- Detailed admin masters management screens
- Mobile-native layouts beyond responsive browser adaptation

---

## 22. Recommended Next Deliverables After Wireframes

1. Detailed field specification by screen and component
2. Clickable prototype for high-risk interactions
3. API contract draft aligned to traceability IDs
4. Relational schema and data dictionary validation against UI actions
5. Test case matrix covering workflow and edge conditions
6. Prompt catalog for AI reminder and readiness summary features
7. Accessibility review with keyboard-only interaction checks
8. Frontend scaffold with route map and shared component library

---

## 23. Revision Log

| Version | Date | Summary |
|---|---|---|
| v0.1 | 2026-07-03 | Initial wireframe specification covering intake, checklist, triage, assignment, status tracking, validation, AI reminder drafting, AI readiness summary, closure, reporting, components, and traceability hooks |

---

## 24. End of Wireframes Deliverable## 25. Appendix A — Low-Fidelity ASCII Screen Snippets

### WF-01 Intake — Compact Variant
```text
+----------------------------------------------------------------------------------+
| New Loan Application                                               [Save Draft] |
+----------------------------------------------------------------------------------+
| Applicant Details                                                                |
| Applicant Name*            [ Rajesh Kumar                           ]            |
| Mobile*                    [ 98XXXXXXXX                            ]            |
| Email                      [ rajesh@email.com                      ]            |
| Employment Type*           [ Salaried v ]  Branch* [ Andheri v ]                |
|                                                                                  |
| Loan Details                                                                     |
| Product*                   [ Home Loan v ]                                       |
| Requested Amount*          [ 5000000 ]                                           |
| Intake Date*               [ 03-07-2026 ]                                        |
| Source                     [ Branch Walk-in v ]                                  |
| Notes                      [ ____________________________________________ ]      |
|                                                                                  |
| Expected Checklist Preview                                                       |
| - KYC                                                                      Req   |
| - Salary Slips                                                             Req   |
| - Bank Statements                                                          Req   |
| - Address Proof                                                            Req   |
|                                                                                  |
| [Cancel]                                                [Create Application >]   |
+----------------------------------------------------------------------------------+
```

### WF-03 Document Checklist — Compact Variant
```text
+--------------------------------------------------------------------------------------------------+
| Application: APP-HL-2026-000184     Rajesh Kumar                  Completeness 50% [▓▓▓▓▓░░░░░] |
+--------------------------------------------------------------------------------------------------+
| Filters: [All Types v] [All Status v] [Pending Only x]                           [Upload File]  |
+--------------------------------------------------------------------------------------------------+
| Type              Required  Received  Latest Status         Due/Expiry       Action             |
| KYC               Yes       1         Valid                 15-08-2031       [View]             |
| Salary Slips      Yes       3         Pending Review        -                [Validate]         |
| Bank Statements   Yes       0         Missing               -                [Send Reminder]    |
| Address Proof     Yes       0         Missing               -                [Send Reminder]    |
+--------------------------------------------------------------------------------------------------+
| Activity                                                                                         |
| 10:15 Application created by Anita                                                                |
| 10:17 Checklist derived for Home Loan / Salaried                                                  |
| 10:29 Salary slips uploaded (v1)                                                                  |
+--------------------------------------------------------------------------------------------------+
```

### WF-08 AI Reminder Drawer — Compact Variant
```text
+---------------------------------------------------------------+
| AI Reminder Draft                                             |
+---------------------------------------------------------------+
| Audience            [ Applicant v ]                          |
| Missing Items       [ Bank Statements, Address Proof ]       |
| Channel             [ Email v ]                              |
| Tone                [ Professional v ]                       |
| Language            [ English v ]                            |
|---------------------------------------------------------------|
| Draft Preview                                              |
| Dear Rajesh Kumar,                                         |
| Please share your latest 6 months bank statements and      |
| address proof to continue processing your home loan...     |
|---------------------------------------------------------------|
| [Regenerate] [Edit Manually] [Approve] [Send] [Close]       |
+---------------------------------------------------------------+
```

---

## 26. Appendix B — Responsive Behavior Notes

| Screen ID | Mobile/Tablet Adaptation |
|---|---|
| WF-01 | Convert two-column intake layout into single-column stacked form; sticky footer actions retained |
| WF-02 | Collapse advanced filters into accordion; table becomes cards with status badges |
| WF-03 | Checklist grid becomes category cards with per-item action menu |
| WF-04 | Kanban columns become horizontal scroll lanes on tablet, stacked grouped sections on mobile |
| WF-05 | Side assignment panel becomes full-screen modal |
| WF-06 | KPI strip becomes swipeable cards; chart legends move below chart |
| WF-07 | Metadata panel collapses beneath document preview; action buttons pinned to footer |
| WF-08 | AI draft panel occupies full width below application context |
| WF-09 | Summary sections become accordions with severity badges |
| WF-10 | Closure checklist uses collapsible sections with persistent confirm CTA |
| WF-11 | Report table supports horizontal scroll and export actions in overflow menu |

---

## 27. Appendix C — UX Copy Starters

### Status Labels
- Draft
- New
- In Progress
- Awaiting Customer
- Pending Validation
- Ready for Review
- Closed
- Rejected

### Validation Outcome Labels
- Valid
- Invalid
- Pending Review
- Re-Submission Required
- Expired
- Partial

### Empty-State Messages
| Context | Suggested Copy |
|---|---|
| No applications in queue | No applications match current filters. Try clearing owner, age, or status filters. |
| No documents uploaded | No documents registered yet. Upload files or mark expected source to begin tracking. |
| No reminders sent | No reminders have been sent for this application yet. Generate a draft to contact the applicant. |
| No validation remarks | No remarks captured yet for this document version. |
| No exceptions in closure | No blocking issues found. This application appears ready for review confirmation. |

### Confirmation Messages
| Action | Suggested Copy |
|---|---|
| Create application | Application created successfully and checklist generated. |
| Upload document | Document uploaded and registered as a new version. |
| Reassign owner | Ownership updated successfully. |
| Send reminder | Reminder sent and logged to communication history. |
| Confirm closure | Application marked Ready for Review successfully. |

---

## 28. Appendix D — Accessibility and Usability Notes

- All interactive elements should be keyboard reachable in logical tab order.
- Filter chips, badges, and status indicators should not rely on color alone; pair with icon/text.
- Document preview area should provide file name, type, and alternate download link for unsupported formats.
- Validation remarks field should announce required state to assistive technology when non-valid status is selected.
- Modals and drawers should trap focus and return focus to invoking control on close.
- Tables should support sticky headers and screen-reader-friendly column labels.
- Progress bars should expose textual completeness value, e.g., “50% complete”.
- AI-generated text areas should clearly indicate machine-generated origin and editable state.
- Error summaries should appear at top of forms and link to invalid fields.
- Minimum touch target size should be respected for action icons in queue and checklist screens.

---

## 29. Appendix E — Handoff Notes for Frontend Implementation

### Suggested Route Map
| Route | Screen ID | Notes |
|---|---|---|
| `/applications/new` | WF-01 | create flow |
| `/applications` | WF-02 | queue/triage list |
| `/applications/:id/checklist` | WF-03 | primary workbench |
| `/applications/:id/board` | WF-04 | alternate progress visualization |
| `/applications/:id/assignment` | WF-05 | modal or page based on shell design |
| `/applications/:id/status` | WF-06 | analytics/status timeline |
| `/applications/:id/documents/:documentId/validate` | WF-07 | validator workspace |
| `/applications/:id/reminders` | WF-08 | drawer or panel |
| `/applications/:id/readiness-summary` | WF-09 | reviewer summary |
| `/applications/:id/closure` | WF-10 | preclose/ready confirmation |
| `/reports/loan-doc-tracker` | WF-11 | operational reporting |

### Suggested Shared UI Components
- AppHeader
- FilterBar
- DataTable
- StatusBadge
- CompletenessBar
- TimelinePanel
- DocumentCard
- DocumentPreviewPane
- AssignmentDrawer
- ValidationDecisionPanel
- AiContentBanner
- AiDraftEditor
- SummaryCard
- ConfirmationModal
- ExportMenu

### Frontend State Concerns
- Preserve unsaved filters in query params where practical.
- Use optimistic refresh only for non-destructive actions; confirmation actions should reconcile against server response.
- Large file upload should show progress and retry affordance.
- AI generation actions should show loading, prompt version, and retry state.
- Role-based action visibility should be resolved from backend authorization response, not hardcoded only in UI.

---

## 30. Sign-Off Checklist

| Area | Check |
|---|---|
| User personas reflected in screens | Yes |
| Primary user journeys covered | Yes |
| Intake, triage, assignment, tracking, validation, reminder, summary, closure, reporting screens included | Yes |
| Screen-level actions mapped to APIs | Yes |
| Audit hook examples included | Yes |
| Business rules reflected in UI states | Yes |
| Accessibility considerations noted | Yes |
| Open questions captured for next pass | Yes |

---

## 31. Final End of Wireframes Deliverable## 32. Appendix F — Suggested Design Tokens

### Color Roles
| Token | Suggested Use |
|---|---|
| `color.bg.default` | app background |
| `color.bg.surface` | cards, panels, modals |
| `color.bg.subtle` | filter bar, secondary sections |
| `color.text.primary` | main content |
| `color.text.secondary` | helper text |
| `color.border.default` | panel and table borders |
| `color.border.focus` | focus ring |
| `color.status.success` | valid, ready, completed |
| `color.status.warning` | pending, partial, aging soon |
| `color.status.danger` | invalid, overdue, blocked |
| `color.status.info` | in review, uploaded, system notices |
| `color.ai.accent` | AI-generated banners and draft areas |

### Spacing Scale
| Token | Value |
|---|---|
| `space.1` | 4px |
| `space.2` | 8px |
| `space.3` | 12px |
| `space.4` | 16px |
| `space.5` | 20px |
| `space.6` | 24px |
| `space.8` | 32px |

### Typography Roles
| Token | Suggested Style |
|---|---|
| `type.pageTitle` | 24–28px semibold |
| `type.sectionTitle` | 18–20px semibold |
| `type.cardTitle` | 16px semibold |
| `type.body` | 14px regular |
| `type.meta` | 12px regular |
| `type.badge` | 12px medium |
| `type.button` | 14px medium |

---

## 33. Appendix G — Responsive Behavior Guidance

### Desktop
- Three-column layouts are acceptable for validator and summary screens.
- Queue and reporting screens should prioritize dense table view.
- Sticky right-side action panels can remain visible while scrolling long document lists.

### Tablet
- Collapse three-column layouts into stacked main content plus bottom sheet/drawer for secondary details.
- Convert some table columns into expandable row details.
- Keep primary actions visible in sticky footer or top action bar.

### Mobile
- Prioritize task completion over information density.
- Use cards instead of full-width data tables where practical.
- Document preview may open as full-screen overlay with download action.
- Filter controls should collapse into a single “Filter & Sort” sheet.
- Secondary metadata should move into accordions.

---

## 34. Appendix H — Empty, Loading, and Error States

### Empty States
| Screen ID | Trigger | Suggested Empty Message |
|---|---|---|
| WF-02 | No applications match filter | No applications match current filters. Clear filters or adjust status/product selections. |
| WF-03 | No documents uploaded yet | No documents received yet. Upload the first document or send a reminder for pending items. |
| WF-04 | No active tasks | No checklist movement right now. All current items are either complete or waiting for customer action. |
| WF-08 | No reminders sent | No reminders have been sent for this application yet. Draft the first reminder now. |
| WF-11 | No rows in selected period | No operational data found for this date range. Try expanding the reporting period. |

### Loading States
- Queue tables: skeleton rows with placeholder badges and progress bars.
- Checklist screen: load summary cards first, then checklist rows, then document preview panel.
- AI draft areas: show “Generating draft…” message with spinner and cancel/retry option.
- Report export: indicate background generation with toast and completion notification.

### Error States
| Context | Message |
|---|---|
| Upload failed | Upload failed. Check file size or format and try again. |
| Reminder generation failed | AI could not generate reminder right now. You can retry or compose manually. |
| Summary generation failed | Readiness summary unavailable temporarily. View raw checklist details or retry. |
| Save validation failed | Validation decision could not be saved. Review fields and retry. |
| Assignment update conflict | Assignment changed by another user. Refresh to view latest owner information. |

---

## 35. Appendix I — Suggested Micro-Interactions

- Animate completeness bar updates on document status changes.
- Highlight newly uploaded document row briefly after successful upload.
- Show inline badge transition when validation changes from Pending Review to Valid/Invalid.
- Provide subtle pulse or dot indicator on applications with unread reminders or recent uploads.
- On successful “Ready for Review” action, show confirmation modal followed by success banner and timeline entry animation.
- Auto-scroll to first invalid form field after failed submission.
- On filter changes, update result counts immediately and debounce server fetches.

---

## 36. Appendix J — Traceability Hooks to Prior Artifacts

| Wireframe Area | Related Functional Requirement Areas |
|---|---|
| WF-01 Intake | Loan Application Intake |
| WF-02 Queue | Application Triage and Prioritization; Missing Document Identification |
| WF-03 Checklist Workbench | Document Checklist Classification; Missing Document Identification; Document Upload and Registration |
| WF-04 Board | Status Tracking and Operational Visibility |
| WF-05 Assignment | Ownership Assignment |
| WF-06 Status Timeline | Status Tracking and Operational Visibility; Auditability |
| WF-07 Validation Workspace | Document Validation |
| WF-08 Reminder Composer | Reminder Communication |
| WF-09 Readiness Summary | Readiness Summary Generation |
| WF-10 Closure Confirmation | Application Readiness Transition |
| WF-11 Reporting | Reporting and Search |

### Screen-to-Core Entities Reference
| Screen ID | Primary Entities |
|---|---|
| WF-01 | Application, Applicant |
| WF-02 | Application, Assignment, Checklist Summary |
| WF-03 | Application, Checklist Item, Document, Validation |
| WF-04 | Application, Checklist Item |
| WF-05 | Application, Assignment, User |
| WF-06 | Application, Audit Event, Status History |
| WF-07 | Document, Validation, Audit Event |
| WF-08 | Reminder, Application, Checklist Item |
| WF-09 | Application, Checklist Summary, AI Summary |
| WF-10 | Application, Status History, Audit Event |
| WF-11 | Application, Checklist Summary, Assignment |

---

## 37. Appendix K — Example UI Test Coverage Anchors

| Screen ID | Critical UI Test |
|---|---|
| WF-01 | Required fields block submission until valid applicant, product, amount, and contact details entered. |
| WF-02 | Filter by owner + completeness + age updates queue results correctly. |
| WF-03 | Uploading a document updates checklist row, completeness bar, and timeline. |
| WF-04 | Drag/drop is disabled if process does not permit direct status movement; explanatory tooltip shown. |
| WF-05 | Reassigning owner writes success state and refreshed assignee chip. |
| WF-06 | Timeline displays newest audit event first and supports actor/date metadata. |
| WF-07 | Selecting Invalid requires remarks before save succeeds. |
| WF-08 | AI draft can be edited before send and sent message appears in history. |
| WF-09 | Reviewer sees AI summary, missing items, and blocker count consistently. |
| WF-10 | Ready for Review confirmation blocked if mandatory checklist items remain unresolved. |
| WF-11 | Export respects current filters and downloaded file contains visible report scope. |

---

## 38. Final Completion Marker

This wireframes deliverable is complete and ready for downstream frontend design, component specification, and implementation planning.