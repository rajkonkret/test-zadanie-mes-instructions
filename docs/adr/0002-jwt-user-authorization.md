# ADR: JWT user authorization

Status: accepted
Owner / reviewers / date: Radoslaw Janiak / independent reviewer required / 2026-12-15

## Context

The initial implementation used a shared API key. It authenticated a deployment caller but did not identify a person or distinguish permissions. The warehouse now requires individual accounts and least-privilege role checks.

## Alternatives

1. PyJWT bearer tokens with short expiry: matches the REST contract and selected Flask ecosystem.
2. Flask session cookies: possible for browser-oriented applications but unnecessary for this REST-only service.
3. External identity provider: stronger identity options, but no provider or operational requirements were selected.
4. Role checks based on login name: insecure and too implicit.

## Decision

Use PyJWT with signed, short-lived access tokens. Store users and password hashes in SQLite. Require a server-side role allowlist for every protected tyre and user-management endpoint.

Roles:

- `viewer`: read inventory.
- `operator`: create, update and adjust inventory.
- `admin`: delete inventory and manage users.

## Security / data / performance impact

- Passwords are hashed with Werkzeug.
- JWT claims validate issuer, audience, expiry and required role.
- Every request reloads the active user and verifies its current role.
- Signing secrets and short-lived credentials require environment secret management.
- Reads use one unique user lookup and one domain query.

## Tests and monitoring

Tests cover login, invalid credentials, malformed/tampered/expired tokens, inactive users, role denial and admin user management. Authentication and authorization events are logged without passwords or tokens.

## Compatibility and rollback

The shared `X-API-Key` behavior is removed. Clients must authenticate through `/api/v1/auth/login`. Alembic revision `0002_create_users` is reversible, while tyre data remains unaffected.

## Residual risks

No refresh-token lifecycle, MFA, password reset, brute-force rate limiting or immediate JWT revocation is implemented. Independent security review and rate-limiting requirements remain.
