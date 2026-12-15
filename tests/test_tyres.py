import pytest


VALID_TYRE = {
    "sku": "TYRE-001",
    "brand": "Example",
    "model": "Road",
    "size": "225/45R17",
    "season": "summer",
    "quantity": 10,
    "minimum_stock": 2,
}


def create_tyre(client, payload=None):
    body = VALID_TYRE if payload is None else payload
    return client.post("/api/v1/tyres", json=body)


def test_create_get_update_delete_tyre(client):
    created = create_tyre(client)
    assert created.status_code == 201
    tyre = created.get_json()
    assert tyre["sku"] == "TYRE-001"
    assert tyre["quantity"] == 10

    fetched = client.get(f"/api/v1/tyres/{tyre['id']}")
    assert fetched.status_code == 200

    updated = client.patch(
        f"/api/v1/tyres/{tyre['id']}",
        json={"minimum_stock": 5, "brand": "Updated"},
    )
    assert updated.status_code == 200
    assert updated.get_json()["minimum_stock"] == 5

    deleted = client.delete(f"/api/v1/tyres/{tyre['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/tyres/{tyre['id']}").status_code == 404


def test_duplicate_sku_is_conflict(client):
    assert create_tyre(client).status_code == 201
    duplicate = create_tyre(client)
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
def test_invalid_create_payload(client, payload, status):
    response = create_tyre(client, payload)
    assert response.status_code == status


def test_stock_adjustment_is_atomic_and_nonnegative(client):
    tyre_id = create_tyre(client).get_json()["id"]

    received = client.post(
        f"/api/v1/tyres/{tyre_id}/adjust",
        json={"delta": 5},
    )
    assert received.status_code == 200
    assert received.get_json()["quantity"] == 15

    issued = client.post(
        f"/api/v1/tyres/{tyre_id}/adjust",
        json={"delta": -20},
    )
    assert issued.status_code == 409
    assert issued.get_json()["error"]["code"] == "insufficient_stock"

    remaining = client.get(f"/api/v1/tyres/{tyre_id}")
    assert remaining.get_json()["quantity"] == 15


def test_pagination_and_not_found(client):
    assert client.get("/api/v1/tyres?limit=101").status_code == 400
    assert client.get("/api/v1/tyres?offset=-1").status_code == 400
    assert client.get("/api/v1/tyres/999").status_code == 404


def test_api_token_required_in_production_mode(tmp_path):
    app = __import__("app").create_app(
        {
            "TESTING": False,
            "DATABASE_URL": f"sqlite+pysqlite:///{tmp_path / 'secured.db'}",
            "API_TOKEN": "test-secret",
        }
    )
    client = app.test_client()
    assert client.get("/api/v1/tyres").status_code == 401
    assert client.get(
        "/api/v1/tyres",
        headers={"X-API-Key": "test-secret"},
    ).status_code == 200
