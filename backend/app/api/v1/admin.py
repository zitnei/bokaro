"""Admin-only endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin
from app.models.logs import ApiTimingLog, AuditLog, ErrorLog
from app.models.payment import Payment
from app.models.project import Project
from app.models.render_job import RenderJob
from app.models.user import User
from app.schemas.admin import (
    AdminLogList,
    AdminLogRow,
    AdminPaymentList,
    AdminPaymentRow,
    AdminProjectList,
    AdminProjectRow,
    AdminRenderList,
    AdminRenderRow,
    AdminUserList,
    AdminUserRow,
    PageOut,
    SlowApiList,
    SlowApiRow,
)

router = APIRouter()


def _paginate(query, page: int, limit: int):
    page = max(page, 1)
    limit = min(max(limit, 1), 200)
    total = query.with_entities(func.count()).order_by(None).scalar()
    rows = query.offset((page - 1) * limit).limit(limit).all()
    return rows, PageOut(total=total or 0, page=page, limit=limit)


@router.get("/users", response_model=AdminUserList)
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
) -> AdminUserList:
    project_count_subq = (
        db.query(Project.owner_id, func.count(Project.id).label("c"))
        .group_by(Project.owner_id)
        .subquery()
    )
    base = (
        db.query(User, func.coalesce(project_count_subq.c.c, 0))
        .outerjoin(project_count_subq, project_count_subq.c.owner_id == User.id)
        .order_by(desc(User.created_at))
    )

    rows, page_out = _paginate(base, page, limit)
    items = [
        AdminUserRow(
            id=u.id,
            email=u.email,
            username=u.username,
            role=u.role.value,
            is_active=u.is_active,
            created_at=u.created_at,
            project_count=int(c or 0),
        )
        for u, c in rows
    ]
    return AdminUserList(items=items, page=page_out)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_admin),
) -> None:
    if user_id == actor.id:
        raise HTTPException(status_code=400, detail="Admin cannot delete themselves")
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(target)
    db.add(AuditLog(user_id=actor.id, action="admin.user.delete", target_type="user", target_id=str(user_id)))
    db.commit()


@router.get("/projects", response_model=AdminProjectList)
def list_projects(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
) -> AdminProjectList:
    base = (
        db.query(Project, User.username)
        .outerjoin(User, User.id == Project.owner_id)
        .order_by(desc(Project.created_at))
    )
    rows, page_out = _paginate(base, page, limit)
    items = [
        AdminProjectRow(
            id=p.id,
            title=p.title,
            owner_id=p.owner_id,
            owner_username=username,
            status=p.status.value,
            created_at=p.created_at,
        )
        for p, username in rows
    ]
    return AdminProjectList(items=items, page=page_out)


@router.get("/renders", response_model=AdminRenderList)
def list_renders(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
) -> AdminRenderList:
    base = db.query(RenderJob).order_by(desc(RenderJob.created_at))
    rows, page_out = _paginate(base, page, limit)
    items = [
        AdminRenderRow(
            id=r.id,
            project_id=r.project_id,
            status=r.status.value,
            progress=r.progress,
            preset=r.preset,
            created_at=r.created_at,
            finished_at=r.finished_at,
        )
        for r in rows
    ]
    return AdminRenderList(items=items, page=page_out)


@router.get("/logs", response_model=AdminLogList)
def list_logs(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    level: str | None = Query(None),
) -> AdminLogList:
    base = db.query(ErrorLog).order_by(desc(ErrorLog.created_at))
    if level:
        base = base.filter(ErrorLog.level == level.upper())
    rows, page_out = _paginate(base, page, limit)
    items = [
        AdminLogRow(
            id=r.id,
            request_id=r.request_id,
            level=r.level,
            source=r.source,
            message=r.message,
            created_at=r.created_at,
        )
        for r in rows
    ]
    return AdminLogList(items=items, page=page_out)


@router.get("/payments", response_model=AdminPaymentList)
def list_payments(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
) -> AdminPaymentList:
    base = db.query(Payment).order_by(desc(Payment.created_at))
    rows, page_out = _paginate(base, page, limit)
    items = [
        AdminPaymentRow(
            id=p.id,
            user_id=p.user_id,
            plan=p.plan,
            amount_cents=p.amount_cents,
            currency=p.currency,
            status=p.status.value,
            created_at=p.created_at,
        )
        for p in rows
    ]
    return AdminPaymentList(items=items, page=page_out)


@router.get("/slow-apis", response_model=SlowApiList)
def slow_apis(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
    limit: int = Query(20, ge=1, le=100),
) -> SlowApiList:
    rows = (
        db.query(
            ApiTimingLog.path,
            ApiTimingLog.method,
            func.avg(ApiTimingLog.duration_ms).label("avg_ms"),
            func.max(ApiTimingLog.duration_ms).label("max_ms"),
            func.count(ApiTimingLog.id).label("count"),
        )
        .group_by(ApiTimingLog.path, ApiTimingLog.method)
        .order_by(desc("avg_ms"))
        .limit(limit)
        .all()
    )
    return SlowApiList(
        items=[
            SlowApiRow(
                path=r.path,
                method=r.method,
                avg_ms=float(r.avg_ms or 0),
                max_ms=int(r.max_ms or 0),
                count=int(r.count or 0),
            )
            for r in rows
        ]
    )
