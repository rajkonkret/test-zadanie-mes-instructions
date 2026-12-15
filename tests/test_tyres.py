from concurrent.futures import ThreadPoolExecutor

import pytest

from app.integer_bounds import SQLITE_INT_MAX


VALID_TYRE = {
    "sku": "TYRE-001",
    "brand": "Example",
    "model": "Road",
    "size": "225/45R17",
    "season": "summer",
    "quantity": 10,
    "minimum_stock": 2,
}


def create_tyre(client, payload=None, headers=None):
    body = VALID_TYRE if payload is None else payload
    return client.post("/api/v1/tyres", json=body, headers=headers)


def test_create_get_update_delete_tyre(client, auth_headers):
    created = create_tyre(
        client,
        {**VALID_TYRE, "quantity": 0},
        auth_headers["operator"],
    )
    assert created.status_code == 201
    tyre = created.get_json()
    assert tyre["sku"] == "TYRE-001"
    assert tyre["quantity"] == 0

    fetched = client.get(
        f"/api/v1/tyres/{tyre['id']}",
        headers=auth_headers["viewer"],
    )
    assert fetched.status_code == 200

    updated = client.patch(
        f"/api/v1/tyres/{tyre['id']}",
        json={"minimum_stock": 5, "brand": "Updated"},
        headers=auth_headers["operator"],
    )
    assert updated.status_code == 200
    assert updated.get_json()["minimum_stock"] == 5

    deleted = client.delete(
        f"/api/v1/tyres/{tyre['id']}",
        headers=auth_headers["admin"],
    )
    assert deleted.status_code == 204
    assert client.get(
        f"/api/v1/tyres/{tyre['id']}",
        headers=auth_headers["viewer"],
    ).status_code == 404


def test_duplicate_sku_is_conflict(client, auth_headers):
    assert create_tyre(client, headers=auth_headers["operator"]).status_code == 201
    duplicate = create_tyre(client, headers=auth_headers["operator"])
    assert duplicate.status_code == 409
    assert duplicate.get_json()["error"]["code"] == "conflict"


@pytest.mark.parametrize(
    ("payload", "status"),
    [
        ({}, 400),
        ({**VALID_TYRE, "season": "unknown"}, 400),
        ({**VALID_TYRE, "quantity": -1}, 400),
        ({**VALID_TYRE, "quantity": True}, 400),
    ],
)
def test_invalid_create_payload(client, payload, status, auth_headers):
    response = create_tyre(client, payload, auth_headers["operator"])
    assert response.status_code == status


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sku", "x" * 65),
        ("brand", "x" * 101),
        ("model", "x" * 101),
        ("size", "x" * 33),
        ("season", ["summer"]),
        ("sku", "bad\x00sku"),
    ],
)
def test_invalid_text_fields_return_400(client, auth_headers, field, value):
    payload = {**VALID_TYRE, field: value}
    response = create_tyre(client, payload, auth_headers["operator"])
    assert response.status_code == 400


def test_patch_rejects_non_string_season_and_overlong_text(client, auth_headers):
    created = create_tyre(client, headers=auth_headers["operator"])
    tyre_id = created.get_json()["id"]

    season_response = client.patch(
        f"/api/v1/tyres/{tyre_id}",
        json={"season": ["summer"]},
        headers=auth_headers["operator"],
    )
    assert season_response.status_code == 400

    brand_response = client.patch(
        f"/api/v1/tyres/{tyre_id}",
        json={"brand": "x" * 101},
        headers=auth_headers["operator"],
    )
    assert brand_response.status_code == 400


