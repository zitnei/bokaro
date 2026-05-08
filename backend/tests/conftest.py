"""Pytest fixtures: isolated SQLite DB + TestClient with overridden deps."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Generator, Iterator

# Force a temp DB BEFORE importing app modules.
TMP_DIR = Path(tempfile.mkdtemp(prefix="vocamv_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{TMP_DIR}/test.db"
os.environ["STORAGE_DIR"] = str(TMP_DIR)
os.environ["JWT_SECRET"] = "test-secret"
os.environ["ENV"] = "test"
# Generous limits so tests don't hit 429s
os.environ["RATE_LIMIT_AUTH"] = "10000/minute"
os.environ["RATE_LIMIT_WRITE"] = "10000/minute"
os.environ["RATE_LIMIT_READ"] = "10000/minute"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402


@pytest.fixture(scope="session")
def engine_test():
    eng = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def db(engine_test):
    SessionTesting = sessionmaker(bind=engine_test, autoflush=False, expire_on_commit=False)
    s = SessionTesting()
    try:
        yield s
    finally:
        s.close()


@pytest.fixture()
def client(engine_test) -> Iterator[TestClient]:
    SessionTesting = sessionmaker(bind=engine_test, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Generator:
        s = SessionTesting()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# Stub the celery task so render endpoints don't actually queue work.
@pytest.fixture(autouse=True)
def stub_celery(monkeypatch):
    class _AsyncResult:
        id = "test-task-id"

    def _delay(*args, **kwargs):
        return _AsyncResult()

    from app.workers import render_tasks

    monkeypatch.setattr(render_tasks.render_video_task, "delay", _delay)
    yield


@pytest.fixture()
def make_user(db):
    def _make(email: str, password: str = "Passw0rd!!", role: UserRole = UserRole.user) -> User:
        username = email.split("@")[0]
        u = User(
            email=email,
            username=username,
            hashed_password=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(u)
        db.commit()
        db.refresh(u)
        return u

    return _make


@pytest.fixture()
def auth_headers(client):
    def _login(email: str, password: str = "Passw0rd!!") -> dict:
        r = client.post("/api/auth/login", json={"email_or_username": email, "password": password})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return _login
