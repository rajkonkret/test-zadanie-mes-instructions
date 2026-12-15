from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
from uuid import uuid4
from typing import Callable

import jwt
from flask import current_app, g, jsonify, request
from sqlalchemy import select

from app.database import get_session
from app.integer_bounds import is_sqlite_id
from app.models import User

ROLES = {"viewer", "operator", "admin"}


def error_response(status: int, code: str, message: str):
    return jsonify({"error": {"code": code, "message": message}}), status


def validate_auth_config(app) -> None:
    secret = app.config["JWT_SECRET"]
    lifetime = app.config["JWT_ACCESS_TTL_SECONDS"]
    if (
        not isinstance(lifetime, int)
        or isinstance(lifetime, bool)
        or lifetime < 60
        or lifetime > 3600
    ):
        raise RuntimeError("JWT_ACCESS_TTL_SECONDS must be between 60 and 3600")
    issuer = app.config["JWT_ISSUER"]
    audience = app.config["JWT_AUDIENCE"]
    if not isinstance(issuer, str) or not 1 <= len(issuer) <= 128:
        raise RuntimeError("JWT_ISSUER must contain 1-128 characters")
    if not isinstance(audience, str) or not 1 <= len(audience) <= 128:
        raise RuntimeError("JWT_AUDIENCE must contain 1-128 characters")
    if not app.config["TESTING"]:
        if not secret or len(str(secret).encode("utf-8")) < 32:
            raise RuntimeError("JWT_SECRET must contain at least 32 bytes outside test mode")


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    lifetime = int(current_app.config["JWT_ACCESS_TTL_SECONDS"])
    payload = {
        "iss": current_app.config["JWT_ISSUER"],
        "aud": current_app.config["JWT_AUDIENCE"],
        "sub": str(user.id),
        "iat": now,
        "nbf": now,
        "exp": now + timedelta(seconds=lifetime),
        "jti": str(uuid4()),
        "role": user.role,
    }
    return jwt.encode(payload, str(current_app.config["JWT_SECRET"]), algorithm="HS256")


def authenticate_bearer() -> tuple[User | None, tuple | None]:
    header = request.headers.get("Authorization", "")
    parts = header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None, error_response(401, "unauthorized", "Bearer token is required")
    try:
        claims = jwt.decode(
            parts[1],
            str(current_app.config["JWT_SECRET"]),
            algorithms=["HS256"],
            issuer=current_app.config["JWT_ISSUER"],
            audience=current_app.config["JWT_AUDIENCE"],
        )
    except jwt.PyJWTError:
        return None, error_response(401, "unauthorized", "Invalid or expired bearer token")
    user_id = claims.get("sub")
    role = claims.get("role")
    if not isinstance(user_id, str) or not isinstance(role, str) or role not in ROLES:
        return None, error_response(401, "unauthorized", "Invalid bearer token claims")
    try:
        numeric_id = int(user_id)
    except (TypeError, ValueError):
        return None, error_response(401, "unauthorized", "Invalid bearer token claims")
    if not is_sqlite_id(numeric_id):
        return None, error_response(401, "unauthorized", "Invalid bearer token claims")
    user = get_session().get(User, numeric_id)
    if user is None or not user.active or user.role != role:
        return None, error_response(401, "unauthorized", "User is inactive or no longer authorized")
    g.current_user = user
    return user, None


def require_roles(*allowed_roles: str) -> Callable:
    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapped(*args, **kwargs):
            user, denial = authenticate_bearer()
            if denial is not None:
                return denial
            if user.role not in allowed_roles:
                current_app.logger.warning(
                    "authorization_denied actor_id=%s role=%s endpoint=%s",
                    user.id,
                    user.role,
                    request.endpoint,
                )
                return error_response(403, "forbidden", "This operation requires an authorized role")
            return view(*args, **kwargs)

        return wrapped

    return decorator
