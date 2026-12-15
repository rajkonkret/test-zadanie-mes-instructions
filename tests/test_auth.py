from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.integer_bounds import SQLITE_INT_MAX


def test_login_success_and_invalid_credentials(client, auth_headers):
    success = client.post(
        "/api/v1/auth/login",
        json={"login": "operator@test.local", "password": "long-test-password"},
    )
    assert success.status_code == 200
    assert success.get_json()["token_type"] == "Bearer"

    failure = client.post(
        "/api/v1/auth/login",
        json={"login": "operator@test.local", "password": "wrong-password"},
    )
    assert failure.status_code == 401


def test_missing_malformed_and_tampered_tokens(client, app):
    assert client.get("/api/v1/tyres").status_code == 401
    assert client.get(
        "/api/v1/tyres",
        headers={"Authorization": "Bearer malformed"},
    ).status_code == 401


def test_oversized_jwt_subject_is_rejected(client, app):
    token = jwt.encode(
        {
            "iss": app.config["JWT_ISSUER"],
            "aud": app.config["JWT_AUDIENCE"],
            "sub": str(SQLITE_INT_MAX + 1),
            "role": "viewer",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        app.config["JWT_SECRET"],
        algorithm="HS256",
    )
    response = client.get(
        "/api/v1/tyres",
        headers={"Authorization": "Bearer " + token},
    )
    assert response.status_code == 401
    assert client.get(
        "/api/v1/tyres",
        headers={"Authorization": "Bearer " + jwt.encode(
            {
                "iss": app.config["JWT_ISSUER"],
                "aud": app.config["JWT_AUDIENCE"],
                "sub": "999",
                "role": "viewer",
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            },
            "wrong-secret-at-least-32-bytes-long",
            algorithm="HS256",
        )},
    ).status_code == 401


def test_role_matrix(client, auth_headers):
    assert client.post(
        "/api/v1/tyres",
        json={
            "sku": "ROLE-1",
            "brand": "Test",
            "model": "Test",
            "size": "205/55R16",
            "season": "winter",
        },
        headers=auth_headers["viewer"],
    ).status_code == 403

    assert client.get(
        "/api/v1/tyres",
        headers=auth_headers["viewer"],
    ).status_code == 200

    assert client.delete(
        "/api/v1/tyres/999",
        headers=auth_headers["operator"],
    ).status_code == 403


def test_admin_can_create_and_deactivate_user(client, auth_headers):
    created = client.post(
        "/api/v1/users",
        json={
            "login": "new-user@test.local",
            "password": "another-long-password",
            "role": "viewer",
        },
        headers=auth_headers["admin"],
    )
    assert created.status_code == 201
    user_id = created.get_json()["id"]

    updated = client.patch(
        f"/api/v1/users/{user_id}",
        json={"active": False},
        headers=auth_headers["admin"],
    )
    assert updated.status_code == 200
    assert updated.get_json()["active"] is False

    login = client.post(
        "/api/v1/auth/login",
        json={"login": "new-user@test.local", "password": "another-long-password"},
    )
    assert login.status_code == 401


def test_non_admin_cannot_manage_users(client, auth_headers):
    response = client.post(
        "/api/v1/users",
        json={
            "login": "blocked@test.local",
            "password": "another-long-password",
            "role": "viewer",
        },
        headers=auth_headers["operator"],
    )
    assert response.status_code == 403


@pytest.mark.parametrize(
    "password",
    [
        "short",
        "x" * 129,
        "long-password\x00",
        ["not", "a", "string"],
    ],
)
def test_password_boundaries(client, auth_headers, password):
    response = client.post(
        "/api/v1/users",
        json={
            "login": "boundary@test.local",
            "password": password,
            "role": "viewer",
        },
        headers=auth_headers["admin"],
    )
    assert response.status_code == 400


@pytest.mark.parametrize("role", [["admin"], None, True])
def test_role_must_be_known_string(client, auth_headers, role):
    response = client.post(
        "/api/v1/users",
        json={
            "login": "role-boundary@test.local",
            "password": "another-long-password",
            "role": role,
        },
        headers=auth_headers["admin"],
    )
    assert response.status_code == 400


def test_login_rejects_overlong_or_control_login(client):
    for login in ("x" * 129, "bad\x00login"):
        response = client.post(
            "/api/v1/auth/login",
            json={"login": login, "password": "another-long-password"},
        )
        assert response.status_code == 400


def test_login_rate_limit_returns_429(tmp_path):
    app = __import__("app").create_app({
        "TESTING": True,
        "DATABASE_URL": f"sqlite+pysqlite:///{tmp_path / 'login-limit.db'}",
        "JWT_SECRET": "test-only-secret-with-at-least-32-bytes",
        "LOGIN_RATE_LIMIT": 2,
        "LOGIN_RATE_LIMIT_WINDOW": 60,
        "RATE_LIMIT_GENERAL_LIMIT": 100,
    })
    client = app.test_client()
    payload = {"login": "limited@test.local", "password": "wrong-password"}

    assert client.post("/api/v1/auth/login", json=payload).status_code == 401
    assert client.post("/api/v1/auth/login", json=payload).status_code == 401
    limited = client.post("/api/v1/auth/login", json=payload)
    assert limited.status_code == 429
    assert limited.headers["Retry-After"].isdigit()


def test_active_must_be_boolean(client, auth_headers):
    created = client.post(
        "/api/v1/users",
        json={
            "login": "active-boundary@test.local",
            "password": "another-long-password",
            "role": "viewer",
        },
        headers=auth_headers["admin"],
    )
    user_id = created.get_json()["id"]
    response = client.patch(
        f"/api/v1/users/{user_id}",
        json={"active": "true"},
        headers=auth_headers["admin"],
    )
    assert response.status_code == 400
