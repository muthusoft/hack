import json
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload

from backend.config import ALLOWED_EXTENSIONS, API_PREFIX, MAX_UPLOAD_BYTES, UPLOAD_DIR
from backend.database import get_db
from backend.deps import get_current_user
from backend.permissions import require_action
from backend.models import (
    AIApprovalStatus,
    AIOutput,
    AIOutputType,
    DocumentFileVersion,
    DocumentSubmission,
    DocumentType,
    DocumentValidation,
    ValidationStatus,
)
from backend.schemas import ValidationIn
from backend.services.audit import log_audit
from backend.services.checklist import get_application, recalculate_completeness
from backend.services.llm import evaluate_document

router = APIRouter(prefix=API_PREFIX, tags=["documents"])


@router.get("/applications/{application_id}/documents")
def list_documents(
    application_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    rows = []
    for sub in app.submissions or []:
        version = sub.versions[-1] if sub.versions else None
        rows.append(
            {
                "submission_id": sub.id,
                "document_type": sub.document_type.type_name,
                "document_type_code": sub.document_type.type_code,
                "file_name": version.original_file_name if version else None,
                "validation_status": sub.latest_validation_status.value,
                "submission_source": sub.submission_source,
                "received_date": sub.received_date.isoformat(),
                "version_no": version.version_no if version else None,
            }
        )
    return {"application_id": application_id, "documents": rows}


@router.post("/applications/{application_id}/documents", status_code=201)
async def register_document(
    application_id: int,
    document_type_id: int = Form(...),
    submission_source: str = Form("Branch Scan"),
    received_date: str = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "upload_document")
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    doc_type = db.query(DocumentType).filter(DocumentType.id == document_type_id).first()
    if not doc_type:
        raise HTTPException(400, "Invalid document type")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type: {ext}")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(400, "File exceeds size limit")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    stored_path = UPLOAD_DIR / stored_name
    stored_path.write_bytes(content)

    recv = datetime.fromisoformat(received_date) if received_date else datetime.utcnow()
    submission = DocumentSubmission(
        application_id=app.id,
        document_type_id=doc_type.id,
        submission_source=submission_source,
        received_date=recv,
        uploaded_by_user_id=user.id,
        latest_validation_status=ValidationStatus.PENDING_REVIEW,
    )
    db.add(submission)
    db.flush()

    version = DocumentFileVersion(
        submission_id=submission.id,
        version_no=1,
        original_file_name=file.filename or stored_name,
        stored_path=str(stored_path),
        file_size_bytes=len(content),
    )
    db.add(version)
    recalculate_completeness(db, app)
    log_audit(
        db,
        action="UPLOAD",
        entity_type="DocumentSubmission",
        actor_user_id=user.id,
        application_id=app.id,
        entity_id=submission.id,
        details=file.filename,
    )
    db.commit()
    return {
        "document_submission_id": submission.id,
        "version_id": version.id,
        "file_name": version.original_file_name,
        "completeness_percent": app.completeness_percent,
    }


@router.post("/documents/{submission_id}/validations", status_code=201)
def validate_document(
    submission_id: int,
    payload: ValidationIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "validate_document")
    submission = (
        db.query(DocumentSubmission)
        .options(
            joinedload(DocumentSubmission.document_type),
            joinedload(DocumentSubmission.versions),
        )
        .filter(DocumentSubmission.id == submission_id)
        .first()
    )
    if not submission:
        raise HTTPException(404, "Document submission not found")
    app = get_application(db, submission.application_id)
    version = submission.versions[-1] if submission.versions else None

    eval_result = None
    if payload.use_llm and not payload.validation_status:
        excerpt = ""
        if version and Path(version.stored_path).exists():
            try:
                raw = Path(version.stored_path).read_bytes()[:2000]
                excerpt = raw.decode("utf-8", errors="ignore")[:500]
            except OSError:
                excerpt = ""
        eval_result = evaluate_document(
            applicant_name=app.applicant.full_name,
            document_type=submission.document_type.type_name,
            file_name=version.original_file_name if version else "unknown",
            employment_type=app.employment_type_code,
            loan_product=app.loan_product.product_name,
            file_excerpt=excerpt,
        )
        status = ValidationStatus(eval_result["validation_status"])
        remarks = eval_result["remarks"]
        rule_json = json.dumps(eval_result.get("rule_outcomes", []))
        used_llm = eval_result.get("model_id") != "fallback-rules"
        db.add(
            AIOutput(
                application_id=app.id,
                output_type=AIOutputType.DOCUMENT_EVALUATION,
                content=json.dumps(eval_result, indent=2),
                recommendation=eval_result.get("recommendation"),
                model_id=eval_result.get("model_id"),
                approval_status=AIApprovalStatus.PENDING_REVIEW,
                submission_id=submission.id,
            )
        )
    else:
        if not payload.validation_status:
            raise HTTPException(400, "validation_status required when use_llm=false")
        status = ValidationStatus(payload.validation_status)
        remarks = payload.remarks or "Manual validation recorded."
        rule_json = None
        used_llm = False

    validation = DocumentValidation(
        submission_id=submission.id,
        version_id=version.id if version else None,
        validation_status=status,
        remarks=remarks,
        rule_outcomes_json=rule_json,
        validated_by_user_id=user.id,
        used_llm=used_llm,
    )
    db.add(validation)
    submission.latest_validation_status = status
    recalculate_completeness(db, app)
    log_audit(
        db,
        action="VALIDATE",
        entity_type="DocumentValidation",
        actor_user_id=user.id,
        application_id=app.id,
        entity_id=submission.id,
        details=status.value,
    )
    db.commit()
    response = {
        "validation_status": status.value,
        "remarks": remarks,
        "used_llm": used_llm,
        "completeness_percent": app.completeness_percent,
        "ready_for_review": app.ready_for_review_flag,
    }
    if eval_result is not None:
        response["llm_evaluation"] = eval_result
    return response