def test_stock_adjustment_is_atomic_and_nonnegative(client, auth_headers):
    tyre_id = create_tyre(client, headers=auth_headers["operator"]).get_json()["id"]

    received = client.post(
        f"/api/v1/tyres/{tyre_id}/stock-adjustments",
        json={"delta": 5},
        headers=auth_headers["operator"],
    )
    assert received.status_code == 201
    adjustment = received.get_json()
    assert adjustment["tyre_id"] == tyre_id
    assert adjustment["delta"] == 5
    assert adjustment["quantity_before"] == 10
    assert adjustment["quantity_after"] == 15
    assert adjustment["actor_id"] > 0
    assert received.headers["Location"] == f"/api/v1/tyres/{tyre_id}/stock-adjustments/{adjustment['id']}"

    issued = client.post(
        f"/api/v1/tyres/{tyre_id}/stock-adjustments",
        json={"delta": -20},
        headers=auth_headers["operator"],
    )
    assert issued.status_code == 409
    assert issued.get_json()["error"]["code"] == "insufficient_stock"

    remaining = client.get(
        f"/api/v1/tyres/{tyre_id}",
        headers=auth_headers["viewer"],
    )
    assert remaining.get_json()["quantity"] == 15

    listed = client.get(
        f"/api/v1/tyres/{tyre_id}/stock-adjustments",
        headers=auth_headers["viewer"],
    )
    assert listed.status_code == 200
    history = listed.get_json()["items"]
    assert len(history) == 2
    assert history[0]["quantity_before"] == 10
    assert history[0]["quantity_after"] == 15
    assert history[1]["quantity_before"] == 0
    assert history[1]["quantity_after"] == 10
    assert listed.get_json()["limit"] == 50

    fetched = client.get(
        received.headers["Location"],
        headers=auth_headers["viewer"],
    )
    assert fetched.status_code == 200
    assert fetched.get_json() == adjustment


def test_stock_adjustment_history_is_scoped_and_prevents_tyre_deletion(client, auth_headers):
    tyre_id = create_tyre(client, headers=auth_headers["operator"]).get_json()["id"]
    other_tyre_id = create_tyre(
        client,
        {**VALID_TYRE, "sku": "TYRE-002"},
        auth_headers["operator"],
    ).get_json()["id"]
    adjustment = client.post(
        f"/api/v1/tyres/{tyre_id}/stock-adjustments",
        json={"delta": 1},
        headers=auth_headers["operator"],
    ).get_json()

    wrong_parent = client.get(
        f"/api/v1/tyres/{other_tyre_id}/stock-adjustments/{adjustment['id']}",
        headers=auth_headers["viewer"],
    )
    assert wrong_parent.status_code == 404

    deleted = client.delete(
        f"/api/v1/tyres/{tyre_id}",
        headers=auth_headers["admin"],
    )
    assert deleted.status_code == 409
    assert deleted.get_json()["error"]["code"] == "tyre_has_stock_adjustments"

    old_route = client.post(
        f"/api/v1/tyres/{tyre_id}/adjust",
        json={"delta": 1},
        headers=auth_headers["operator"],
    )
    assert old_route.status_code == 404


def test_stock_adjustment_requires_operator_role_and_valid_pagination(client, auth_headers):
    tyre_id = create_tyre(client, headers=auth_headers["operator"]).get_json()["id"]
    assert client.post(
        f"/api/v1/tyres/{tyre_id}/stock-adjustments",
        json={"delta": 1},
        headers=auth_headers["viewer"],
    ).status_code == 403
    assert client.get(
        f"/api/v1/tyres/{tyre_id}/stock-adjustments?limit=101",
        headers=auth_headers["viewer"],
    ).status_code == 400


def test_concurrent_stock_adjustments_preserve_audited_quantity_transitions(app, auth_headers):
    with app.app_context():
        tyre_id = create_tyre(
            app.test_client(),
            {**VALID_TYRE, "quantity": 0},
            headers=auth_headers["operator"],
        ).get_json()["id"]

    def adjust_stock():
        with app.test_client() as concurrent_client:
            return concurrent_client.post(
                f"/api/v1/tyres/{tyre_id}/stock-adjustments",
                json={"delta": 1},
                headers=auth_headers["operator"],
            )

    with ThreadPoolExecutor(max_workers=4) as executor:
        responses = list(executor.map(lambda _index: adjust_stock(), range(4)))

    assert [response.status_code for response in responses] == [201] * 4
    with app.app_context():
        history = app.test_client().get(
            f"/api/v1/tyres/{tyre_id}/stock-adjustments?limit=100",
            headers=auth_headers["viewer"],
        ).get_json()["items"]
        tyre = app.test_client().get(
            f"/api/v1/tyres/{tyre_id}",
            headers=auth_headers["viewer"],
        ).get_json()

    assert tyre["quantity"] == 4
    assert len(history) == 4
    transitions = sorted(history, key=lambda adjustment: adjustment["id"])
    assert [
        (adjustment["quantity_before"], adjustment["quantity_after"])
        for adjustment in transitions
    ] == [(0, 1), (1, 2), (2, 3), (3, 4)]


