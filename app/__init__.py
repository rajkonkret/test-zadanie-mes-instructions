from __future__ import annotations

import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge
from sqlalchemy.exc import SQLAlchemyError

from app.api.auth import auth_bp
from app.api.schema import schema_bp
from app.api.tyres import tyres_bp
from app.auth import validate_auth_config
from app.database import close_database, get_session, init_database
from app.rate_limit import client_ip, consume, rate_limit_response


def create_app(test_config: dict[str, object] | None = None) -> Flask:
    app = Flask(__name__)
    try:
        jwt_access_ttl = int(os.getenv("JWT_ACCESS_TTL_SECONDS", "900"))
    except ValueError as error:
        raise RuntimeError("JWT_ACCESS_TTL_SECONDS must be an integer") from error
    app.config.update(
        DATABASE_URL=os.getenv(
            "DATABASE_URL",
            "sqlite+pysqlite:///warehouse.db",
        ),
        JWT_SECRET=os.getenv("JWT_SECRET"),
        JWT_ISSUER=os.getenv("JWT_ISSUER", "tyre-warehouse"),
        JWT_AUDIENCE=os.getenv("JWT_AUDIENCE", "tyre-warehouse-api"),
        JWT_ACCESS_TTL_SECONDS=jwt_access_ttl,
        TESTING=False,
        MAX_CONTENT_LENGTH=64 * 1024,
        RATE_LIMIT_GENERAL_LIMIT=60,
        RATE_LIMIT_GENERAL_WINDOW=60,
        LOGIN_RATE_LIMIT=5,
        LOGIN_RATE_LIMIT_WINDOW=60,
    )
    if test_config:
        app.config.update(test_config)

    @app.errorhandler(RequestEntityTooLarge)
    def payload_too_large(_error):
        from flask import jsonify

        return jsonify({
            "error": {
                "code": "payload_too_large",
                "message": "Request body exceeds the 64 KB limit",
            }
        }), 413

    validate_auth_config(app)
    init_database(app)

    @app.before_request
    def apply_general_rate_limit():
        if not (
            request.path.startswith("/api/v1/")
            or request.path.startswith("/docs/")
            or request.path in {"/docs", "/openapi.json"}
        ):
            return None
        try:
            allowed, retry_after = consume(
                f"api-ip:{client_ip()}",
                int(app.config["RATE_LIMIT_GENERAL_LIMIT"]),
                int(app.config["RATE_LIMIT_GENERAL_WINDOW"]),
            )
        except SQLAlchemyError:
            return jsonify({
                "error": {
                    "code": "service_unavailable",
                    "message": "Rate-limit storage is unavailable",
                }
            }), 503
        if not allowed:
            return rate_limit_response(retry_after)
        return None
    bootstrap_login = os.getenv("BOOTSTRAP_ADMIN_LOGIN")
    bootstrap_password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")
    if bool(bootstrap_login) != bool(bootstrap_password):
        raise RuntimeError("BOOTSTRAP_ADMIN_LOGIN and BOOTSTRAP_ADMIN_PASSWORD must be configured together")
    if bootstrap_login and bootstrap_password:
        from app.models import User
        from app.input_validation import is_bounded_text, is_password

        with app.app_context():
            session = get_session()
            login = bootstrap_login.strip().lower()
            if not is_bounded_text(login, max_length=128):
                raise RuntimeError("BOOTSTRAP_ADMIN_LOGIN must contain 1-128 characters")
            if not is_password(bootstrap_password):
                raise RuntimeError("BOOTSTRAP_ADMIN_PASSWORD must contain 12-128 characters")
            if login:
                existing = session.query(User).filter_by(login=login).first()
                if existing is None:
                    admin = User(login=login, role="admin", active=True)
                    admin.set_password(bootstrap_password)
                    session.add(admin)
                    session.commit()
    app.register_blueprint(auth_bp, url_prefix="/api/v1")
    app.register_blueprint(schema_bp)
    app.register_blueprint(tyres_bp, url_prefix="/api/v1")
    app.teardown_appcontext(close_database)
    return app
