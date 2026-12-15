from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request, url_for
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
from app.models import StockAdjustment, Tyre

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
        if tyre.quantity > 0:
            session.flush()
            session.add(
                StockAdjustment(
                    tyre_id=tyre.id,
                    actor_id=g.current_user.id,
                    delta=tyre.quantity,
                    quantity_before=0,
                    quantity_after=tyre.quantity,
                )
            )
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
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return error_response(
            409,
            "tyre_has_stock_adjustments",
            "A tyre with stock adjustment history cannot be deleted",
        )
    return "", 204


@tyres_bp.post("/tyres/<int:tyre_id>/stock-adjustments")
@require_roles("operator", "admin")
def create_stock_adjustment(tyre_id: int):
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
            .returning(Tyre.quantity)
        )
        quantity_after = result.scalar_one_or_none()
    except IntegrityError:
        session.rollback()
        current_app.logger.exception(
            "stock_adjustment_update_failed tyre_id=%s",
            tyre_id,
        )
        return error_response(
            409,
            "stock_adjustment_conflict",
            "Stock adjustment could not be applied",
        )
    except (DataError, StatementError, OverflowError):
        session.rollback()
        return error_response(
            409,
            "insufficient_stock",
            "Stock adjustment would overflow the supported quantity range",
        )
    if quantity_after is None:
        tyre_exists = session.scalar(select(Tyre.id).where(Tyre.id == tyre_id))
        session.rollback()
        if tyre_exists is None:
            return error_response(404, "not_found", "Tyre not found")
        return error_response(409, "insufficient_stock", "Stock adjustment would violate quantity bounds")
    adjustment = StockAdjustment(
        tyre_id=tyre_id,
        actor_id=g.current_user.id,
        delta=delta,
        quantity_before=quantity_after - delta,
        quantity_after=quantity_after,
    )
    session.add(adjustment)
    try:
        session.commit()
    except (DataError, StatementError, OverflowError, IntegrityError):
        session.rollback()
        return error_response(
            409,
            "stock_adjustment_conflict",
            "Stock adjustment could not be recorded",
        )
    response = jsonify(adjustment.to_dict())
    response.status_code = 201
    response.headers["Location"] = url_for(
        "tyres.get_stock_adjustment",
        tyre_id=tyre_id,
        adjustment_id=adjustment.id,
    )
    return response


@tyres_bp.get("/tyres/<int:tyre_id>/stock-adjustments")
@require_roles("viewer", "operator", "admin")
def list_stock_adjustments(tyre_id: int):
    if not is_sqlite_id(tyre_id):
        return error_response(404, "not_found", "Tyre not found")
    session = get_session()
    if session.get(Tyre, tyre_id) is None:
        return error_response(404, "not_found", "Tyre not found")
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
    adjustments = session.scalars(
        select(StockAdjustment)
        .where(StockAdjustment.tyre_id == tyre_id)
        .order_by(StockAdjustment.created_at.desc(), StockAdjustment.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return jsonify({
        "items": [adjustment.to_dict() for adjustment in adjustments],
        "limit": limit,
        "offset": offset,
    })


@tyres_bp.get("/tyres/<int:tyre_id>/stock-adjustments/<int:adjustment_id>")
@require_roles("viewer", "operator", "admin")
def get_stock_adjustment(tyre_id: int, adjustment_id: int):
    if not is_sqlite_id(tyre_id) or not is_sqlite_id(adjustment_id):
        return error_response(404, "not_found", "Stock adjustment not found")
    adjustment = get_session().scalar(
        select(StockAdjustment).where(
            StockAdjustment.id == adjustment_id,
            StockAdjustment.tyre_id == tyre_id,
        )
    )
    if adjustment is None:
        return error_response(404, "not_found", "Stock adjustment not found")
    return jsonify(adjustment.to_dict())
