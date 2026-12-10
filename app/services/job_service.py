
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.job import Job, JobArchive, JobBranchAssignment
from app.models.tag import JobTag




from decimal import Decimal

from app.models.company import Company, CompanyBranch
from app.models.job import Job, JobBranchAssignment
from app.models.job_source import JobSource
from app.models.tag import Tag, JobTag







def list_jobs(
    session: Session,
    *,
    published_only: bool = False,
    limit: int = 100,
    offset: int = 0,
) -> list[Job]:
    """List jobs, optionally restricting results to published jobs."""
    query = select(Job).order_by(Job.created_at.desc())

    if published_only:
        query = query.where(Job.is_published.is_(True))

    query = query.limit(min(max(limit, 1), 500))
    query = query.offset(max(offset, 0))

    return list(session.scalars(query).all())


def get_job(session: Session, job_id: uuid.UUID) -> Job | None:
    """Return a job by its ID, or None if it does not exist."""
    return session.get(Job, job_id)


def set_job_published(
    session: Session,
    job_id: uuid.UUID,
    *,
    published: bool,
) -> Job:
    """Allow the administrator to publish or unpublish a job."""
    job = session.get(Job, job_id)

    if job is None:
        raise LookupError("Job not found.")

    job.is_published = published

    try:
        session.commit()
        session.refresh(job)
        return job
    except Exception:
        session.rollback()
        raise


def archive_job(
    session: Session,
    job_id: uuid.UUID,
    *,
    reason: str = "admin_removed",
) -> JobArchive:
    """
    Preserve a job and its related details in jobs_archive,
    then delete the live job in the same database transaction.
    """
    job = session.scalar(
        select(Job)
        .where(Job.id == job_id)
        .options(
            selectinload(Job.company),
            selectinload(Job.branch_assignments).selectinload(
                JobBranchAssignment.branch
            ),
            selectinload(Job.tag_links).selectinload(JobTag.tag),
            selectinload(Job.sources),
        )
    )

    if job is None:
        raise LookupError("Job not found.")

    # Build a historical snapshot before deleting live records.
    snapshot = {
        "job": {
            "id": str(job.id),
            "company_id": str(job.company_id),
            "title": job.title,
            "description": job.description,
            "external_url": job.external_url,
            "application_url": job.application_url,
            "employment_type": job.employment_type,
            "work_mode": job.work_mode,
            "salary_min": (
                str(job.salary_min)
                if job.salary_min is not None else None
            ),
            "salary_max": (
                str(job.salary_max)
                if job.salary_max is not None else None
            ),
            "salary_currency": job.salary_currency,
            "posted_at": (
                job.posted_at.isoformat()
                if job.posted_at else None
            ),
            "is_published": job.is_published,
            "created_at": (
                job.created_at.isoformat()
                if job.created_at else None
            ),
        },
        "company": {
            "id": str(job.company.id),
            "name": job.company.name,
            "website_url": job.company.website_url,
            "logo_url": job.company.logo_url,
        },
        "branches": [
            {
                "id": str(item.branch.id),
                "branch_name": item.branch.branch_name,
                "address": item.branch.address,
                "city": item.branch.city,
                "country_code": item.branch.country_code,
                "latitude": item.branch.latitude,
                "longitude": item.branch.longitude,
            }
            for item in job.branch_assignments
        ],
        "tags": [
            {
                "id": str(item.tag.id),
                "name": item.tag.name,
                "slug": item.tag.slug,
            }
            for item in job.tag_links
        ],
        "sources": [
            {
                "source_name": source.source_name,
                "source_url": source.source_url,
                "collected_at": (
                    source.collected_at.isoformat()
                    if source.collected_at else None
                ),
            }
            for source in job.sources
        ],
    }

    archive = JobArchive(
        original_job_id=job.id,
        company_id=job.company_id,
        company_name=job.company.name,
        title=job.title,
        external_url=job.external_url,
        application_url=job.application_url,
        posted_at=job.posted_at,
        original_created_at=job.created_at,
        archived_at=datetime.now(timezone.utc),
        archive_reason=reason,
        snapshot=snapshot,
    )

    try:
        # First persist the archive record.
        session.add(archive)
        session.flush()

        # Delete the live job. Its live relationship records are
        # configured to cascade-delete with it.
        session.delete(job)

        # Archive insert and live deletion commit together.
        session.commit()
        session.refresh(archive)

        return archive

    except Exception:
        session.rollback()
        raise





