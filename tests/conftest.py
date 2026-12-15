import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    database = tmp_path / "test.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_URL": f"sqlite+pysqlite:///{database}",
            "API_TOKEN": None,
        }
    )
    return app


@pytest.fixture
def client(app):
    return app.test_client()
