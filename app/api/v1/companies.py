from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.schemas.company import BranchCreate, CompanyCreate
from app.services.company_service import (
    create_branch,
    create_company,
    get_company,
    list_branches,
    list_companies,
)

router = APIRouter(
    prefix="/companies",
    tags=["Companies"],
    dependencies=[Depends(require_admin)],
)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_company_endpoint(
    payload: CompanyCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_company(db, **payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("")
def list_companies_endpoint(db: Session = Depends(get_db)):
    return list_companies(db)


@router.get("/{company_id}")
def get_company_endpoint(
    company_id: UUID,
    db: Session = Depends(get_db),
):
    company = get_company(db, company_id)
    if company is None:
        raise HTTPException(status_code=404, detail="Company not found")
    return company


@router.post(
    "/{company_id}/branches",
    status_code=status.HTTP_201_CREATED,
)
def create_branch_endpoint(
    company_id: UUID,
    payload: BranchCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_branch(
            db,
            company_id=company_id,
            **payload.model_dump(),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{company_id}/branches")
def list_branches_endpoint(
    company_id: UUID,
    db: Session = Depends(get_db),
):
    return list_branches(db, company_id)