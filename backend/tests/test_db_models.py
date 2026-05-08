"""Direct model-level tests."""

from app.core.security import hash_password
from app.models.project import Project, ProjectStatus
from app.models.render_job import RenderJob, RenderStatus
from app.models.user import User, UserRole


def test_user_project_relationship(db):
    user = User(
        email="rel@example.com",
        username="rel",
        hashed_password=hash_password("Passw0rd!!"),
        role=UserRole.user,
    )
    db.add(user)
    db.commit()

    p = Project(owner_id=user.id, title="Hello")
    db.add(p)
    db.commit()

    db.refresh(user)
    assert any(proj.id == p.id for proj in user.projects)


def test_render_job_defaults(db):
    user = User(
        email="rj@example.com",
        username="rj",
        hashed_password=hash_password("Passw0rd!!"),
        role=UserRole.user,
    )
    db.add(user)
    db.commit()
    project = Project(owner_id=user.id, title="t", status=ProjectStatus.ready)
    db.add(project)
    db.commit()

    job = RenderJob(project_id=project.id)
    db.add(job)
    db.commit()
    db.refresh(job)
    assert job.status == RenderStatus.queued
    assert job.width == 1080
    assert job.height == 1920
    assert job.fps == 30
