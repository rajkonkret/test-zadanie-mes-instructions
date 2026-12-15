# Security Review — L3 Authorization Implementation

Review date: 2026-12-15

## Scope

The review covers the Flask tyre warehouse REST API, JWT authentication, user roles,
password handling, user administration, SQLite persistence, migrations and audit logging.

This report records findings from automated independent-review agents. It does not
replace an independent human security review or sector-specific L3 assurance.

## Findings

| # | Severity | File | Lines | Vulnerability | Confidence |
|---|----------|------|-------|---------------|------------|
| 1 | CRITICAL | app/__init__.py | 20 | Production startup accepts the known fallback JWT signing secret, allowing forged bearer tokens. | 10/10 |
| 2 | HIGH | app/database.py | 20 | Runtime `create_all()` bypasses Alembic migration state and can create schema outside migration control. | 9/10 |
| 3 | HIGH | app/__init__.py | 31-43 | Bootstrap administrator passwords bypass the normal minimum-length policy. | 9/10 |
| 4 | MEDIUM | app/auth.py | 32-45, 72-82 | Password or role changes and account deactivation do not immediately invalidate existing JWTs. | 9/10 |
| 5 | MEDIUM | app/api/tyres.py | 49-158 | Tyre mutations and deletions lack actor-attributed structured audit events. | 9/10 |
| 6 | MEDIUM | app/api/auth.py | 83 | User updates can remove the final active administrator without a database invariant or guard. | 9/10 |
| 7 | MEDIUM | tests/test_auth.py | 23 | Tests do not cover expired tokens or reuse after role or active-state changes. | 9/10 |

## Required follow-up

1. Remove the fallback JWT secret and fail startup when `JWT_SECRET` is absent.
2. Make Alembic the sole schema owner; remove runtime `create_all()`.
3. Apply the password policy to bootstrap credentials.
4. Add password/session-version or revocation state and reject stale tokens.
5. Add structured actor-attributed audit events for tyre mutations.
6. Reject self-demotion, self-deactivation and final-administrator removal.
7. Add expired-token and active-role-state regression tests.

## Remediation status

- Finding 1: partial/closed by removing the fallback JWT secret outside test mode.
- Finding 2: runtime `create_all()` is now test-only; production startup does not create schema.
- Finding 3: bootstrap administrator passwords now use the 12-128-character policy.
- Finding 4: remains open; JWT revocation/session versioning is required.
- Finding 5: remains open; tyre mutation audit events are required.
- Finding 6: remains open; final-active-administrator guards are required.
- Finding 7: remains open; expired and stale-token reuse tests are required.
- Abuse controls: SQLite-backed fixed-window rate limits added for login and API traffic.

## Release status

Release status remains NOT READY. The findings require remediation and regression
testing before independent human approval. Passing local tests does not certify
production security or L3 compliance.
