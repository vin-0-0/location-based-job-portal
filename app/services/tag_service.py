
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tag import Tag


def slugify(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", value.lower())
    return re.sub(r"-+", "-", value).strip("-")


def create_tag(session: Session, *, name: str) -> Tag:
    name = name.strip()

    if not name:
        raise ValueError("Tag name cannot be empty.")

    slug = slugify(name)

    if not slug:
        raise ValueError("Tag name must contain letters or numbers.")

    existing = session.scalar(
        select(Tag).where(Tag.slug == slug)
    )
    if existing is not None:
        raise ValueError(f"Tag '{slug}' already exists.")

    tag = Tag(name=name, slug=slug)
    session.add(tag)

    try:
        session.commit()
        session.refresh(tag)
        return tag
    except Exception:
        session.rollback()
        raise


def list_tags(
    session: Session,
    *,
    active_only: bool = True,
) -> list[Tag]:
    query = select(Tag).order_by(Tag.name)

    if active_only:
        query = query.where(Tag.is_active.is_(True))

    return list(session.scalars(query).all())


def deactivate_tag(session: Session, tag_id) -> Tag:
    tag = session.get(Tag, tag_id)

    if tag is None:
        raise LookupError("Tag not found.")

    # Keep the tag and historical associations; simply hide it
    # from normal tag selection.
    tag.is_active = False

    try:
        session.commit()
        session.refresh(tag)
        return tag
    except Exception:
        session.rollback()
        raise
