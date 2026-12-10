from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from uuid import UUID

from fastapi import Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.tag import Tag, JobTag
from app.schemas.job import JobTagAssignment
from app.api.deps import get_db, require_admin





from app.api.deps import get_db, require_admin
from app.schemas.job import JobCreate, JobUpdate
from app.services.job_service import (
    archive_job,
    create_job,
    set_job_published,
    update_job,
)

router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"],
    dependencies=[Depends(require_admin)],
)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_job_endpoint(
    payload: JobCreate,
    db: Session = Depends(get_db),
):
    try:
        job = create_job(db, **payload.model_dump())
        return {"id": str(job.id), "message": "Job created"}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/{job_id}")
def update_job_endpoint(
    job_id: UUID,
    payload: JobUpdate,
    db: Session = Depends(get_db),
):
    try:
        job = update_job(
            db,
            job_id,
            **payload.model_dump(exclude_unset=True),
        )
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return {"id": str(job.id), "message": "Job updated"}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{job_id}/publish")
def publish_job_endpoint(
    job_id: UUID,
    db: Session = Depends(get_db),
):
    #job = set_job_published(db, job_id, True)
    job = set_job_published(db, job_id, published=True)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"id": str(job.id), "is_published": True}


@router.post("/{job_id}/unpublish")
def unpublish_job_endpoint(
    job_id: UUID,
    db: Session = Depends(get_db),
):
    #job = set_job_published(db, job_id, False)
    job = set_job_published(db, job_id, published=False)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"id": str(job.id), "is_published": False}


@router.delete("/{job_id}")
def archive_job_endpoint(
    job_id: UUID,
    db: Session = Depends(get_db),
):
    try:
        archive_job(
            db,
            job_id,
            archive_reason="admin_removed",
        )
        return {"id": str(job_id), "message": "Job archived and removed"}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc




@router.put("/{job_id}/tags")
def assign_job_tags(
    job_id: UUID,
    payload: JobTagAssignment,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    # Confirm that the job exists.
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    # Remove duplicate IDs from the request.
    tag_ids = list(dict.fromkeys(payload.tag_ids))

    # Check that all requested tags exist and are active.
    if tag_ids:
        tags = db.scalars(
            select(Tag).where(
                Tag.id.in_(tag_ids),
                Tag.is_active.is_(True),
            )
        ).all()

        if len(tags) != len(tag_ids):
            raise HTTPException(
                status_code=400,
                detail="One or more tag IDs are invalid or inactive",
            )

    try:
        # Replace the job's existing tag assignments.
        db.execute(
            delete(JobTag).where(JobTag.job_id == job_id)
        )

        for tag_id in tag_ids:
            db.add(JobTag(job_id=job_id, tag_id=tag_id))

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "job_id": str(job_id),
        "tag_ids": [str(tag_id) for tag_id in tag_ids],
        "message": "Job tags updated successfully",
    }