def test_pagination_and_not_found(client, auth_headers):
    headers = auth_headers["viewer"]
    assert client.get("/api/v1/tyres?limit=101", headers=headers).status_code == 400
    assert client.get("/api/v1/tyres?offset=-1", headers=headers).status_code == 400
    assert client.get("/api/v1/tyres/999", headers=headers).status_code == 404


def test_quantity_upper_bound_and_overflow(client, auth_headers):
    at_maximum = {
        **VALID_TYRE,
        "sku": "TYRE-MAX",
        "quantity": SQLITE_INT_MAX,
        "minimum_stock": SQLITE_INT_MAX,
    }
    assert create_tyre(client, at_maximum, auth_headers["operator"]).status_code == 201

    over_maximum = {
        **VALID_TYRE,
        "sku": "TYRE-OVER",
        "quantity": SQLITE_INT_MAX + 1,
    }
    response = create_tyre(client, over_maximum, auth_headers["operator"])
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_payload"


def test_minimum_stock_upper_bound_and_id_bound(client, auth_headers):
    at_maximum = {
        **VALID_TYRE,
        "sku": "MIN-MAX",
        "minimum_stock": SQLITE_INT_MAX,
    }
    assert create_tyre(client, at_maximum, auth_headers["operator"]).status_code == 201

    response = client.patch(
        "/api/v1/tyres/1",
        json={"minimum_stock": SQLITE_INT_MAX + 1},
        headers=auth_headers["operator"],
    )
    assert response.status_code in (400, 404)

    oversized_id = str(SQLITE_INT_MAX + 1)
    assert client.get(
        f"/api/v1/tyres/{oversized_id}",
        headers=auth_headers["viewer"],
    ).status_code == 404


def test_stock_delta_and_positive_overflow(client, auth_headers):
    created = create_tyre(client, headers=auth_headers["operator"])
    tyre_id = created.get_json()["id"]

    oversized_delta = client.post(
        f"/api/v1/tyres/{tyre_id}/stock-adjustments",
        json={"delta": SQLITE_INT_MAX + 1},
        headers=auth_headers["operator"],
    )
    assert oversized_delta.status_code == 400

    overflow = client.post(
        f"/api/v1/tyres/{tyre_id}/stock-adjustments",
        json={"delta": SQLITE_INT_MAX},
        headers=auth_headers["operator"],
    )
    assert overflow.status_code == 409


def test_bearer_required_and_api_key_rejected(tmp_path):
    app = __import__("app").create_app(
        {
            "TESTING": True,
            "DATABASE_URL": f"sqlite+pysqlite:///{tmp_path / 'secured.db'}",
            "JWT_SECRET": "production-test-secret-at-least-32-bytes",
        }
    )
    client = app.test_client()
    assert client.get("/api/v1/tyres").status_code == 401
    assert client.get(
        "/api/v1/tyres",
        headers={"X-API-Key": "test-secret"},
    ).status_code == 401


def test_general_api_rate_limit_returns_429(tmp_path):
    app = __import__("app").create_app({
        "TESTING": True,
        "DATABASE_URL": f"sqlite+pysqlite:///{tmp_path / 'api-limit.db'}",
        "JWT_SECRET": "test-only-secret-with-at-least-32-bytes",
        "RATE_LIMIT_GENERAL_LIMIT": 2,
        "RATE_LIMIT_GENERAL_WINDOW": 60,
    })
    client = app.test_client()

    assert client.get("/api/v1/tyres").status_code == 401
    assert client.get("/api/v1/tyres").status_code == 401
    limited = client.get("/api/v1/tyres")
    assert limited.status_code == 429
    assert limited.headers["Retry-After"].isdigit()
