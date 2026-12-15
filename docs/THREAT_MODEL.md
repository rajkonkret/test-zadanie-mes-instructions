# Threat model

Scope: first-release tyre warehouse REST API.
Owner: project owner; independent reviewer required.

## Assets

- Stock quantities and warehouse records
- User identities, password hashes and role assignments
- SKU uniqueness and inventory integrity
- JWT signing secret and operator bootstrap credentials
- SQLite database file

## Actors

- Authenticated user with a short-lived JWT
- Operator or administrator with role-restricted permissions
- Untrusted network caller
- Operator with filesystem/database access

## Trust boundaries

1. HTTP to Flask application
2. Application to SQLite
3. Operator environment to deployment process

## Threats and controls

| Threat | Likelihood / impact | Control | Verification | Residual risk | Owner |
|---|---|---|---|---|---|
| Unauthorized API mutation | Medium / High | JWT fail closed plus server-side role checks | 401/403 and role-matrix tests | Compromise remains bounded by short expiry and secret custody | Project owner |
| Stolen bearer token | Medium / High | 15-minute default expiry, issuer/audience validation and inactive-user checks | Tampered/malformed/expired-token tests | No refresh or revocation list; token remains valid until expiry | Project owner |
| Privilege escalation | Medium / High | Server-side role allowlists for every endpoint | Wrong-role and user-management tests | Password reset and MFA remain excluded | Maintainer |
| Password compromise | Medium / High | 12-128-character policy, hashed passwords and per-IP/login throttling | Negative login and 429 tests | MFA and account lockout policy remain not implemented | Operator |
| SQL injection | Low / High | SQLAlchemy parameterized queries | Security review/SAST | None known in maintained code | Maintainer |
| Duplicate or inconsistent SKU | Medium / Medium | Database unique constraint | Duplicate test | Concurrent create behavior verified by DB | Maintainer |
| Negative inventory | Medium / High | Database check plus conditional update | Positive/negative tests | SQLite transaction behavior requires concurrency test | Maintainer |
| Secret exposure | Low / High | Environment-only secret | Secret scan | Environment rotation/process remains operator-owned | Operator |
| Unbounded listing | Medium / Medium | limit 1-100 | Pagination tests | No global throughput limit | Maintainer |
| SQLite integer overflow | Medium / High | Signed 64-bit validation and database CHECK constraints | Boundary and stock-overflow tests | Future integer fields require re-use of the shared boundary helper | Maintainer |
| Database loss | Medium / High | Migrations and backup procedure not implemented | NOT VERIFIED | Blocking operational risk | Operator |

## ASVS mapping

- V2/V6 authentication and secret handling: short-lived JWT, hashed passwords, 32-byte signing secret; MFA excluded.
- V4 access control: single-tenant role checks on every protected endpoint.
- V5 input validation: JSON validation and parameterized SQL.
- V7 error handling/logging: JSON errors and redacted authentication/authorization events.
- V11 business logic: non-negative stock and transaction control.
- V14 configuration: fail closed outside test mode.
