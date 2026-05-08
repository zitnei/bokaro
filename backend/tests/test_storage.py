"""Storage backend tests."""

import io
from pathlib import Path

from app.services.storage import LocalStorage, is_s3_locator


def test_local_storage_save_and_localize(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    payload = b"RIFF" + b"\x00" * 100
    stored = storage.save_audio(project_id=42, src=io.BytesIO(payload), suffix=".wav")

    assert stored.size_bytes == len(payload)
    assert "audio/p42_" in stored.locator
    assert is_s3_locator(stored.locator) is False

    local = storage.localize(stored.locator)
    assert local.exists()
    assert local.read_bytes() == payload


def test_local_storage_save_render(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    src = tmp_path / "raw.mp4"
    src.write_bytes(b"\x00\x00\x00\x18ftypmp42")

    stored = storage.save_render(job_id=7, src_path=src)
    assert Path(stored.locator).exists()
    assert stored.locator.endswith("output/job_7.mp4") or stored.locator.endswith(
        "output\\job_7.mp4"
    )


def test_local_storage_download_url_returns_none(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    stored = storage.save_audio(1, io.BytesIO(b"x"), ".wav")
    assert storage.download_url(stored.locator, "out.mp4") is None


def test_local_storage_delete(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    stored = storage.save_audio(1, io.BytesIO(b"x"), ".wav")
    p = Path(stored.locator)
    assert p.exists()
    storage.delete(stored.locator)
    assert not p.exists()
