from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ApplicantIn(BaseModel):
    full_name: str
    mobile_number: str
    email_address: Optional[str] = None
    customer_identifier: Optional[str] = None
    address_line1: str
    address_line2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    country_code: str = "IN"


class ApplicationCreateIn(BaseModel):
    branch_id: int
    loan_product_id: int
    requested_amount: float
    currency_code: str = "INR"
    employment_type_code: str
    applicant_profile_code: str = "Individual"
    intake_date: datetime
    applicant: ApplicantIn


class ChecklistItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    document_type_code: str
    document_type_name: str
    mandatory_flag: bool
    required_count: int
    received_count: int
    status: str


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    application_ref_no: str
    applicant_name: str
    loan_product_name: str
    branch_name: str
    requested_amount: float
    currency_code: str
    employment_type_code: str
    current_status: str
    completeness_percent: int
    pending_document_count: int
    ready_for_review_flag: bool
    owner_name: Optional[str] = None
    rm_name: Optional[str] = None
    intake_date: datetime
    closure_outcome: Optional[str] = None


class DocumentSubmissionOut(BaseModel):
    id: int
    document_type_name: str
    document_type_code: str
    file_name: str
    validation_status: str
    submission_source: str
    received_date: datetime
    version_no: int = 1


class ApplicationDetailOut(ApplicationOut):
    applicant: ApplicantIn
    checklist_items: list[ChecklistItemOut] = []
    document_submissions: list[DocumentSubmissionOut] = []
    allowed_status_transitions: list[str] = []


class AssignmentIn(BaseModel):
    owner_user_id: int
    rm_user_id: Optional[int] = None
    assignment_reason: Optional[str] = None
    reassignment_reason: Optional[str] = None


class StatusTransitionIn(BaseModel):
    target_status: str
    reason: Optional[str] = None


class ValidationIn(BaseModel):
    validation_status: Optional[str] = None
    remarks: Optional[str] = None
    use_llm: bool = True


class ClosureIn(BaseModel):
    closure_outcome: str
    closure_reason: str
    closure_date: Optional[datetime] = None


class AIApprovalIn(BaseModel):
    decision: str
    reviewer_comments: Optional[str] = None


class AIOutputOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    output_type: str
    content: str
    recommendation: Optional[str] = None
    approval_status: str
    model_id: Optional[str] = None
    created_at: datetime


class ReminderDraftIn(BaseModel):
    channel: str = "Email"
    language: str = "English"
    due_date: Optional[str] = None
    custom_instructions: Optional[str] = None


class ReportSummaryOut(BaseModel):
    total_applications: int
    ready_for_review_count: int
    documents_pending_count: int
    closed_count: int = 0
    average_completeness: float
    overdue_tasks: int


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    role: str


class ReferenceDataOut(BaseModel):
    branches: list[dict]
    products: list[dict]
    users: list[UserOut]
    document_types: list[dict]
    workflow: dict = {}