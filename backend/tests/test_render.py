"""Render endpoint tests (worker stubbed in conftest)."""

from pathlib import Path

from app.core.config import settings


def _register_and_token(client, email: str) -> str:
    client.post(
        "/api/auth/register",
        json={"email": email, "username": email.split("@")[0], "password": "Passw0rd!!"},
    )
    r = client.post("/api/auth/login", json={"email_or_username": email, "password": "Passw0rd!!"})
    return r.json()["access_token"]


def _create_project_with_audio(client, h):
    r = client.post("/api/projects", json={"title": "Mini MV", "mood": "neon"}, headers=h)
    pid = r.json()["id"]

    # Place a tiny dummy file directly so we don't have to ship a real audio in tests
    audio = Path(settings.STORAGE_DIR) / "audio" / f"test_{pid}.wav"
    audio.parent.mkdir(parents=True, exist_ok=True)
    audio.write_bytes(b"RIFFfake")
    # Update DB through API: send via lyrics + then patch path manually.
    from app.core.database import SessionLocal
    from app.models.project import Project, ProjectStatus

    with SessionLocal() as db:
        p = db.get(Project, pid)
        p.audio_path = str(audio)
        p.status = ProjectStatus.ready
        db.commit()
    return pid


def test_render_requires_audio(client):
    token = _register_and_token(client, "render@example.com")
    h = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/projects", json={"title": "no audio"}, headers=h)
    pid = r.json()["id"]

    r = client.post("/api/render", json={"project_id": pid}, headers=h)
    assert r.status_code == 400


def test_render_queues_job(client):
    token = _register_and_token(client, "render2@example.com")
    h = {"Authorization": f"Bearer {token}"}
    pid = _create_project_with_audio(client, h)

    r = client.post("/api/render", json={"project_id": pid, "preset": "neon"}, headers=h)
    assert r.status_code == 201, r.text
    job = r.json()
    assert job["status"] == "queued"
    assert job["preset"] == "neon"

    r = client.get(f"/api/render/{job['id']}", headers=h)
    assert r.status_code == 200


def test_download_blocked_until_success(client):
    token = _register_and_token(client, "render3@example.com")
    h = {"Authorization": f"Bearer {token}"}
    pid = _create_project_with_audio(client, h)
    r = client.post("/api/render", json={"project_id": pid}, headers=h)
    job_id = r.json()["id"]

    r = client.get(f"/api/render/{job_id}/download", headers=h)
    assert r.status_code == 409
