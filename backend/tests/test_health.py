def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert "name" in body
    assert "version" in body


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_openapi(client):
    r = client.get("/openapi.json")
    assert r.status_code == 200
    spec = r.json()
    assert "paths" in spec
    # Sanity-check a few core endpoints exist
    paths = set(spec["paths"].keys())
    for p in [
        "/api/auth/register",
        "/api/auth/login",
        "/api/projects",
        "/api/render",
        "/api/billing/checkout",
        "/api/admin/users",
    ]:
        assert p in paths, f"missing {p}"
