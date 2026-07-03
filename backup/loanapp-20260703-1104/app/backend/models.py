"""Domain models for retail loan document validation tracker."""
from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class UserRole(str, enum.Enum):
    LOAN_OFFICER = "Loan Officer"
    OPERATIONS = "Operations User"
    RELATIONSHIP_MANAGER = "Relationship Manager"
    REVIEWER = "Reviewer"
    SUPERVISOR = "Supervisor"
    ADMIN = "Admin"


class ApplicationStatus(str, enum.Enum):
    DRAFT = "Draft"
    DOCUMENTS_PENDING = "Documents Pending"
    UNDER_VALIDATION = "Under Validation"
    AWAITING_CUSTOMER = "Awaiting Customer Response"
    READY_FOR_REVIEW = "Ready for Review"
    SENT_FOR_REVIEW = "Sent for Review"
    CLOSED = "Closed"
    CANCELLED = "Cancelled"


class ValidationStatus(str, enum.Enum):
    PENDING_REVIEW = "Pending Review"
    VALID = "Valid"
    INVALID = "Invalid"
    RESUBMISSION_REQUIRED = "Re-Submission Required"


class ChecklistItemStatus(str, enum.Enum):
    MISSING = "Missing"
    RECEIVED = "Received"
    PENDING_REVIEW = "Pending Review"
    VALID = "Valid"
    INVALID = "Invalid"
    WAIVED = "Waived"


class AIOutputType(str, enum.Enum):
    REMINDER_DRAFT = "Reminder Draft"
    READINESS_SUMMARY = "Readiness Summary"
    DOCUMENT_EVALUATION = "Document Evaluation"
    MISSING_DOCUMENT_CHECK = "Missing Document Check"


class AIApprovalStatus(str, enum.Enum):
    PENDING_REVIEW = "PendingUserReview"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class ClosureOutcome(str, enum.Enum):
    READY_FOR_REVIEW = "ReadyForReview"
    CANCELLED_BY_CUSTOMER = "CancelledByCustomer"
    REJECTED_PRESCREEN = "RejectedAtPreScreen"
    INCOMPLETE_CLOSED = "IncompleteClosed"


class Branch(Base):
    __tablename__ = "branches"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    branch_code: Mapped[str] = mapped_column(String(20), unique=True)
    branch_name: Mapped[str] = mapped_column(String(150))
    city: Mapped[str | None] = mapped_column(String(100))
    active_flag: Mapped[bool] = mapped_column(Boolean, default=True)


class LoanProduct(Base):
    __tablename__ = "loan_products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_code: Mapped[str] = mapped_column(String(30), unique=True)
    product_name: Mapped[str] = mapped_column(String(100))
    min_amount: Mapped[float] = mapped_column(Numeric(14, 2))
    max_amount: Mapped[float] = mapped_column(Numeric(14, 2))
    active_flag: Mapped[bool] = mapped_column(Boolean, default=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_code: Mapped[str] = mapped_column(String(50), unique=True)
    full_name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(200), unique=True)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole))
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id"))
    active_flag: Mapped[bool] = mapped_column(Boolean, default=True)


