from __future__ import annotations

import os

from flask import Flask

from app.api.auth import auth_bp
from app.api.tyres import tyres_bp
from app.auth import validate_auth_config
from app.database import close_database, get_session, init_database


def create_app(test_config: dict[str, object] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        DATABASE_URL=os.getenv(
            "DATABASE_URL",
            "sqlite+pysqlite:///warehouse.db",
        ),
        JWT_SECRET=os.getenv("JWT_SECRET", "test-only-jwt-secret-change-in-production"),
        JWT_ISSUER=os.getenv("JWT_ISSUER", "tyre-warehouse"),
        JWT_AUDIENCE=os.getenv("JWT_AUDIENCE", "tyre-warehouse-api"),
        JWT_ACCESS_TTL_SECONDS=int(os.getenv("JWT_ACCESS_TTL_SECONDS", "900")),
        TESTING=False,
    )
    if test_config:
        app.config.update(test_config)

    validate_auth_config(app)
    init_database(app)
    bootstrap_login = os.getenv("BOOTSTRAP_ADMIN_LOGIN")
    bootstrap_password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")
    if bootstrap_login and bootstrap_password:
        from app.models import User

        with app.app_context():
            session = get_session()
            login = bootstrap_login.strip().lower()
            if login:
                existing = session.query(User).filter_by(login=login).first()
                if existing is None:
                    admin = User(login=login, role="admin", active=True)
                    admin.set_password(bootstrap_password)
                    session.add(admin)
                    session.commit()
    app.register_blueprint(auth_bp, url_prefix="/api/v1")
    app.register_blueprint(tyres_bp, url_prefix="/api/v1")
    app.teardown_appcontext(close_database)
    return app
