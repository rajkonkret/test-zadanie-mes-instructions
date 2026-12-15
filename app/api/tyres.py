from __future__ import annotations

from hmac import compare_digest
from typing import Any

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.database import get_session
from app.models import Tyre

tyres_bp = Blueprint("tyres", __name__)

REQUIRED_CREATE_FIELDS = ("sku", "brand", "model", "size", "season")
SEASONS = {"summer", "winter", "all_season"}


def error_response(status: int, code: str, message: str):
    return jsonify({"error": {"code": code, "message": message}}), status


@tyres_bp.before_request
def require_api_token() -> tuple[Any, int] | None:
    if request.endpoint == "static":
        return None
    configured = current_app.config["API_TOKEN"]
    supplied = request.headers.get("X-API-Key", "")
    if configured and compare_digest(supplied, str(configured)):
        return None
    if current_app.config["TESTING"] and not configured:
        return None
    return error_response(401, "unauthorized", "A valid API key is required")


def clean_create_payload(payload: object) -> dict[str, object] | tuple[Any, int]:
    if not isinstance(payload, dict):
        return error_response(400, "invalid_payload", "JSON object required")
    missing = [field for field in REQUIRED_CREATE_FIELDS if not isinstance(payload.get(field), str) or not payload[field].strip()]
    if missing:
        return error_response(400, "invalid_payload", f"Missing required fields: {', '.join(missing)}")
    season = str(payload["season"]).strip().lower()
    if season not in SEASONS:
        return error_response(400, "invalid_payload", "season must be summer, winter or all_season")
    quantity = payload.get("quantity", 0)
    minimum_stock = payload.get("minimum_stock", 0)
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 0:
        return error_response(400, "invalid_payload", "quantity must be a non-negative integer")
    if not isinstance(minimum_stock, int) or isinstance(minimum_stock, bool) or minimum_stock < 0:
        return error_response(400, "invalid_payload", "minimum_stock must be a non-negative integer")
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
    return jsonify(tyre.to_dict()), 201


@tyres_bp.get("/tyres")
def list_tyres():
    session = get_session()
    limit = request.args.get("limit", default=50, type=int)
    offset = request.args.get("offset", default=0, type=int)
    if limit is None or limit < 1 or limit > 100:
        return error_response(400, "invalid_pagination", "limit must be between 1 and 100")
    if offset is None or offset < 0:
        return error_response(400, "invalid_pagination", "offset must be non-negative")
    tyres = session.scalars(
        select(Tyre).order_by(Tyre.id).limit(limit).offset(offset)
    ).all()
    return jsonify({"items": [tyre.to_dict() for tyre in tyres], "limit": limit, "offset": offset})


@tyres_bp.get("/tyres/<int:tyre_id>")
def get_tyre(tyre_id: int):
    tyre = get_session().get(Tyre, tyre_id)
    if tyre is None:
        return error_response(404, "not_found", "Tyre not found")
    return jsonify(tyre.to_dict())


@tyres_bp.patch("/tyres/<int:tyre_id>")
def update_tyre(tyre_id: int):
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
    if "season" in payload and payload["season"] not in SEASONS:
        return error_response(400, "invalid_payload", "season must be summer, winter or all_season")
    if "minimum_stock" in payload:
        value = payload["minimum_stock"]
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            return error_response(400, "invalid_payload", "minimum_stock must be a non-negative integer")
    for field in ("sku", "brand", "model", "size", "season"):
        if field in payload:
            value = payload[field]
            if not isinstance(value, str) or not value.strip():
                return error_response(400, "invalid_payload", f"{field} must be a non-empty string")
            setattr(tyre, field, value.strip().lower() if field == "season" else value.strip())
    if "minimum_stock" in payload:
        tyre.minimum_stock = payload["minimum_stock"]
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return error_response(409, "conflict", "A tyre with this SKU already exists")
    return jsonify(tyre.to_dict())


@tyres_bp.delete("/tyres/<int:tyre_id>")
def delete_tyre(tyre_id: int):
    session = get_session()
    tyre = session.get(Tyre, tyre_id)
    if tyre is None:
        return error_response(404, "not_found", "Tyre not found")
    session.delete(tyre)
    session.commit()
    return "", 204


@tyres_bp.post("/tyres/<int:tyre_id>/adjust")
def adjust_stock(tyre_id: int):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or set(payload) != {"delta"}:
        return error_response(400, "invalid_payload", "Exactly one integer field 'delta' is required")
    delta = payload["delta"]
    if not isinstance(delta, int) or isinstance(delta, bool) or delta == 0:
        return error_response(400, "invalid_payload", "delta must be a non-zero integer")
    session = get_session()
    tyre = session.get(Tyre, tyre_id)
    if tyre is None:
        return error_response(404, "not_found", "Tyre not found")
    result = session.execute(
        update(Tyre)
        .where(Tyre.id == tyre_id)
        .where(Tyre.quantity + delta >= 0)
        .values(quantity=Tyre.quantity + delta)
    )
    if result.rowcount != 1:
        session.rollback()
        return error_response(409, "insufficient_stock", "Stock adjustment would make quantity negative")
    session.commit()
    tyre = session.get(Tyre, tyre_id)
    return jsonify(tyre.to_dict())
