from datetime import datetime

from sqlalchemy.orm import Session

from backend.config import UPLOAD_DIR
from backend.models import (
    ApplicationStatus,
    Branch,
    DocumentType,
    LoanProduct,
    User,
    UserRole,
)
from backend.services.checklist import SALARIED_HOME_TYPES


def seed_reference_data(db: Session) -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    if db.query(Branch).count() == 0:
        db.add(
            Branch(
                branch_code="MUM01",
                branch_name="Mumbai Main Branch",
                city="Mumbai",
                active_flag=True,
            )
        )
    if db.query(LoanProduct).count() == 0:
        db.add(
            LoanProduct(
                product_code="HOME_LOAN",
                product_name="Home Loan",
                min_amount=500000,
                max_amount=50000000,
                active_flag=True,
            )
        )
    if db.query(DocumentType).count() == 0:
        mapping = {
            "KYC": "KYC",
            "SALARY_SLIPS": "Salary Slips",
            "BANK_STATEMENTS": "Bank Statements",
            "ADDRESS_PROOF": "Address Proof",
        }
        for code, name in mapping.items():
            db.add(
                DocumentType(
                    type_code=code,
                    type_name=name,
                    mandatory_for_salaried_home=code in SALARIED_HOME_TYPES,
                )
            )
    if db.query(User).count() == 0:
        branch = db.query(Branch).first()
        users = [
            ("LO001", "Asha Patel", "asha@bank.com", UserRole.LOAN_OFFICER),
            ("OP001", "Vikram Singh", "vikram@bank.com", UserRole.OPERATIONS),
            ("RM001", "Priya Nair", "priya@bank.com", UserRole.RELATIONSHIP_MANAGER),
            ("RV001", "Sanjay Mehta", "sanjay@bank.com", UserRole.REVIEWER),
            ("AD001", "Admin User", "admin@bank.com", UserRole.ADMIN),
        ]
        for code, name, email, role in users:
            db.add(
                User(
                    employee_code=code,
                    full_name=name,
                    email=email,
                    role=role,
                    branch_id=branch.id if branch else None,
                    active_flag=True,
                )
            )
    db.commit()