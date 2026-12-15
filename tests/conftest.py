import pytest

from app import create_app
from app.database import get_session
from app.models import User


@pytest.fixture
def app(tmp_path):
    database = tmp_path / "test.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_URL": f"sqlite+pysqlite:///{database}",
            "JWT_SECRET": "test-only-secret-with-at-least-32-bytes",
        }
    )
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_headers(app):
    with app.app_context():
        session = get_session()
        users = {}
        for login, role in (
            ("viewer@test.local", "viewer"),
            ("operator@test.local", "operator"),
            ("admin@test.local", "admin"),
        ):
            user = User(login=login, role=role, active=True)
            user.set_password("long-test-password")
            session.add(user)
        session.commit()

    client = app.test_client()
    headers = {}
    for login, role in (
        ("viewer@test.local", "viewer"),
        ("operator@test.local", "operator"),
        ("admin@test.local", "admin"),
    ):
        response = client.post(
            "/api/v1/auth/login",
            json={"login": login, "password": "long-test-password"},
        )
        assert response.status_code == 200
        headers[role] = {
            "Authorization": "Bearer " + response.get_json()["access_token"]
        }
    return headers
