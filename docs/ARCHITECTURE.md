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

## Main risks

- SQLite write concurrency is bounded by its lock behavior.
- The API-key scheme is a shared deployment secret, not a user identity system.
- No independent authentication, MFA or object-level authorization exists.
- No backup or recovery automation exists yet.
