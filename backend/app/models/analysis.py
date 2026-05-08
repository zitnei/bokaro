"""AI / signal analysis results for a project's audio."""

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)

    bpm: Mapped[float | None] = mapped_column(Float, nullable=True)
    key: Mapped[str | None] = mapped_column(String(20), nullable=True)
    energy: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0..1
    valence: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0..1, mood
    danceability: Mapped[float | None] = mapped_column(Float, nullable=True)
    suggested_mood: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # raw downsampled waveform / beat grid
    extras: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    project = relationship("Project", back_populates="analyses")
