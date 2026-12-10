
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company, CompanyBranch


def create_company(
    session: Session,
    *,
    name: str,
    website_url: str | None = None,
    logo_url: str | None = None,
    description: str | None = None,
) -> Company:
    name = name.strip()
    if not name:
        raise ValueError("Company name cannot be empty.")

    company = Company(
        name=name,
        website_url=website_url,
        logo_url=logo_url,
        description=description,
    )
    session.add(company)

    try:
        session.commit()
        session.refresh(company)
        return company
    except Exception:
        session.rollback()
        raise


def list_companies(session: Session) -> list[Company]:
    return list(
        session.scalars(select(Company).order_by(Company.name)).all()
    )


def get_company(
    session: Session,
    company_id: uuid.UUID,
) -> Company | None:
    return session.get(Company, company_id)


def create_branch(
    session: Session,
    *,
    company_id: uuid.UUID,
    address: str,
    city: str,
    country_code: str,
    branch_name: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
) -> CompanyBranch:
    if session.get(Company, company_id) is None:
        raise LookupError("Company not found.")

    if not address.strip() or not city.strip():
        raise ValueError("Branch address and city are required.")

    if len(country_code.strip()) != 2:
        raise ValueError("Country code must contain two characters.")

    if (latitude is None) != (longitude is None):
        raise ValueError(
            "Latitude and longitude must both be provided or both be empty."
        )

    if latitude is not None and not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    if longitude is not None and not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    branch = CompanyBranch(
        company_id=company_id,
        branch_name=branch_name.strip() if branch_name else None,
        address=address.strip(),
        city=city.strip(),
        country_code=country_code.strip().upper(),
        latitude=latitude,
        longitude=longitude,
    )
    session.add(branch)

    try:
        session.commit()
        session.refresh(branch)
        return branch
    except Exception:
        session.rollback()
        raise


def list_branches(
    session: Session,
    company_id: uuid.UUID,
) -> list[CompanyBranch]:
    query = (
        select(CompanyBranch)
        .where(CompanyBranch.company_id == company_id)
        .order_by(CompanyBranch.city, CompanyBranch.address)
    )
    return list(session.scalars(query).all())
