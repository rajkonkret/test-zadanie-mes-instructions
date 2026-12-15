# Threat model

Scope: first-release tyre warehouse REST API.
Owner: project owner; independent reviewer required.

## Assets

- Stock quantities and warehouse records
- SKU uniqueness and inventory integrity
- Deployment API secret
- SQLite database file

## Actors

- Authorized API client with deployment API key
- Untrusted network caller
- Operator with filesystem/database access

## Trust boundaries

1. HTTP to Flask application
2. Application to SQLite
3. Operator environment to deployment process

## Threats and controls

| Threat | Likelihood / impact | Control | Verification | Residual risk | Owner |
|---|---|---|---|---|---|
| Unauthorized API mutation | Medium / High | Production API key fail closed | 401 and valid-key tests | Shared secret and no identity model | Project owner |
| SQL injection | Low / High | SQLAlchemy parameterized queries | Security review/SAST | None known in maintained code | Maintainer |
| Duplicate or inconsistent SKU | Medium / Medium | Database unique constraint | Duplicate test | Concurrent create behavior verified by DB | Maintainer |
| Negative inventory | Medium / High | Database check plus conditional update | Positive/negative tests | SQLite transaction behavior requires concurrency test | Maintainer |
| Secret exposure | Low / High | Environment-only secret | Secret scan | Environment rotation/process remains operator-owned | Operator |
| Unbounded listing | Medium / Medium | limit 1-100 | Pagination tests | No global throughput limit | Maintainer |
| Database loss | Medium / High | Migrations and backup procedure not implemented | NOT VERIFIED | Blocking operational risk | Operator |

## ASVS mapping

- V2/V6 authentication and secret handling: shared API key boundary; MFA excluded as no user accounts.
- V4 access control: single-tenant shared API boundary; no object roles.
- V5 input validation: JSON validation and parameterized SQL.
- V7 error handling/logging: JSON errors; audit logging not implemented.
- V11 business logic: non-negative stock and transaction control.
- V14 configuration: fail closed outside test mode.
