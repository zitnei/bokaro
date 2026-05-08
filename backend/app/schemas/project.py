"""Project / render / analysis schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.project import ProjectStatus
from app.models.render_job import RenderStatus


# --- Project ---
class ProjectIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    mood: str = Field(default="neon", max_length=50)
    lyrics: str = Field(default="", max_length=20000)
    description: str = Field(default="", max_length=1000)


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    mood: Optional[str] = Field(default=None, max_length=50)
    lyrics: Optional[str] = Field(default=None, max_length=20000)
    description: Optional[str] = Field(default=None, max_length=1000)


class ProjectOut(BaseModel):
    id: int
    owner_id: int
    title: str
    mood: str
    lyrics: str
    description: str
    audio_path: Optional[str]
    audio_duration_sec: Optional[float]
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Render ---
class RenderIn(BaseModel):
    project_id: int
    preset: str = Field(default="neon", max_length=50)
    width: int = Field(default=1080, ge=480, le=2160)
    height: int = Field(default=1920, ge=480, le=3840)
    fps: int = Field(default=30, ge=15, le=60)


class RenderJobOut(BaseModel):
    id: int
    project_id: int
    status: RenderStatus
    progress: int
    error: Optional[str]
    preset: str
    width: int
    height: int
    fps: int
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    created_at: datetime
    download_url: Optional[str] = None

    class Config:
        from_attributes = True


# --- Analysis ---
class AnalysisIn(BaseModel):
    project_id: int


class AnalysisOut(BaseModel):
    id: int
    project_id: int
    bpm: Optional[float]
    key: Optional[str]
    energy: Optional[float]
    valence: Optional[float]
    danceability: Optional[float]
    suggested_mood: Optional[str]
    extras: Optional[dict]
    created_at: datetime

    class Config:
        from_attributes = True
