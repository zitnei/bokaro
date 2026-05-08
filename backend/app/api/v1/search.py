"""Full-text-ish search across projects."""

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.project import Project
from app.models.user import User, UserRole
from app.schemas.project import ProjectOut

router = APIRouter()


@router.get("", response_model=List[ProjectOut])
def search(
    q: str = Query(..., min_length=1, max_length=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = 30,
    offset: int = 0,
) -> List[ProjectOut]:
    """Naive ILIKE search restricted to caller's projects (admin sees all)."""
    pattern = f"%{q}%"
    query = db.query(Project).filter(
        or_(
            Project.title.ilike(pattern),
            Project.description.ilike(pattern),
            Project.lyrics.ilike(pattern),
            Project.mood.ilike(pattern),
        )
    )
    if user.role != UserRole.admin:
        query = query.filter(Project.owner_id == user.id)
    rows = query.order_by(Project.updated_at.desc()).offset(offset).limit(min(max(limit, 1), 100)).all()
    return [ProjectOut.model_validate(r) for r in rows]
