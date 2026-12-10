from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.schemas.tag import TagCreate
from app.services.tag_service import (
    create_tag,
    deactivate_tag,
    list_tags,
)

router = APIRouter(
    prefix="/tags",
    tags=["Tags"],
    dependencies=[Depends(require_admin)],
)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_tag_endpoint(
    payload: TagCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_tag(db, name=payload.name)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("")
def list_tags_endpoint(db: Session = Depends(get_db)):
    return list_tags(db)


@router.patch("/{tag_id}/deactivate")
def deactivate_tag_endpoint(
    tag_id: UUID,
    db: Session = Depends(get_db),
):
    try:
        tag = deactivate_tag(db, tag_id)
        if tag is None:
            raise HTTPException(status_code=404, detail="Tag not found")
        return tag
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc