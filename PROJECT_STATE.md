# Project state — test zadanie

Status: IN DEVELOPMENT / tyre API and JWT role authorization implemented, release gates not verified.

## ## Verified facts
- Repository has no Git metadata.
- Stack: Flask 3.1.3, Python 3.14.2, SQLAlchemy 2.0.44, Alembic 1.17.2, SQLite.
- Interface: REST API only; isolation: Single-tenant.
- MES: L3.
- No application existed before this milestone.

## Implemented
- Flask application factory.
- Tyre CRUD and atomic stock-adjust endpoint.
- Database constraints and Alembic migration.
- JWT bearer authentication and viewer/operator/admin role authorization.
- Admin-only user management and password hashing.
- Positive and negative pytest integration tests.
- Signed 64-bit integer boundary validation for tyre quantities, deltas, IDs and JWT subjects.
- Migration `0003_sqlite_integer_checks` adds upper bounds for tyre quantities and minimum stock.

## Next steps
- Establish CI and independent review.
- Complete concurrent SQLite, backup/recovery and load/soak verification.
- Complete staging DAST, supply-chain and L3 assurance gates.
- Add login rate limiting and MFA if required by the final security policy.

## Evidence
- `python3 -m pytest`: 14 passed.
- `python3 -m pytest`: 18 passed after SQLite integer-overflow regression coverage.
- Alembic upgrade/downgrade to revisions `0001_create_tyres` and `0002_create_users`: passed.
- Alembic upgrade/downgrade through `0003_sqlite_integer_checks`: passed; upper-bound constraints verified in SQLite DDL.
- `pip-audit -r requirements.txt --require-hashes`: no known vulnerabilities at verification time.
- `bandit -q -r app migrations`: exit 0, no findings reported.
- No production approval, independent review, DAST, load test or recovery evidence exists.
