"""Project CRUD + ownership tests."""


def _register_and_token(client, email: str) -> str:
    client.post(
        "/api/auth/register",
        json={"email": email, "username": email.split("@")[0], "password": "Passw0rd!!"},
    )
    r = client.post("/api/auth/login", json={"email_or_username": email, "password": "Passw0rd!!"})
    return r.json()["access_token"]


def test_create_list_get_update_delete(client):
    token = _register_and_token(client, "owner@example.com")
    h = {"Authorization": f"Bearer {token}"}

    r = client.post("/api/projects", json={"title": "Bad Apple Edit", "mood": "glitch"}, headers=h)
    assert r.status_code == 201, r.text
    project = r.json()
    pid = project["id"]
    assert project["title"] == "Bad Apple Edit"
    assert project["status"] == "draft"

    r = client.get("/api/projects", headers=h)
    assert r.status_code == 200
    assert any(p["id"] == pid for p in r.json())

    r = client.get(f"/api/projects/{pid}", headers=h)
    assert r.status_code == 200

    r = client.put(
        f"/api/projects/{pid}",
        json={"title": "Bad Apple Edit V2", "mood": "neon"},
        headers=h,
    )
    assert r.status_code == 200
    assert r.json()["title"] == "Bad Apple Edit V2"
    assert r.json()["mood"] == "neon"

    r = client.delete(f"/api/projects/{pid}", headers=h)
    assert r.status_code == 204

    r = client.get(f"/api/projects/{pid}", headers=h)
    assert r.status_code == 404


def test_other_user_cannot_access(client):
    a_token = _register_and_token(client, "a@example.com")
    b_token = _register_and_token(client, "b@example.com")

    r = client.post(
        "/api/projects",
        json={"title": "Private", "mood": "neon"},
        headers={"Authorization": f"Bearer {a_token}"},
    )
    pid = r.json()["id"]

    r = client.get(f"/api/projects/{pid}", headers={"Authorization": f"Bearer {b_token}"})
    assert r.status_code == 403

    r = client.delete(f"/api/projects/{pid}", headers={"Authorization": f"Bearer {b_token}"})
    assert r.status_code == 403


def test_search(client):
    token = _register_and_token(client, "search@example.com")
    h = {"Authorization": f"Bearer {token}"}
    client.post("/api/projects", json={"title": "Senbonzakura Remix"}, headers=h)
    client.post("/api/projects", json={"title": "Worlds End Dancehall"}, headers=h)

    r = client.get("/api/search?q=senbon", headers=h)
    assert r.status_code == 200
    titles = [p["title"] for p in r.json()]
    assert any("Senbonzakura" in t for t in titles)
