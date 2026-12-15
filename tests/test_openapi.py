from app.api.schema import OPENAPI_SCHEMA


def test_openapi_schema_endpoint(client):
    for path in ("/openapi.json", "/api/v1/openapi.json"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.content_type.startswith("application/json")
        document = response.get_json()
        assert document["openapi"] == "3.1.0"
        assert document["info"]["version"] == "1.0.0"
        assert "/tyres" in document["paths"]
        assert "/tyres/{tyre_id}/adjust" in document["paths"]


def test_openapi_has_security_and_error_schemas():
    assert "BearerAuth" in OPENAPI_SCHEMA["components"]["securitySchemes"]
    assert "Error" in OPENAPI_SCHEMA["components"]["schemas"]

    login = OPENAPI_SCHEMA["paths"]["/auth/login"]["post"]
    assert "401" in login["responses"]
    assert "429" in login["responses"]

    tyre_create = OPENAPI_SCHEMA["paths"]["/tyres"]["post"]
    assert {"BearerAuth": []} in tyre_create["security"]
