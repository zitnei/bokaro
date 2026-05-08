"""Auth flow tests."""

import pytest


def test_register_then_login(client):
    r = client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "username": "alice", "password": "Passw0rd!!"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["email"] == "alice@example.com"
    assert body["role"] == "user"

    r = client.post(
        "/api/auth/login",
        json={"email_or_username": "alice@example.com", "password": "Passw0rd!!"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert token

    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["username"] == "alice"


def test_register_duplicate_blocked(client):
    payload = {"email": "dup@example.com", "username": "dup", "password": "Passw0rd!!"}
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 201
    r2 = client.post("/api/auth/register", json=payload)
    assert r2.status_code == 409


def test_login_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={"email": "bob@example.com", "username": "bob", "password": "Passw0rd!!"},
    )
    r = client.post(
        "/api/auth/login",
        json={"email_or_username": "bob@example.com", "password": "wrong"},
    )
    assert r.status_code == 401


def test_password_is_hashed(client, db):
    from app.models.user import User

    client.post(
        "/api/auth/register",
        json={"email": "carol@example.com", "username": "carol", "password": "Passw0rd!!"},
    )
    user = db.query(User).filter(User.email == "carol@example.com").first()
    assert user is not None
    assert user.hashed_password != "Passw0rd!!"
    assert user.hashed_password.startswith("$2")  # bcrypt prefix


def test_me_requires_token(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401


def test_me_rejects_garbage_token(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401
