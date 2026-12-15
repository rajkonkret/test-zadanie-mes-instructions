from __future__ import annotations

from flask import Blueprint, jsonify, request
from sqlalchemy import select, update
from sqlalchemy.exc import DataError, IntegrityError, StatementError

from app.auth import require_roles
from app.database import get_session
from app.integer_bounds import (
    SQLITE_INT_MAX,
    is_sqlite_id,
    is_sqlite_nonnegative_integer,
)
from app.input_validation import is_bounded_text
from app.models import Tyre

tyres_bp = Blueprint("tyres", __name__)

REQUIRED_CREATE_FIELDS = ("sku", "brand", "model", "size", "season")
SEASONS = {"summer", "winter", "all_season"}
TEXT_LIMITS = {
    "sku": 64,
    "brand": 100,
    "model": 100,
    "size": 32,
}


def error_response(status: int, code: str, message: str):
    return jsonify({"error": {"code": code, "message": message}}), status


def clean_create_payload(payload: object) -> dict[str, object] | tuple[Any, int]:
    if not isinstance(payload, dict):
        return error_response(400, "invalid_payload", "JSON object required")
    for field in REQUIRED_CREATE_FIELDS:
        if not isinstance(payload.get(field), str) or not payload[field].strip():
            return error_response(
                400,
                "invalid_payload",
                f"{field} must be a non-empty string",
            )
    for field, max_length in TEXT_LIMITS.items():
        if not is_bounded_text(payload[field], max_length=max_length):
            return error_response(
                400,
                "invalid_payload",
                f"{field} must contain 1-{max_length} characters",
            )
    season = payload["season"].strip().lower()
    if not is_bounded_text(season, max_length=16):
        return error_response(400, "invalid_payload", "season must be a valid string")
    if season not in SEASONS:
        return error_response(400, "invalid_payload", "season must be summer, winter or all_season")
    quantity = payload.get("quantity", 0)
    minimum_stock = payload.get("minimum_stock", 0)
    if not is_sqlite_nonnegative_integer(quantity):
        return error_response(
            400,
            "invalid_payload",
            "quantity must be a non-negative signed 64-bit integer",
        )
    if not is_sqlite_nonnegative_integer(minimum_stock):
        return error_response(
            400,
            "invalid_payload",
            "minimum_stock must be a non-negative signed 64-bit integer",
        )
    return {
        "sku": str(payload["sku"]).strip(),
        "brand": str(payload["brand"]).strip(),
        "model": str(payload["model"]).strip(),
        "size": str(payload["size"]).strip(),
        "season": season,
        "quantity": quantity,
        "minimum_stock": minimum_stock,
    }


@tyres_bp.post("/tyres")
@require_roles("operator", "admin")
def create_tyre():
    data = clean_create_payload(request.get_json(silent=True))
    if isinstance(data, tuple):
        return data
    session = get_session()
    tyre = Tyre(**data)
    session.add(tyre)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return error_response(409, "conflict", "A tyre with this SKU already exists")
    except (DataError, StatementError, OverflowError):
        session.rollback()
        return error_response(400, "invalid_payload", "Integer value is outside the supported range")
    return jsonify(tyre.to_dict()), 201


@tyres_bp.get("/tyres")
@require_roles("viewer", "operator", "admin")
def list_tyres():
    session = get_session()
    limit = request.args.get("limit", default=50, type=int)
    offset = request.args.get("offset", default=0, type=int)
    if limit is None or limit < 1 or limit > 100:
        return error_response(400, "invalid_pagination", "limit must be between 1 and 100")
    if offset is None or not is_sqlite_nonnegative_integer(offset):
        return error_response(
            400,
            "invalid_pagination",
            "offset must be a non-negative signed 64-bit integer",
        )
    tyres = session.scalars(
        select(Tyre).order_by(Tyre.id).limit(limit).offset(offset)
    ).all()
    return jsonify({"items": [tyre.to_dict() for tyre in tyres], "limit": limit, "offset": offset})


@tyres_bp.get("/tyres/<int:tyre_id>")
@require_roles("viewer", "operator", "admin")
def get_tyre(tyre_id: int):
    if not is_sqlite_id(tyre_id):
        return error_response(404, "not_found", "Tyre not found")
    tyre = get_session().get(Tyre, tyre_id)
    if tyre is None:
        return error_response(404, "not_found", "Tyre not found")
    return jsonify(tyre.to_dict())


