"""Pluggable storage backend.

Two implementations behind a Protocol:
  - LocalStorage: writes to STORAGE_DIR. Default for dev / docker-compose / VPS.
  - S3Storage: writes to S3-compatible bucket (Cloudflare R2 / B2 / AWS S3 / MinIO).
    Activated automatically when S3_BUCKET + S3_ACCESS_KEY + S3_SECRET_KEY are set.

The DB stores the result of `save_*` (an opaque string). Workers call `localize`
to obtain a real local Path readable by FFmpeg/librosa, and the download endpoint
calls `download_url` to either redirect to a presigned URL or stream from disk.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Optional, Protocol
from uuid import uuid4

from app.core.config import settings


logger = logging.getLogger(__name__)


_S3_PREFIX = "s3://"


@dataclass(frozen=True)
class StoredFile:
    """Opaque locator returned by save_* and stored in DB."""

    locator: str  # absolute filesystem path or "s3://bucket/key"
    size_bytes: int


class StorageBackend(Protocol):
    def save_audio(self, project_id: int, src: BinaryIO, suffix: str) -> StoredFile: ...
    def save_render(self, job_id: int, src_path: Path) -> StoredFile: ...
    def localize(self, locator: str) -> Path: ...
    def download_url(self, locator: str, filename: str) -> Optional[str]: ...
    def delete(self, locator: str) -> None: ...


# ---------- Local filesystem ----------
class LocalStorage:
    """Filesystem-backed storage. Used when no S3 envs are set."""

    def __init__(self, root: Path) -> None:
        self.root = root
        (root / "audio").mkdir(parents=True, exist_ok=True)
        (root / "output").mkdir(parents=True, exist_ok=True)

    def save_audio(self, project_id: int, src: BinaryIO, suffix: str) -> StoredFile:
        name = f"p{project_id}_{uuid4().hex}{suffix}"
        target = self.root / "audio" / name
        size = 0
        with target.open("wb") as f:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                size += len(chunk)
        return StoredFile(locator=str(target), size_bytes=size)

    def save_render(self, job_id: int, src_path: Path) -> StoredFile:
        target = self.root / "output" / f"job_{job_id}.mp4"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src_path, target)
        return StoredFile(locator=str(target), size_bytes=target.stat().st_size)

    def localize(self, locator: str) -> Path:
        return Path(locator)

    def download_url(self, locator: str, filename: str) -> Optional[str]:
        return None  # signal: stream from disk

    def delete(self, locator: str) -> None:
        try:
            Path(locator).unlink(missing_ok=True)
        except OSError:
            logger.exception("local delete failed: %s", locator)


# ---------- S3-compatible (R2 / B2 / AWS / MinIO) ----------
class S3Storage:
    """S3-compatible storage. Lazy boto3 import keeps tests fast."""

    def __init__(
        self,
        bucket: str,
        access_key: str,
        secret_key: str,
        endpoint_url: str = "",
        region: str = "auto",
        public_base_url: str = "",
    ) -> None:
        import boto3
        from botocore.config import Config

        self.bucket = bucket
        self.public_base_url = public_base_url.rstrip("/")
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url or None,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
        )

    # ----- helpers -----
    @staticmethod
    def _make_locator(bucket: str, key: str) -> str:
        return f"{_S3_PREFIX}{bucket}/{key}"

    @staticmethod
    def _parse_locator(locator: str) -> tuple[str, str]:
        rest = locator[len(_S3_PREFIX):]
        bucket, _, key = rest.partition("/")
        return bucket, key

    # ----- API -----
    def save_audio(self, project_id: int, src: BinaryIO, suffix: str) -> StoredFile:
        key = f"audio/p{project_id}_{uuid4().hex}{suffix}"
        # boto3 upload_fileobj streams; we still need size, so write to temp then upload.
        tmp = Path(tempfile.gettempdir()) / f"vocamv_up_{uuid4().hex}{suffix}"
        size = 0
        with tmp.open("wb") as f:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                size += len(chunk)
        try:
            with tmp.open("rb") as f:
                self._client.upload_fileobj(f, self.bucket, key)
        finally:
            tmp.unlink(missing_ok=True)
        return StoredFile(locator=self._make_locator(self.bucket, key), size_bytes=size)

    def save_render(self, job_id: int, src_path: Path) -> StoredFile:
        key = f"output/job_{job_id}.mp4"
        size = src_path.stat().st_size
        with src_path.open("rb") as f:
            self._client.upload_fileobj(
                f, self.bucket, key, ExtraArgs={"ContentType": "video/mp4"}
            )
        return StoredFile(locator=self._make_locator(self.bucket, key), size_bytes=size)

    def localize(self, locator: str) -> Path:
        """Download the object to a temp file so FFmpeg/librosa can read it."""
        bucket, key = self._parse_locator(locator)
        suffix = Path(key).suffix or ".bin"
        tmp = Path(tempfile.gettempdir()) / f"vocamv_dl_{uuid4().hex}{suffix}"
        self._client.download_file(bucket, key, str(tmp))
        return tmp

    def download_url(self, locator: str, filename: str) -> Optional[str]:
        bucket, key = self._parse_locator(locator)
        if self.public_base_url:
            return f"{self.public_base_url}/{key}"
        # Presigned URL valid 15 minutes
        return self._client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": bucket,
                "Key": key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"',
                "ResponseContentType": "video/mp4",
            },
            ExpiresIn=900,
        )

    def delete(self, locator: str) -> None:
        bucket, key = self._parse_locator(locator)
        try:
            self._client.delete_object(Bucket=bucket, Key=key)
        except Exception:
            logger.exception("s3 delete failed: %s", locator)


# ---------- factory ----------
_backend: StorageBackend | None = None


def get_storage() -> StorageBackend:
    global _backend
    if _backend is not None:
        return _backend
    if settings.s3_enabled:
        _backend = S3Storage(
            bucket=settings.S3_BUCKET,
            access_key=settings.S3_ACCESS_KEY,
            secret_key=settings.S3_SECRET_KEY,
            endpoint_url=settings.S3_ENDPOINT_URL,
            region=settings.S3_REGION,
            public_base_url=settings.S3_PUBLIC_BASE_URL,
        )
        logger.info("storage: S3 (%s @ %s)", settings.S3_BUCKET, settings.S3_ENDPOINT_URL or "AWS")
    else:
        _backend = LocalStorage(Path(settings.STORAGE_DIR))
        logger.info("storage: local (%s)", settings.STORAGE_DIR)
    return _backend


def reset_storage_for_tests() -> None:
    """Pytest helper - drop cached backend so tests can swap envs."""
    global _backend
    _backend = None


def is_s3_locator(locator: str) -> bool:
    return locator.startswith(_S3_PREFIX)
