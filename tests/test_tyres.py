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
    created = create_tyre(client, headers=auth_headers["operator"])
    assert created.status_code == 201
    tyre = created.get_json()
    assert tyre["sku"] == "TYRE-001"
    assert tyre["quantity"] == 10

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


def test_stock_adjustment_is_atomic_and_nonnegative(client, auth_headers):
    tyre_id = create_tyre(client, headers=auth_headers["operator"]).get_json()["id"]

    received = client.post(
        f"/api/v1/tyres/{tyre_id}/adjust",
        json={"delta": 5},
        headers=auth_headers["operator"],
    )
    assert received.status_code == 200
    assert received.get_json()["quantity"] == 15

    issued = client.post(
        f"/api/v1/tyres/{tyre_id}/adjust",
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
        f"/api/v1/tyres/{tyre_id}/adjust",
        json={"delta": SQLITE_INT_MAX + 1},
        headers=auth_headers["operator"],
    )
    assert oversized_delta.status_code == 400

    overflow = client.post(
        f"/api/v1/tyres/{tyre_id}/adjust",
        json={"delta": SQLITE_INT_MAX},
        headers=auth_headers["operator"],
    )
    assert overflow.status_code == 409


def test_bearer_required_and_api_key_rejected(tmp_path):
    app = __import__("app").create_app(
        {
            "TESTING": False,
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
