from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.authorization import (
    get_authorized_company_ids,
    require_company_permission,
)
from app.database import get_db
from app.models import Company
from app.schemas.company import CompanyCreate, CompanyRead
from app.security import CurrentAuth, get_current_auth

router = APIRouter(prefix="/companies", tags=["Companies"])


@router.post(
    "",
    response_model=CompanyRead,
    status_code=status.HTTP_201_CREATED,
)
def create_company(
    data: CompanyCreate,
    auth: CurrentAuth = Depends(get_current_auth),
):
    # Tenant creation is deliberately separate from ordinary company administration.
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Company creation requires the trusted provisioning process.",
    )


@router.get("", response_model=list[CompanyRead])
def list_companies(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    company_ids = get_authorized_company_ids(
        db, auth, "company.read"
    )

    statement = (
        select(Company)
        .where(Company.id.in_(company_ids))
        .order_by(Company.name, Company.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/{company_id}", response_model=CompanyRead)
def get_company(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(
        db, auth, company_id, "company.read"
    )

    company = db.get(Company, company_id)

    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    return company
