"""Audio analysis routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.analysis import Analysis
from app.models.project import Project
from app.models.user import User, UserRole
from app.schemas.project import AnalysisIn, AnalysisOut
from app.services.audio_analyzer import analyze_audio_file

router = APIRouter()


@router.post("", response_model=AnalysisOut)
def run_analysis(
    payload: AnalysisIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AnalysisOut:
    project = db.get(Project, payload.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id and user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Not your project")
    if not project.audio_path:
        raise HTTPException(status_code=400, detail="Project has no audio uploaded")

    result = analyze_audio_file(project.audio_path)

    analysis = Analysis(
        project_id=project.id,
        bpm=result["bpm"],
        key=result["key"],
        energy=result["energy"],
        valence=result["valence"],
        danceability=result["danceability"],
        suggested_mood=result["suggested_mood"],
        extras={"waveform": result["waveform"], "duration": result["duration"]},
    )
    if result["duration"] and not project.audio_duration_sec:
        project.audio_duration_sec = float(result["duration"])
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return AnalysisOut.model_validate(analysis)


@router.get("/{analysis_id}", response_model=AnalysisOut)
def get_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AnalysisOut:
    a = db.get(Analysis, analysis_id)
    if not a:
        raise HTTPException(status_code=404, detail="Analysis not found")
    if a.project.owner_id != user.id and user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Not your analysis")
    return AnalysisOut.model_validate(a)
