"""Registration, sign-in, profile and password changes."""

import app.api.v1.auth as auth_routes
from tests.conftest import PASSWORD

ACCOUNT = {"name": "Priya Sharma", "email": "Priya@Example.com", "password": PASSWORD}


def test_register_then_login_ignores_email_case(client):
    created = client.post("/api/auth/register", json=ACCOUNT)
    assert created.status_code == 201
    assert created.json()["user"]["role"] == "user"

    login = client.post(
        "/api/auth/login", json={"email": "priya@example.COM", "password": PASSWORD}
    )
    assert login.status_code == 200


def test_duplicate_email_is_rejected(client):
    client.post("/api/auth/register", json=ACCOUNT)
    again = client.post("/api/auth/register", json={**ACCOUNT, "email": "priya@example.com"})
    assert again.status_code == 400


def test_login_failures_look_and_cost_the_same(client, make_user, monkeypatch):
    user = make_user()
    checks = []
    real = auth_routes.verify_password
    monkeypatch.setattr(
        auth_routes, "verify_password", lambda *args: checks.append(args) or real(*args)
    )

    wrong = client.post("/api/auth/login", json={"email": user.email, "password": "nope"})
    unknown = client.post(
        "/api/auth/login", json={"email": "ghost@example.com", "password": "nope"}
    )

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert len(checks) == 2


def test_deactivated_account_cannot_sign_in(client, make_user):
    user = make_user(is_active=False)
    response = client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 403


def test_change_password(client, auth, make_user):
    user = make_user()
    url = "/api/auth/change-password"
    bad = {"current_password": "wrong", "new_password": "Another@456"}
    good = {"current_password": PASSWORD, "new_password": "Another@456"}

    assert client.post(url, json=bad, headers=auth(user)).status_code == 400
    assert client.post(url, json=good, headers=auth(user)).status_code == 200

    login = client.post("/api/auth/login", json={"email": user.email, "password": "Another@456"})
    assert login.status_code == 200
