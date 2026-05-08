"""Render job lifecycle: queue, poll, download."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.logs import AuditLog
from app.models.project import Project, ProjectStatus
from app.models.render_job import RenderJob, RenderStatus
from app.models.user import User, UserRole
from app.schemas.project import RenderIn, RenderJobOut
from app.services.storage import get_storage, is_s3_locator

router = APIRouter()


def _job_with_url(req: Request, job: RenderJob) -> RenderJobOut:
    out = RenderJobOut.model_validate(job)
    if job.status == RenderStatus.success and job.asset:
        out.download_url = str(req.url_for("download_render", job_id=job.id))
    return out


@router.post("", response_model=RenderJobOut, status_code=status.HTTP_201_CREATED)
def create_render(
    payload: RenderIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> RenderJobOut:
    project = db.get(Project, payload.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id and user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Not your project")
    if not project.audio_path:
        raise HTTPException(status_code=400, detail="Project has no uploaded audio")

    job = RenderJob(
        project_id=project.id,
        preset=payload.preset,
        width=payload.width,
        height=payload.height,
        fps=payload.fps,
        status=RenderStatus.queued,
    )
    db.add(job)
    project.status = ProjectStatus.rendering
    db.flush()

    # Defer Celery import so unit tests / type checking don't pull in the broker.
    from app.workers.render_tasks import render_video_task

    async_result = render_video_task.delay(job.id)
    job.celery_task_id = async_result.id

    db.add(
        AuditLog(
            user_id=user.id,
            action="render.queue",
            target_type="render_job",
            target_id=str(job.id),
        )
    )
    db.commit()
    db.refresh(job)
    return _job_with_url(request, job)


@router.get("/{job_id}", response_model=RenderJobOut)
def get_render(
    job_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> RenderJobOut:
    job = db.get(RenderJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Render job not found")
    if job.project.owner_id != user.id and user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Not your job")
    return _job_with_url(request, job)


@router.get("/{job_id}/download", name="download_render")
def download_render(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = db.get(RenderJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Render job not found")
    if job.project.owner_id != user.id and user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Not your job")
    if job.status != RenderStatus.success or not job.asset:
        raise HTTPException(status_code=409, detail=f"Render not ready (status={job.status.value})")

    locator = job.asset.file_path
    filename = f"vocamv_{job.id}.mp4"
    db.add(
        AuditLog(
            user_id=user.id,
            action="render.download",
            target_type="render_job",
            target_id=str(job.id),
        )
    )
    db.commit()

    storage = get_storage()
    presigned = storage.download_url(locator, filename)
    if presigned:
        # S3/R2 — redirect, browser fetches directly (no egress through our app)
        return RedirectResponse(url=presigned, status_code=302)

    # Local — stream from disk
    if is_s3_locator(locator):
        raise HTTPException(status_code=500, detail="S3 locator without signing client")
    path = Path(locator)
    if not path.exists():
        raise HTTPException(status_code=410, detail="File missing on disk")
    return FileResponse(path, media_type=job.asset.mime_type, filename=filename)
