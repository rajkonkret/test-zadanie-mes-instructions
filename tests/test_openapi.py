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
        assert "/tyres/{tyre_id}/stock-adjustments" in document["paths"]
        assert "/tyres/{tyre_id}/stock-adjustments/{adjustment_id}" in document["paths"]
        assert "/tyres/{tyre_id}/adjust" not in document["paths"]


def test_openapi_has_security_and_error_schemas():
    assert "BearerAuth" in OPENAPI_SCHEMA["components"]["securitySchemes"]
    assert "Error" in OPENAPI_SCHEMA["components"]["schemas"]

    login = OPENAPI_SCHEMA["paths"]["/auth/login"]["post"]
    assert "401" in login["responses"]
    assert "429" in login["responses"]
    assert "Retry-After" in OPENAPI_SCHEMA["components"]["responses"]["RateLimited"]["headers"]

    tyre_create = OPENAPI_SCHEMA["paths"]["/tyres"]["post"]
    assert {"BearerAuth": []} in tyre_create["security"]
    assert "401" in tyre_create["responses"]
    assert "403" in tyre_create["responses"]


def test_swagger_ui_is_self_hosted_and_hardened(client):
    response = client.get("/docs/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "/docs/assets/25.7.1/swagger-ui-bundle.js" in html
    assert "/docs/assets/25.7.1/swagger-ui.css" in html
    assert "https://" not in html
    assert "persistAuthorization: false" in html

    csp = response.headers["Content-Security-Policy"]
    assert "connect-src 'self'" in csp
    assert "script-src 'self' 'nonce-" in csp
    assert "unsafe-eval" not in csp
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cache-Control"] == "no-store"


def test_swagger_assets_are_served_from_locked_package(client):
    for filename, expected_type in (
        ("swagger-ui-bundle.js", "javascript"),
        ("swagger-ui-standalone-preset.js", "javascript"),
        ("swagger-ui.css", "text/css"),
        ("favicon-32x32.png", "image/png"),
    ):
        response = client.get(f"/docs/assets/25.7.1/{filename}")
        assert response.status_code == 200
        assert expected_type in response.content_type
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert "max-age=31536000" in response.headers["Cache-Control"]

    assert client.get("/docs/assets/25.7.1/../swagger-ui.css").status_code == 404
    assert client.get("/docs/assets/old/swagger-ui.css").status_code == 404
