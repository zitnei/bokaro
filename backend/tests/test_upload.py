"""Audio upload tests."""

import io
from pathlib import Path


def _register_and_token(client, email: str) -> str:
    client.post(
        "/api/auth/register",
        json={"email": email, "username": email.split("@")[0], "password": "Passw0rd!!"},
    )
    r = client.post(
        "/api/auth/login",
        json={"email_or_username": email, "password": "Passw0rd!!"},
    )
    return r.json()["access_token"]


def test_upload_audio_writes_via_storage(client):
    token = _register_and_token(client, "uploader@example.com")
    h = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/projects", json={"title": "Audio test"}, headers=h)
    pid = r.json()["id"]

    fake_wav = b"RIFF" + (1024).to_bytes(4, "little") + b"WAVEfmt " + b"\x00" * 1024
    files = {"file": ("song.wav", io.BytesIO(fake_wav), "audio/wav")}
    r = client.post(f"/api/projects/{pid}/audio", files=files, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["audio_path"]
    assert body["status"] == "ready"
    assert Path(body["audio_path"]).exists()


def test_upload_rejects_unknown_extension(client):
    token = _register_and_token(client, "u2@example.com")
    h = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/projects", json={"title": "ext test"}, headers=h)
    pid = r.json()["id"]

    files = {"file": ("song.exe", io.BytesIO(b"MZ"), "application/octet-stream")}
    r = client.post(f"/api/projects/{pid}/audio", files=files, headers=h)
    assert r.status_code == 400


def test_lyrics_upload(client):
    token = _register_and_token(client, "u3@example.com")
    h = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/projects", json={"title": "lyrics"}, headers=h)
    pid = r.json()["id"]

    r = client.post(
        f"/api/projects/{pid}/lyrics",
        data={"lyrics": "わたしは森の妖精\n夜空に星が灯る"},
        headers=h,
    )
    assert r.status_code == 200
    assert "森の妖精" in r.json()["lyrics"]
