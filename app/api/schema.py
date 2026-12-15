from __future__ import annotations

from importlib.resources import files
from secrets import token_urlsafe

from flask import Blueprint, abort, jsonify, make_response, render_template, send_from_directory, url_for

schema_bp = Blueprint("schema", __name__)
SWAGGER_UI_VERSION = "25.7.1"
SWAGGER_ASSETS = {
    "swagger-ui-bundle.js",
    "swagger-ui-standalone-preset.js",
    "swagger-ui.css",
    "favicon-32x32.png",
}

ERROR_SCHEMA = {
    "type": "object",
    "required": ["error"],
    "properties": {
        "error": {
            "type": "object",
            "required": ["code", "message"],
            "properties": {
                "code": {"type": "string"},
                "message": {"type": "string"},
            },
        }
    },
}

OPENAPI_SCHEMA = {
    "openapi": "3.1.0",
    "info": {
        "title": "Tyre Warehouse REST API",
        "version": "1.0.0",
        "description": "REST API for a single-tenant tyre warehouse.",
    },
    "servers": [{"url": "/api/v1"}],
    "tags": [
        {"name": "Authentication"},
        {"name": "Users"},
        {"name": "Tyres"},
    ],
    "components": {
        "responses": {
            "RateLimited": {
                "description": "Too many requests from this client.",
                "headers": {
                    "Retry-After": {
                        "description": "Seconds until the client may retry.",
                        "schema": {"type": "integer", "minimum": 1},
                    }
                },
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
            },
            "ServiceUnavailable": {
                "description": "Rate-limit storage is unavailable.",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
            },
        },
        "securitySchemes": {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            }
        },
        "schemas": {
            "Error": ERROR_SCHEMA,
            "LoginRequest": {
                "type": "object",
                "required": ["login", "password"],
                "properties": {
                    "login": {"type": "string", "minLength": 1, "maxLength": 128},
                    "password": {"type": "string", "minLength": 1, "maxLength": 128},
                },
            },
            "LoginResponse": {
                "type": "object",
                "required": ["access_token", "token_type"],
                "properties": {
                    "access_token": {"type": "string"},
                    "token_type": {"type": "string", "const": "Bearer"},
                },
            },
            "User": {
                "type": "object",
                "required": ["id", "login", "role", "active", "created_at", "updated_at"],
                "properties": {
                    "id": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807},
                    "login": {"type": "string", "minLength": 1, "maxLength": 128},
                    "role": {"type": "string", "enum": ["viewer", "operator", "admin"]},
                    "active": {"type": "boolean"},
                    "created_at": {"type": "string", "format": "date-time"},
                    "updated_at": {"type": "string", "format": "date-time"},
                },
            },
            "CreateUserRequest": {
                "type": "object",
                "required": ["login", "password", "role"],
                "properties": {
                    "login": {"type": "string", "minLength": 1, "maxLength": 128},
                    "password": {"type": "string", "minLength": 12, "maxLength": 128},
                    "role": {"type": "string", "enum": ["viewer", "operator", "admin"]},
                },
            },
            "UpdateUserRequest": {
                "type": "object",
                "properties": {
                    "role": {"type": "string", "enum": ["viewer", "operator", "admin"]},
                    "active": {"type": "boolean"},
                    "password": {"type": "string", "minLength": 12, "maxLength": 128},
                },
                "additionalProperties": False,
            },
            "Tyre": {
                "type": "object",
                "required": [
                    "id", "sku", "brand", "model", "size", "season",
                    "quantity", "minimum_stock", "created_at", "updated_at",
                ],
                "properties": {
                    "id": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807},
                    "sku": {"type": "string", "minLength": 1, "maxLength": 64},
                    "brand": {"type": "string", "minLength": 1, "maxLength": 100},
                    "model": {"type": "string", "minLength": 1, "maxLength": 100},
                    "size": {"type": "string", "minLength": 1, "maxLength": 32},
                    "season": {"type": "string", "enum": ["summer", "winter", "all_season"]},
                    "quantity": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807},
                    "minimum_stock": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807},
                    "created_at": {"type": "string", "format": "date-time"},
                    "updated_at": {"type": "string", "format": "date-time"},
                },
            },
            "CreateTyreRequest": {
                "type": "object",
                "required": ["sku", "brand", "model", "size", "season"],
                "properties": {
                    "sku": {"type": "string", "minLength": 1, "maxLength": 64},
                    "brand": {"type": "string", "minLength": 1, "maxLength": 100},
                    "model": {"type": "string", "minLength": 1, "maxLength": 100},
                    "size": {"type": "string", "minLength": 1, "maxLength": 32},
                    "season": {"type": "string", "enum": ["summer", "winter", "all_season"]},
                    "quantity": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807, "default": 0},
                    "minimum_stock": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807, "default": 0},
                },
            },
            "UpdateTyreRequest": {
                "type": "object",
                "properties": {
                    "sku": {"type": "string", "minLength": 1, "maxLength": 64},
                    "brand": {"type": "string", "minLength": 1, "maxLength": 100},
                    "model": {"type": "string", "minLength": 1, "maxLength": 100},
                    "size": {"type": "string", "minLength": 1, "maxLength": 32},
                    "season": {"type": "string", "enum": ["summer", "winter", "all_season"]},
                    "minimum_stock": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807},
                },
                "additionalProperties": False,
            },
            "StockAdjustmentRequest": {
                "type": "object",
                "required": ["delta"],
                "properties": {
                    "delta": {
                        "type": "integer",
                        "minimum": -9223372036854775807,
                        "maximum": 9223372036854775807,
                        "not": {"const": 0},
                    }
                },
                "additionalProperties": False,
            },
            "StockAdjustment": {
                "type": "object",
                "required": [
                    "id",
                    "tyre_id",
                    "actor_id",
                    "delta",
                    "quantity_before",
                    "quantity_after",
                    "created_at",
                ],
                "properties": {
                    "id": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807},
                    "tyre_id": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807},
                    "actor_id": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807},
                    "delta": {
                        "type": "integer",
                        "minimum": -9223372036854775807,
                        "maximum": 9223372036854775807,
                        "not": {"const": 0},
                    },
                    "quantity_before": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807},
                    "quantity_after": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807},
                    "created_at": {"type": "string", "format": "date-time"},
                },
            },
        },
    },
    "paths": {
        "/auth/login": {
            "post": {
                "tags": ["Authentication"],
                "summary": "Authenticate a user",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/LoginRequest"}}},
                },
                "responses": {
                    "200": {"description": "JWT issued", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/LoginResponse"}}}},
                    "400": {"description": "Invalid payload", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "401": {"description": "Invalid credentials", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "429": {"description": "Login rate limit exceeded"},
                },
            }
        },
        "/users": {
            "get": {
                "tags": ["Users"],
                "summary": "List users",
                "security": [{"BearerAuth": []}],
                "responses": {
                    "200": {"description": "Users", "content": {"application/json": {"schema": {"type": "object", "properties": {"items": {"type": "array", "items": {"$ref": "#/components/schemas/User"}}}}}}},
                    "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "403": {"description": "Forbidden", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
            "post": {
                "tags": ["Users"],
                "summary": "Create a user",
                "security": [{"BearerAuth": []}],
                "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/CreateUserRequest"}}}},
                "responses": {
                    "201": {"description": "User created", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/User"}}}},
                    "400": {"description": "Invalid payload", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "409": {"description": "Duplicate login", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
        },
        "/users/{user_id}": {
            "parameters": [{"name": "user_id", "in": "path", "required": True, "schema": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807}}],
            "patch": {
                "tags": ["Users"],
                "summary": "Update a user",
                "security": [{"BearerAuth": []}],
                "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/UpdateUserRequest"}}}},
                "responses": {
                    "200": {"description": "User updated", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/User"}}}},
                    "400": {"description": "Invalid payload", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "404": {"description": "User not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
        },
        "/tyres": {
            "get": {
                "tags": ["Tyres"],
                "summary": "List tyres",
                "security": [{"BearerAuth": []}],
                "parameters": [
                    {"name": "limit", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50}},
                    {"name": "offset", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807, "default": 0}},
                ],
                "responses": {
                    "200": {"description": "Tyres", "content": {"application/json": {"schema": {"type": "object", "properties": {"items": {"type": "array", "items": {"$ref": "#/components/schemas/Tyre"}}, "limit": {"type": "integer"}, "offset": {"type": "integer"}}}}}},
                    "400": {"description": "Invalid pagination", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
            "post": {
                "tags": ["Tyres"],
                "summary": "Create a tyre",
                "security": [{"BearerAuth": []}],
                "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/CreateTyreRequest"}}}},
                "responses": {
                    "201": {"description": "Tyre created", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Tyre"}}}},
                    "400": {"description": "Invalid payload", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "409": {"description": "Duplicate SKU", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
        },
        "/tyres/{tyre_id}": {
            "parameters": [{"name": "tyre_id", "in": "path", "required": True, "schema": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807}}],
            "get": {
                "tags": ["Tyres"],
                "security": [{"BearerAuth": []}],
                "summary": "Get a tyre",
                "responses": {
                    "200": {"description": "Tyre", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Tyre"}}}},
                    "404": {"description": "Tyre not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
            "patch": {
                "tags": ["Tyres"],
                "security": [{"BearerAuth": []}],
                "summary": "Update a tyre",
                "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/UpdateTyreRequest"}}}},
                "responses": {
                    "200": {"description": "Tyre updated", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Tyre"}}}},
                    "400": {"description": "Invalid payload", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "404": {"description": "Tyre not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
            "delete": {
                "tags": ["Tyres"],
                "security": [{"BearerAuth": []}],
                "summary": "Delete a tyre",
                "responses": {
                    "204": {"description": "Tyre deleted"},
                    "404": {"description": "Tyre not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "409": {"description": "Tyre has immutable stock adjustment history", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
        },
        "/tyres/{tyre_id}/stock-adjustments": {
            "parameters": [{"name": "tyre_id", "in": "path", "required": True, "schema": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807}}],
            "get": {
                "tags": ["Tyres"],
                "security": [{"BearerAuth": []}],
                "summary": "List stock adjustments for a tyre",
                "parameters": [
                    {"name": "limit", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50}},
                    {"name": "offset", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 0, "maximum": 9223372036854775807, "default": 0}},
                ],
                "responses": {
                    "200": {
                        "description": "Paginated stock adjustment history",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["items", "limit", "offset"],
                                    "properties": {
                                        "items": {"type": "array", "items": {"$ref": "#/components/schemas/StockAdjustment"}},
                                        "limit": {"type": "integer"},
                                        "offset": {"type": "integer"},
                                    },
                                }
                            }
                        },
                    },
                    "400": {"description": "Invalid pagination", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "404": {"description": "Tyre not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
            "post": {
                "tags": ["Tyres"],
                "security": [{"BearerAuth": []}],
                "summary": "Create a stock adjustment",
                "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/StockAdjustmentRequest"}}}},
                "responses": {
                    "201": {
                        "description": "Stock adjustment created and applied atomically",
                        "headers": {"Location": {"schema": {"type": "string"}, "description": "URI of the created adjustment"}},
                        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/StockAdjustment"}}},
                    },
                    "400": {"description": "Invalid payload", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "404": {"description": "Tyre not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "409": {"description": "Stock invariant violated", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
        },
        "/tyres/{tyre_id}/stock-adjustments/{adjustment_id}": {
            "parameters": [
                {"name": "tyre_id", "in": "path", "required": True, "schema": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807}},
                {"name": "adjustment_id", "in": "path", "required": True, "schema": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807}},
            ],
            "get": {
                "tags": ["Tyres"],
                "security": [{"BearerAuth": []}],
                "summary": "Get a stock adjustment",
                "responses": {
                    "200": {"description": "Stock adjustment", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/StockAdjustment"}}}},
                    "404": {"description": "Stock adjustment not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                },
            },
        },
    },
}

for path_item in OPENAPI_SCHEMA["paths"].values():
    for operation in path_item.values():
        if not isinstance(operation, dict) or "responses" not in operation:
            continue
        operation["responses"].setdefault(
            "429",
            {"$ref": "#/components/responses/RateLimited"},
        )
        operation["responses"].setdefault(
            "503",
            {"$ref": "#/components/responses/ServiceUnavailable"},
        )
        if "security" in operation:
            operation["responses"].setdefault(
                "401",
                {
                    "description": "Missing or invalid bearer token.",
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
                },
            )
            operation["responses"].setdefault(
                "403",
                {
                    "description": "The authenticated user's role is not permitted.",
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
                },
            )


@schema_bp.get("/openapi.json")
def openapi_json():
    return jsonify(OPENAPI_SCHEMA)


@schema_bp.get("/api/v1/openapi.json")
def versioned_openapi_json():
    return jsonify(OPENAPI_SCHEMA)


@schema_bp.get("/docs")
@schema_bp.get("/docs/")
def swagger_ui():
    nonce = token_urlsafe(24)
    response = make_response(
        render_template(
            "swagger_ui.html",
            nonce=nonce,
            spec_url=url_for("schema.openapi_json"),
            asset_version=SWAGGER_UI_VERSION,
        )
    )
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; "
        f"script-src 'self' 'nonce-{nonce}'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self' data:; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "base-uri 'none'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@schema_bp.get("/docs/assets/<version>/<path:filename>")
def swagger_asset(version: str, filename: str):
    if version != SWAGGER_UI_VERSION:
        abort(404)
    if filename not in SWAGGER_ASSETS:
        abort(404)
    static_dir = files("swagger_ui").joinpath("static")
    response = send_from_directory(
        str(static_dir),
        filename,
        max_age=31536000,
        conditional=True,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response
