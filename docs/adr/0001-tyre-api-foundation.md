# ADR: Tyre warehouse API foundation

Status: superseded
Owner / reviewers / date: Radoslaw Janiak / independent reviewer required / 2026-12-15

## Context

The repository was a new MES L3 template with no application requirements or implementation. A first release is needed for a single-tenant tyre warehouse REST API.

## Alternatives

1. Flask with direct SQLAlchemy and SQLite: simple, selected stack, clear transactions.
2. Flask-SQLAlchemy: convenient but adds an unselected project integration.
3. FastAPI: not selected and would conflict with the profile.

## Decision

Use Flask application factory, explicit JSON Blueprint routes, SQLAlchemy 2.0, Alembic and SQLite.
This decision originally used a shared API key boundary. It is superseded by ADR 0002,
which replaces the shared key with JWT identities and role authorization.

## Impacts

- Security: fail closed outside test mode; parameterized SQL; database constraints.
- Performance: bounded pagination; no N+1 operations.
- Reliability: migrations; non-negative stock invariant; explicit transactions.
- Operations: JWT signing secret, database URL and application configuration are environment settings.

## Tests and monitoring

pytest integration tests; structured operation logs and metrics remain to be implemented. SQLite migration freshness and backup restoration remain release gates.

## Compatibility and rollback

New database schema only. Rollback via Alembic downgrade 0001 to no table.

## Residual risks

JWT revocation, MFA and independent L3 review remain outstanding; see ADR 0002.