@tyres_bp.patch("/tyres/<int:tyre_id>")
@require_roles("operator", "admin")
def update_tyre(tyre_id: int):
    if not is_sqlite_id(tyre_id):
        return error_response(404, "not_found", "Tyre not found")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response(400, "invalid_payload", "JSON object required")
    allowed = {"sku", "brand", "model", "size", "season", "minimum_stock"}
    unknown = set(payload) - allowed
    if unknown:
        return error_response(400, "invalid_payload", f"Unknown fields: {', '.join(sorted(unknown))}")
    session = get_session()
    tyre = session.get(Tyre, tyre_id)
    if tyre is None:
        return error_response(404, "not_found", "Tyre not found")
    if "season" in payload:
        season = payload["season"]
        if (
            not isinstance(season, str)
            or not is_bounded_text(season, max_length=16)
            or season.strip().lower() not in SEASONS
        ):
            return error_response(
                400,
                "invalid_payload",
                "season must be summer, winter or all_season",
            )
    if "minimum_stock" in payload:
        value = payload["minimum_stock"]
        if not is_sqlite_nonnegative_integer(value):
            return error_response(
                400,
                "invalid_payload",
                "minimum_stock must be a non-negative signed 64-bit integer",
            )
    for field in ("sku", "brand", "model", "size", "season"):
        if field in payload:
            value = payload[field]
            max_length = TEXT_LIMITS.get(field, 16)
            if not is_bounded_text(value, max_length=max_length):
                return error_response(
                    400,
                    "invalid_payload",
                    f"{field} must contain 1-{max_length} characters",
                )
            setattr(tyre, field, value.strip().lower() if field == "season" else value.strip())
    if "minimum_stock" in payload:
        tyre.minimum_stock = payload["minimum_stock"]
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return error_response(409, "conflict", "A tyre with this SKU already exists")
    except (DataError, StatementError, OverflowError):
        session.rollback()
        return error_response(400, "invalid_payload", "Integer value is outside the supported range")
    return jsonify(tyre.to_dict())


@tyres_bp.delete("/tyres/<int:tyre_id>")
@require_roles("admin")
def delete_tyre(tyre_id: int):
    if not is_sqlite_id(tyre_id):
        return error_response(404, "not_found", "Tyre not found")
    session = get_session()
    tyre = session.get(Tyre, tyre_id)
    if tyre is None:
        return error_response(404, "not_found", "Tyre not found")
    session.delete(tyre)
    session.commit()
    return "", 204


@tyres_bp.post("/tyres/<int:tyre_id>/adjust")
@require_roles("operator", "admin")
def adjust_stock(tyre_id: int):
    if not is_sqlite_id(tyre_id):
        return error_response(404, "not_found", "Tyre not found")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or set(payload) != {"delta"}:
        return error_response(400, "invalid_payload", "Exactly one integer field 'delta' is required")
    delta = payload["delta"]
    if (
        not isinstance(delta, int)
        or isinstance(delta, bool)
        or delta == 0
        or delta < -(SQLITE_INT_MAX)
        or delta > SQLITE_INT_MAX
    ):
        return error_response(
            400,
            "invalid_payload",
            "delta must be a non-zero signed 64-bit integer",
        )
    session = get_session()
    tyre = session.get(Tyre, tyre_id)
    if tyre is None:
        return error_response(404, "not_found", "Tyre not found")
    new_quantity = tyre.quantity + delta
    if new_quantity < 0 or new_quantity > SQLITE_INT_MAX:
        session.rollback()
        return error_response(
            409,
            "insufficient_stock",
            "Stock adjustment would overflow the supported quantity range",
        )
    try:
        result = session.execute(
            update(Tyre)
            .where(Tyre.id == tyre_id)
            .where(
                Tyre.quantity >= -delta
                if delta < 0
                else Tyre.quantity <= SQLITE_INT_MAX - delta
            )
            .values(quantity=Tyre.quantity + delta)
        )
    except (DataError, StatementError, OverflowError):
        session.rollback()
        return error_response(
            409,
            "insufficient_stock",
            "Stock adjustment would overflow the supported quantity range",
        )
    if result.rowcount != 1:
        session.rollback()
        return error_response(409, "insufficient_stock", "Stock adjustment would make quantity negative")
    try:
        session.commit()
    except (DataError, StatementError, OverflowError):
        session.rollback()
        return error_response(
            409,
            "insufficient_stock",
            "Stock adjustment would overflow the supported quantity range",
        )
    tyre = session.get(Tyre, tyre_id)
    return jsonify(tyre.to_dict())
