"""Celery task that renders an MV for a given RenderJob row."""

import hashlib
import logging
import traceback
from datetime import datetime, timezone
from pathlib import Path

from celery.utils.log import get_task_logger

from app.core.config import settings
from app.core.database import db_session
from app.models.logs import ErrorLog
from app.models.project import ProjectStatus
from app.models.render_job import RenderJob, RenderStatus, RenderedAsset
from app.services.storage import get_storage, is_s3_locator
from app.services.video_renderer import RenderOptions, render_mv
from app.workers.celery_app import celery_app


logger = get_task_logger(__name__)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@celery_app.task(name="render_video", bind=True, max_retries=0)
def render_video_task(self, job_id: int) -> dict:
    logger.info("render_video_task start job=%s", job_id)
    storage = get_storage()

    with db_session() as db:
        job: RenderJob | None = db.get(RenderJob, job_id)
        if not job:
            return {"ok": False, "error": "job not found"}

        project = job.project
        if not project or not project.audio_path:
            job.status = RenderStatus.failed
            job.error = "audio not present"
            if project:
                project.status = ProjectStatus.failed
            db.add(ErrorLog(level="ERROR", source="render", message=f"job {job_id}: missing audio"))
            return {"ok": False, "error": "missing audio"}

        job.status = RenderStatus.running
        job.started_at = datetime.now(timezone.utc)
        job.progress = 1
        audio_locator = project.audio_path
        title = project.title
        lyrics = project.lyrics
        mood = project.mood or job.preset
        width = job.width
        height = job.height
        fps = job.fps

    # Pull audio to local disk if it lives on S3
    audio_local: Path = storage.localize(audio_locator)
    audio_was_temp = is_s3_locator(audio_locator)

    # Render to a per-job temp file, then upload via storage service.
    tmp_root = Path(settings.STORAGE_DIR) / "temp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    out_local = tmp_root / f"job_{job_id}.mp4"

    def _progress(pct: int) -> None:
        try:
            with db_session() as db:
                row = db.get(RenderJob, job_id)
                if row:
                    row.progress = max(row.progress, min(int(pct), 99))
        except Exception:
            logger.exception("progress write failed")

    try:
        opts = RenderOptions(
            audio_path=str(audio_local),
            output_path=str(out_local),
            title=title,
            lyrics=lyrics,
            mood=mood,
            width=width,
            height=height,
            fps=fps,
        )
        result = render_mv(opts, progress=_progress)
        digest = _sha256(out_local) if out_local.exists() else None

        stored = storage.save_render(job_id, out_local)

        with db_session() as db:
            row = db.get(RenderJob, job_id)
            if not row:
                return {"ok": False, "error": "job vanished"}
            row.status = RenderStatus.success
            row.progress = 100
            row.finished_at = datetime.now(timezone.utc)
            asset = RenderedAsset(
                job_id=row.id,
                file_path=stored.locator,
                file_size_bytes=stored.size_bytes,
                duration_sec=float(result.duration_sec),
                mime_type="video/mp4",
                sha256=digest,
            )
            db.add(asset)
            if row.project:
                row.project.status = ProjectStatus.done
        logger.info("render_video_task success job=%s size=%s", job_id, stored.size_bytes)
        return {"ok": True, "size": stored.size_bytes}
    except Exception as exc:
        tb = traceback.format_exc()
        logger.error("render_video_task failed job=%s err=%s", job_id, exc)
        with db_session() as db:
            row = db.get(RenderJob, job_id)
            if row:
                row.status = RenderStatus.failed
                row.error = str(exc)[:2000]
                row.finished_at = datetime.now(timezone.utc)
                if row.project:
                    row.project.status = ProjectStatus.failed
            db.add(
                ErrorLog(
                    level="ERROR",
                    source="render",
                    message=f"render job {job_id} failed: {exc}",
                    stack=tb,
                    context={"job_id": job_id},
                )
            )
        return {"ok": False, "error": str(exc)}
    finally:
        out_local.unlink(missing_ok=True)
        if audio_was_temp:
            audio_local.unlink(missing_ok=True)
