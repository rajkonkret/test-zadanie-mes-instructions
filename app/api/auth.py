from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.auth import create_access_token, error_response, require_roles
from app.database import get_session
from app.integer_bounds import is_sqlite_id
from app.input_validation import is_bounded_text, is_password
from app.models import User
from app.rate_limit import client_ip, consume, rate_limit_response

auth_bp = Blueprint("auth", __name__)
ROLES = {"viewer", "operator", "admin"}


@auth_bp.post("/auth/login")
def login():
    try:
        ip_allowed, ip_retry = consume(
            f"login-ip:{client_ip()}",
            int(current_app.config["LOGIN_RATE_LIMIT"]),
            int(current_app.config["LOGIN_RATE_LIMIT_WINDOW"]),
        )
    except SQLAlchemyError:
        return jsonify({
            "error": {
                "code": "service_unavailable",
                "message": "Rate-limit storage is unavailable",
            }
        }), 503
    if not ip_allowed:
        return rate_limit_response(ip_retry)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response(400, "invalid_payload", "JSON object required")
    login_name = payload.get("login")
    password = payload.get("password")
    if (
        not is_bounded_text(login_name, max_length=128)
        or not is_bounded_text(password, min_length=1, max_length=128)
    ):
        return error_response(400, "invalid_payload", "login and password are required")
    login_key = f"login:{client_ip()}:{login_name.strip().lower()}"
    try:
        login_allowed, login_retry = consume(
            login_key,
            int(current_app.config["LOGIN_RATE_LIMIT"]),
            int(current_app.config["LOGIN_RATE_LIMIT_WINDOW"]),
        )
    except SQLAlchemyError:
        return jsonify({
            "error": {
                "code": "service_unavailable",
                "message": "Rate-limit storage is unavailable",
            }
        }), 503
    if not login_allowed:
        return rate_limit_response(login_retry)
    session = get_session()
    user = session.scalar(select(User).where(User.login == login_name.strip().lower()))
    if user is None or not user.active or not user.check_password(password):
        current_app.logger.warning("login_failed outcome=denied")
        return error_response(401, "invalid_credentials", "Invalid login or password")
    current_app.logger.info("login_success actor_id=%s outcome=success", user.id)
    return jsonify({"access_token": create_access_token(user), "token_type": "Bearer"})


@auth_bp.post("/users")
@require_roles("admin")
def create_user():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response(400, "invalid_payload", "JSON object required")
    login = payload.get("login")
    password = payload.get("password")
    role = payload.get("role")
    if not is_bounded_text(login, max_length=128):
        return error_response(400, "invalid_payload", "login is required")
    if not is_password(password):
        return error_response(
            400,
            "invalid_payload",
            "password must contain 12-128 characters without control characters",
        )
    if not isinstance(role, str) or role not in ROLES:
        return error_response(400, "invalid_payload", "role must be viewer, operator or admin")
    session = get_session()
    user = User(login=login.strip().lower(), role=role, active=True)
    user.set_password(password)
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return error_response(409, "conflict", "A user with this login already exists")
    current_app.logger.info("user_created actor_id=%s target_id=%s role=%s", g.current_user.id, user.id, user.role)
    return jsonify(user.to_dict()), 201


@auth_bp.get("/users")
@require_roles("admin")
def list_users():
    users = get_session().scalars(select(User).order_by(User.id)).all()
    return jsonify({"items": [user.to_dict() for user in users]})


@auth_bp.patch("/users/<int:user_id>")
@require_roles("admin")
def update_user(user_id: int):
    if not is_sqlite_id(user_id):
        return error_response(404, "not_found", "User not found")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response(400, "invalid_payload", "JSON object required")
    unknown = set(payload) - {"role", "active", "password"}
    if unknown:
        return error_response(400, "invalid_payload", f"Unknown fields: {', '.join(sorted(unknown))}")
    session = get_session()
    user = session.get(User, user_id)
    if user is None:
        return error_response(404, "not_found", "User not found")
    if "role" in payload:
        role = payload["role"]
        if not isinstance(role, str) or role not in ROLES:
            return error_response(400, "invalid_payload", "role must be viewer, operator or admin")
        user.role = role
    if "active" in payload:
        if not isinstance(payload["active"], bool):
            return error_response(400, "invalid_payload", "active must be a boolean")
        user.active = payload["active"]
    if "password" in payload:
        if not is_password(payload["password"]):
            return error_response(
                400,
                "invalid_payload",
                "password must contain 12-128 characters without control characters",
            )
        user.set_password(payload["password"])
    session.commit()
    current_app.logger.info("user_updated actor_id=%s target_id=%s", g.current_user.id, user.id)
    return jsonify(user.to_dict())
