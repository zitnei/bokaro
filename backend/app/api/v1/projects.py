"""Project CRUD."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.logs import AuditLog
from app.models.project import Project, ProjectStatus
from app.models.user import User, UserRole
from app.schemas.project import ProjectIn, ProjectOut, ProjectUpdate

router = APIRouter()


def _get_owned_or_404(db: Session, user: User, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id and user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Not your project")
    return project


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectOut:
    project = Project(
        owner_id=user.id,
        title=payload.title,
        mood=payload.mood,
        lyrics=payload.lyrics,
        description=payload.description,
        status=ProjectStatus.draft,
    )
    db.add(project)
    db.flush()
    db.add(AuditLog(user_id=user.id, action="project.create", target_type="project", target_id=str(project.id)))
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("", response_model=List[ProjectOut])
def list_projects(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = 50,
    offset: int = 0,
) -> List[ProjectOut]:
    limit = min(max(limit, 1), 100)
    q = db.query(Project)
    if user.role != UserRole.admin:
        q = q.filter(Project.owner_id == user.id)
    rows = q.order_by(Project.updated_at.desc()).offset(offset).limit(limit).all()
    return [ProjectOut.model_validate(r) for r in rows]


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectOut:
    project = _get_owned_or_404(db, user, project_id)
    return ProjectOut.model_validate(project)


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectOut:
    project = _get_owned_or_404(db, user, project_id)
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(project, k, v)
    db.add(AuditLog(user_id=user.id, action="project.update", target_type="project", target_id=str(project.id)))
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    project = _get_owned_or_404(db, user, project_id)
    db.delete(project)
    db.add(AuditLog(user_id=user.id, action="project.delete", target_type="project", target_id=str(project_id)))
    db.commit()
