"""Billing flow + webhook tests."""


def _register_and_token(client, email: str) -> str:
    client.post(
        "/api/auth/register",
        json={"email": email, "username": email.split("@")[0], "password": "Passw0rd!!"},
    )
    r = client.post(
        "/api/auth/login", json={"email_or_username": email, "password": "Passw0rd!!"}
    )
    return r.json()["access_token"]


def test_checkout_then_webhook_promotes_user(client):
    token = _register_and_token(client, "buyer@example.com")
    h = {"Authorization": f"Bearer {token}"}

    r = client.post("/api/billing/checkout", json={"plan": "premium_monthly"}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    payment_id = body["payment_id"]
    assert body["plan"] == "premium_monthly"

    r = client.get("/api/billing/history", headers=h)
    assert r.status_code == 200
    assert any(p["id"] == payment_id for p in r.json())

    # Webhook simulating success
    r = client.post(
        "/api/billing/webhook",
        json={"type": "checkout.session.completed", "payment_id": payment_id},
    )
    assert r.status_code == 200
    assert r.json()["payment_status"] == "succeeded"

    # User should now be premium
    r = client.get("/api/auth/me", headers=h)
    assert r.json()["role"] == "premium"


def test_unknown_plan_rejected(client):
    token = _register_and_token(client, "broke@example.com")
    h = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/billing/checkout", json={"plan": "nonexistent"}, headers=h)
    assert r.status_code == 400
