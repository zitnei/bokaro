"""Audio + lyrics upload routes."""

import io
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.logs import AuditLog
from app.models.project import Project, ProjectStatus
from app.models.user import User, UserRole
from app.schemas.project import ProjectOut
from app.services.storage import get_storage

router = APIRouter()

ALLOWED_AUDIO_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}
ALLOWED_AUDIO_MIME = {
    "audio/mpeg",
    "audio/wav",
    "audio/x-wav",
    "audio/mp4",
    "audio/ogg",
    "audio/flac",
}


def _get_owned_project(db: Session, user: User, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id and user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Not your project")
    return project


@router.post(
    "/{project_id}/audio",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_audio(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectOut:
    project = _get_owned_project(db, user, project_id)

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_AUDIO_EXT:
        raise HTTPException(status_code=400, detail=f"Audio extension not allowed: {suffix}")
    if (
        file.content_type
        and file.content_type not in ALLOWED_AUDIO_MIME
        and not file.content_type.startswith("audio/")
    ):
        raise HTTPException(
            status_code=400, detail=f"Audio content_type not allowed: {file.content_type}"
        )

    # Read into memory while enforcing the size limit. 30MB default keeps RAM bounded.
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    buf = bytearray()
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > max_bytes:
            raise HTTPException(
                status_code=413, detail=f"Audio over {settings.MAX_UPLOAD_MB}MB limit"
            )

    storage = get_storage()
    stored = storage.save_audio(project.id, io.BytesIO(bytes(buf)), suffix)

    # Replace any previous audio (best-effort cleanup)
    if project.audio_path:
        storage.delete(project.audio_path)

    project.audio_path = stored.locator
    project.status = ProjectStatus.ready
    db.add(
        AuditLog(
            user_id=user.id,
            action="audio.upload",
            target_type="project",
            target_id=str(project.id),
            metadata_json={"size": stored.size_bytes},
        )
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.post("/{project_id}/lyrics", response_model=ProjectOut)
def upload_lyrics(
    project_id: int,
    lyrics: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectOut:
    project = _get_owned_project(db, user, project_id)
    if len(lyrics) > 20000:
        raise HTTPException(status_code=400, detail="Lyrics too long (max 20000 chars)")
    project.lyrics = lyrics
    db.add(
        AuditLog(
            user_id=user.id,
            action="lyrics.update",
            target_type="project",
            target_id=str(project.id),
        )
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)
