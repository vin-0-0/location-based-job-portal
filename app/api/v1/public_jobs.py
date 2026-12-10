from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.company import Company, CompanyBranch
from app.models.job import Job, JobBranchAssignment
from app.models.tag import Tag, JobTag

router = APIRouter(
    prefix="/public/jobs",
    tags=["Public Jobs"],
)


def job_to_dict(db: Session, job: Job, company: Company) -> dict:
    """Build the public response for one published job."""

    branches = (
        db.query(CompanyBranch)
        .join(
            JobBranchAssignment,
            JobBranchAssignment.branch_id == CompanyBranch.id,
        )
        .filter(JobBranchAssignment.job_id == job.id)
        .all()
    )

    tags = (
        db.query(Tag)
        .join(JobTag, JobTag.tag_id == Tag.id)
        .filter(
            JobTag.job_id == job.id,
            Tag.is_active.is_(True),
        )
        .all()
    )

    return {
        "id": str(job.id),
        "title": job.title,
        "description": job.description,
        "employment_type": job.employment_type,
        "work_mode": job.work_mode,
        "external_url": job.external_url,
        "application_url": job.application_url,
        "posted_at": job.posted_at,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "salary_currency": job.salary_currency,
        "company": {
            "id": str(company.id),
            "name": company.name,
            "logo_url": company.logo_url,
        },
        "branches": [
            {
                "id": str(branch.id),
                "branch_name": branch.branch_name,
                "address": branch.address,
                "city": branch.city,
                "country_code": branch.country_code,
                "latitude": branch.latitude,
                "longitude": branch.longitude,
            }
            for branch in branches
        ],
        "tags": [
            {
                "id": str(tag.id),
                "name": tag.name,
                "slug": tag.slug,
            }
            for tag in tags
        ],
    }


@router.get("")
def list_public_jobs(
    city: str | None = None,
    tag: str | None = None,
    employment_type: str | None = None,
    work_mode: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    # The public API must never return unpublished jobs.
    query = (
        db.query(Job, Company)
        .join(Company, Job.company_id == Company.id)
        .filter(Job.is_published.is_(True))
    )

    if city:
        query = (
            query.join(
                JobBranchAssignment,
                JobBranchAssignment.job_id == Job.id,
            )
            .join(
                CompanyBranch,
                CompanyBranch.id == JobBranchAssignment.branch_id,
            )
            .filter(CompanyBranch.city.ilike(city.strip()))
        )

    if tag:
        query = (
            query.join(JobTag, JobTag.job_id == Job.id)
            .join(Tag, Tag.id == JobTag.tag_id)
            .filter(
                Tag.is_active.is_(True),
                Tag.slug == tag.strip().lower(),
            )
        )

    if employment_type:
        query = query.filter(Job.employment_type == employment_type)

    if work_mode:
        query = query.filter(Job.work_mode == work_mode)

    # A job may have multiple branches or matching tags.
    # distinct() prevents duplicate jobs in the result.
    rows = (
        query.distinct()
        .order_by(Job.posted_at.desc().nullslast(), Job.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "items": [
            job_to_dict(db, job, company)
            for job, company in rows
        ],
        "limit": limit,
        "offset": offset,
    }


@router.get("/{job_id}")
def get_public_job(
    job_id: UUID,
    db: Session = Depends(get_db),
):
    result = (
        db.query(Job, Company)
        .join(Company, Job.company_id == Company.id)
        .filter(
            Job.id == job_id,
            Job.is_published.is_(True),
        )
        .first()
    )

    if result is None:
        raise HTTPException(status_code=404, detail="Job not found")

    job, company = result
    return job_to_dict(db, job, company)