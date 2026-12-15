# Architecture

The implementation is a modular Flask application factory with a REST Blueprint and direct SQLAlchemy persistence.

```text
HTTP/JSON -> Flask Blueprint -> SQLAlchemy session -> SQLite
```

- The application factory owns environment configuration and extension lifecycle.
- Routes validate boundaries and translate domain failures to JSON.
- SQLAlchemy models enforce uniqueness and non-negative quantity constraints.
- Stock adjustments use a conditional SQL update to avoid negative stock in a transaction.
- SQLite is the sole database for the single-tenant deployment.
- Login creates a short-lived JWT; protected endpoints validate claims and reload the active user.
- Viewer/operator/admin role checks are server-side allowlists applied to every protected route.
- OpenAPI 3.1 is exposed at `/openapi.json` and `/api/v1/openapi.json`.
- Swagger UI is self-hosted at `/docs/` from a pinned, versioned package; the UI has a restrictive CSP and sends no CDN requests.

## Main risks

- SQLite write concurrency is bounded by its lock behavior.
- JWT signing-key custody and rotation are operator responsibilities.
- JWT revocation and MFA are not implemented; short-lived tokens limit compromise exposure.
- Single-tenant role authorization is implemented, but independent assurance is required.
- No backup or recovery automation exists yet.
