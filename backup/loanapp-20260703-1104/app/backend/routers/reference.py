from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.config import API_PREFIX
from backend.database import get_db
from backend.models import Branch, DocumentType, LoanProduct, User
from backend.permissions import workflow_payload
from backend.schemas import ReferenceDataOut, UserOut

router = APIRouter(prefix=API_PREFIX, tags=["reference"])


@router.get("/reference-data", response_model=ReferenceDataOut)
def reference_data(db: Session = Depends(get_db)):
    return ReferenceDataOut(
        branches=[
            {"id": b.id, "branch_code": b.branch_code, "branch_name": b.branch_name}
            for b in db.query(Branch).filter(Branch.active_flag.is_(True)).all()
        ],
        products=[
            {"id": p.id, "product_code": p.product_code, "product_name": p.product_name}
            for p in db.query(LoanProduct).filter(LoanProduct.active_flag.is_(True)).all()
        ],
        users=[UserOut.model_validate(u) for u in db.query(User).filter(User.active_flag.is_(True)).all()],
        document_types=[
            {"id": d.id, "type_code": d.type_code, "type_name": d.type_name}
            for d in db.query(DocumentType).all()
        ],
        workflow=workflow_payload(),
    )