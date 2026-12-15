from __future__ import annotations

import os
from pathlib import Path

from flask import Flask

from app.api.tyres import tyres_bp
from app.database import close_database, init_database


def create_app(test_config: dict[str, object] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        DATABASE_URL=os.getenv(
            "DATABASE_URL",
            "sqlite+pysqlite:///warehouse.db",
        ),
        API_TOKEN=os.getenv("API_TOKEN"),
        TESTING=False,
    )
    if test_config:
        app.config.update(test_config)

    if not app.config["TESTING"] and not app.config["API_TOKEN"]:
        raise RuntimeError("API_TOKEN is required outside test mode")

    init_database(app)
    app.register_blueprint(tyres_bp, url_prefix="/api/v1")
    app.teardown_appcontext(close_database)
    return app