class Applicant(Base):
    __tablename__ = "applicants"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    mobile_number: Mapped[str] = mapped_column(String(20))
    email_address: Mapped[str | None] = mapped_column(String(254))
    customer_identifier: Mapped[str | None] = mapped_column(String(50))
    address_line1: Mapped[str] = mapped_column(String(255))
    address_line2: Mapped[str | None] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(100))
    postal_code: Mapped[str] = mapped_column(String(20))
    country_code: Mapped[str] = mapped_column(String(3), default="IN")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class LoanApplication(Base):
    __tablename__ = "loan_applications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_ref_no: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("applicants.id"))
    loan_product_id: Mapped[int] = mapped_column(ForeignKey("loan_products.id"))
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"))
    requested_amount: Mapped[float] = mapped_column(Numeric(14, 2))
    currency_code: Mapped[str] = mapped_column(String(3), default="INR")
    employment_type_code: Mapped[str] = mapped_column(String(40))
    applicant_profile_code: Mapped[str] = mapped_column(String(40), default="Individual")
    intake_date: Mapped[datetime] = mapped_column(DateTime)
    current_status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus), default=ApplicationStatus.DRAFT
    )
    owner_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    rm_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    completeness_percent: Mapped[int] = mapped_column(Integer, default=0)
    pending_document_count: Mapped[int] = mapped_column(Integer, default=0)
    ready_for_review_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    closure_outcome: Mapped[ClosureOutcome | None] = mapped_column(Enum(ClosureOutcome))
    closure_reason: Mapped[str | None] = mapped_column(Text)
    closure_date: Mapped[datetime | None] = mapped_column(DateTime)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    applicant: Mapped[Applicant] = relationship("Applicant")
    loan_product: Mapped[LoanProduct] = relationship("LoanProduct")
    branch: Mapped[Branch] = relationship("Branch")
    checklist_items: Mapped[list[ApplicationChecklistItem]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    submissions: Mapped[list[DocumentSubmission]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class DocumentType(Base):
    __tablename__ = "document_types"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type_code: Mapped[str] = mapped_column(String(40), unique=True)
    type_name: Mapped[str] = mapped_column(String(100))
    mandatory_for_salaried_home: Mapped[bool] = mapped_column(Boolean, default=False)


class ApplicationChecklistItem(Base):
    __tablename__ = "application_checklist_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    document_type_id: Mapped[int] = mapped_column(ForeignKey("document_types.id"))
    mandatory_flag: Mapped[bool] = mapped_column(Boolean, default=True)
    required_count: Mapped[int] = mapped_column(Integer, default=1)
    received_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[ChecklistItemStatus] = mapped_column(
        Enum(ChecklistItemStatus), default=ChecklistItemStatus.MISSING
    )

    application: Mapped[LoanApplication] = relationship(back_populates="checklist_items")
    document_type: Mapped[DocumentType] = relationship("DocumentType")


class DocumentSubmission(Base):
    __tablename__ = "document_submissions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    document_type_id: Mapped[int] = mapped_column(ForeignKey("document_types.id"))
    submission_source: Mapped[str] = mapped_column(String(60), default="Branch Scan")
    received_date: Mapped[datetime] = mapped_column(DateTime)
    uploaded_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    latest_validation_status: Mapped[ValidationStatus] = mapped_column(
        Enum(ValidationStatus), default=ValidationStatus.PENDING_REVIEW
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    application: Mapped[LoanApplication] = relationship(back_populates="submissions")
    document_type: Mapped[DocumentType] = relationship("DocumentType")
    versions: Mapped[list[DocumentFileVersion]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )
    validations: Mapped[list[DocumentValidation]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )


class DocumentFileVersion(Base):
    __tablename__ = "document_file_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("document_submissions.id"))
    version_no: Mapped[int] = mapped_column(Integer, default=1)
    original_file_name: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(500))
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    submission: Mapped[DocumentSubmission] = relationship(back_populates="versions")


class DocumentValidation(Base):
    __tablename__ = "document_validations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("document_submissions.id"))
    version_id: Mapped[int | None] = mapped_column(ForeignKey("document_file_versions.id"))
    validation_status: Mapped[ValidationStatus] = mapped_column(Enum(ValidationStatus))
    remarks: Mapped[str | None] = mapped_column(Text)
    rule_outcomes_json: Mapped[str | None] = mapped_column(Text)
    validated_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    used_llm: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    submission: Mapped[DocumentSubmission] = relationship(back_populates="validations")


class AssignmentHistory(Base):
    __tablename__ = "assignment_history"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    assigned_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    owner_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    rm_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    assignment_reason: Mapped[str | None] = mapped_column(Text)
    reassignment_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class StatusHistory(Base):
    __tablename__ = "status_history"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    from_status: Mapped[str | None] = mapped_column(String(60))
    to_status: Mapped[str] = mapped_column(String(60))
    changed_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    owner_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    priority: Mapped[str] = mapped_column(String(20), default="High")
    due_date: Mapped[datetime | None] = mapped_column(DateTime)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class DocumentWaiver(Base):
    __tablename__ = "document_waivers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    checklist_item_id: Mapped[int] = mapped_column(ForeignKey("application_checklist_items.id"))
    approver_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str] = mapped_column(Text)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class AIOutput(Base):
    __tablename__ = "ai_outputs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    output_type: Mapped[AIOutputType] = mapped_column(Enum(AIOutputType))
    content: Mapped[str] = mapped_column(Text)
    recommendation: Mapped[str | None] = mapped_column(Text)
    model_id: Mapped[str | None] = mapped_column(String(100))
    approval_status: Mapped[AIApprovalStatus] = mapped_column(
        Enum(AIApprovalStatus), default=AIApprovalStatus.PENDING_REVIEW
    )
    reviewer_comments: Mapped[str | None] = mapped_column(Text)
    reviewed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    submission_id: Mapped[int | None] = mapped_column(ForeignKey("document_submissions.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int | None] = mapped_column(ForeignKey("loan_applications.id"))
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(80))
    entity_type: Mapped[str] = mapped_column(String(60))
    entity_id: Mapped[int | None] = mapped_column(Integer)
    details: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())