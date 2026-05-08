"""Admin permission + listing tests."""

from app.core.security import hash_password


def _make_admin(db, email="admin@example.com", password="Passw0rd!!"):
    from app.models.user import User, UserRole

    u = User(
        email=email,
        username="admin",
        hashed_password=hash_password(password),
        role=UserRole.admin,
        is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_user_cannot_call_admin(client):
    client.post(
        "/api/auth/register",
        json={"email": "u1@example.com", "username": "u1", "password": "Passw0rd!!"},
    )
    r = client.post(
        "/api/auth/login",
        json={"email_or_username": "u1@example.com", "password": "Passw0rd!!"},
    )
    token = r.json()["access_token"]

    r = client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403


def test_admin_can_list(client, db):
    _make_admin(db, "admin1@example.com")
    r = client.post(
        "/api/auth/login",
        json={"email_or_username": "admin1@example.com", "password": "Passw0rd!!"},
    )
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    for ep in ["users", "projects", "renders", "logs", "payments", "slow-apis"]:
        r = client.get(f"/api/admin/{ep}", headers=h)
        assert r.status_code == 200, f"{ep}: {r.text}"


def test_admin_cannot_delete_self(client, db):
    admin = _make_admin(db, "admin2@example.com")
    r = client.post(
        "/api/auth/login",
        json={"email_or_username": "admin2@example.com", "password": "Passw0rd!!"},
    )
    token = r.json()["access_token"]
    r = client.delete(f"/api/admin/users/{admin.id}", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 400


def test_admin_can_delete_other_user(client, db):
    _make_admin(db, "admin3@example.com")
    r = client.post(
        "/api/auth/register",
        json={"email": "victim@example.com", "username": "victim", "password": "Passw0rd!!"},
    )
    victim_id = r.json()["id"]

    r = client.post(
        "/api/auth/login",
        json={"email_or_username": "admin3@example.com", "password": "Passw0rd!!"},
    )
    token = r.json()["access_token"]
    r = client.delete(
        f"/api/admin/users/{victim_id}", headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 204
