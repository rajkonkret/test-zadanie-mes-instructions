from __future__ import annotations

from flask import Flask, g
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

_session_factory: sessionmaker[Session] | None = None
_engine: Engine | None = None


def init_database(app: Flask) -> None:
    global _engine, _session_factory
    url = str(app.config["DATABASE_URL"])
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, future=True, connect_args=connect_args)
    if url.startswith("sqlite"):
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    _engine = engine
    _session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )
    if app.config["TESTING"]:
        from app.models import Base

        Base.metadata.create_all(engine)


def _enable_sqlite_foreign_keys(connection, _record) -> None:
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def get_session() -> Session:
    if "db_session" not in g:
        if _session_factory is None:
            raise RuntimeError("Database not initialized")
        g.db_session = _session_factory()
    return g.db_session


def close_database(_error: BaseException | None = None) -> None:
    session = g.pop("db_session", None)
    if session is not None:
        session.close()