def create_job(
    session: Session,
    *,
    company_id: uuid.UUID,
    title: str,
    external_url: str,
    application_url: str | None = None,
    description: str | None = None,
    employment_type: str | None = None,
    work_mode: str | None = None,
    salary_min: Decimal | None = None,
    salary_max: Decimal | None = None,
    salary_currency: str | None = None,
    posted_at: datetime | None = None,
    branch_ids: list[uuid.UUID] | None = None,
    tag_ids: list[uuid.UUID] | None = None,
    source_name: str | None = None,
    source_url: str | None = None,
    is_published: bool = False,
) -> Job:
    if session.get(Company, company_id) is None:
        raise LookupError("Company not found.")

    title = title.strip()
    if not title:
        raise ValueError("Job title cannot be empty.")

    if salary_min is not None and salary_min < 0:
        raise ValueError("Minimum salary cannot be negative.")

    if salary_max is not None and salary_max < 0:
        raise ValueError("Maximum salary cannot be negative.")

    if (
        salary_min is not None
        and salary_max is not None
        and salary_max < salary_min
    ):
        raise ValueError("Maximum salary cannot be below minimum salary.")

    branch_ids = list(dict.fromkeys(branch_ids or []))
    tag_ids = list(dict.fromkeys(tag_ids or []))

    branches = []
    if branch_ids:
        branches = list(
            session.scalars(
                select(CompanyBranch).where(
                    CompanyBranch.id.in_(branch_ids)
                )
            ).all()
        )

        if len(branches) != len(branch_ids):
            raise LookupError("One or more branches were not found.")

        if any(b.company_id != company_id for b in branches):
            raise ValueError(
                "Every assigned branch must belong to the job's company."
            )

    if tag_ids:
        tags = list(
            session.scalars(
                select(Tag).where(Tag.id.in_(tag_ids))
            ).all()
        )

        if len(tags) != len(tag_ids):
            raise LookupError("One or more tags were not found.")

        if any(not tag.is_active for tag in tags):
            raise ValueError("Inactive tags cannot be assigned to a new job.")

    job = Job(
        company_id=company_id,
        title=title,
        external_url=str(external_url),
        application_url=(
            str(application_url) if application_url else None
        ),
        description=description,
        employment_type=employment_type,
        work_mode=work_mode,
        salary_min=salary_min,
        salary_max=salary_max,
        salary_currency=(
            salary_currency.upper() if salary_currency else None
        ),
        posted_at=posted_at,
        is_published=is_published,
    )

    try:
        session.add(job)
        session.flush()

        for branch in branches:
            session.add(
                JobBranchAssignment(
                    job_id=job.id,
                    branch_id=branch.id,
                )
            )

        for tag_id in tag_ids:
            session.add(JobTag(job_id=job.id, tag_id=tag_id))

        if source_name:
            session.add(
                JobSource(
                    job_id=job.id,
                    source_name=source_name.strip(),
                    source_url=source_url,
                )
            )

        session.commit()
        session.refresh(job)
        return job

    except Exception:
        session.rollback()
        raise


def update_job(
    session: Session,
    job_id: uuid.UUID,
    *,
    changes: dict,
) -> Job:
    job = session.get(Job, job_id)

    if job is None:
        raise LookupError("Job not found.")

    allowed_fields = {
        "title",
        "description",
        "external_url",
        "application_url",
        "employment_type",
        "work_mode",
        "salary_min",
        "salary_max",
        "salary_currency",
        "posted_at",
    }

    for field, value in changes.items():
        if field not in allowed_fields:
            continue

        if field == "title" and value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Job title cannot be empty.")

        if field in {"external_url", "application_url"} and value is not None:
            value = str(value)

        if field == "salary_currency" and value:
            value = value.upper()

        setattr(job, field, value)

    if job.salary_min is not None and job.salary_min < 0:
        raise ValueError("Minimum salary cannot be negative.")

    if job.salary_max is not None and job.salary_max < 0:
        raise ValueError("Maximum salary cannot be negative.")

    if (
        job.salary_min is not None
        and job.salary_max is not None
        and job.salary_max < job.salary_min
    ):
        raise ValueError("Maximum salary cannot be below minimum salary.")

    try:
        session.commit()
        session.refresh(job)
        return job
    except Exception:
        session.rollback()
        raise
