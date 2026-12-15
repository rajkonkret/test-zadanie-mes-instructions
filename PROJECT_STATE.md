# Project state — test zadanie

Status: IN DEVELOPMENT / tyre API and JWT role authorization implemented, release gates not verified.

## Verified facts
- Repository is a Git working tree; unrelated existing modifications and untracked IDE/cache files are preserved.
- Stack: Flask 3.1.3, Python 3.14.2, SQLAlchemy 2.0.44, Alembic 1.17.2, SQLite.
- Interface: REST API only; isolation: Single-tenant.
- MES: L3.
- Application is implemented; release gates remain unverified.

## Implemented
- Flask application factory.
- Tyre CRUD and atomic, auditable stock-adjustment resources.
- Database constraints and Alembic migration.
- JWT bearer authentication and viewer/operator/admin role authorization.
- Admin-only user management and password hashing.
- Positive and negative pytest integration tests.
- Signed 64-bit integer boundary validation for tyre quantities, deltas, IDs and JWT subjects.
- Strict text, enum, boolean and password-boundary validation across tyre and user endpoints.
- Request size limited to 64 KB.
- SQLite-backed login and API rate limits.
- OpenAPI 3.1 contract and API compatibility policy.
- Immutable stock adjustment history records actor, delta, before/after quantities and timestamp; tyre deletion is restricted while history exists.
- Self-hosted Swagger UI at `/docs/`, package-pinned and served with versioned cacheable assets and restrictive CSP.
- Executable `run.sh` applies pending Alembic migrations and starts Gunicorn; first run prompts securely for initial admin credentials.
- Login: 5 attempts per 60 seconds per IP and login.
- API: 60 requests per 60 seconds per IP.
- Migration `0004_text_checks` adds tyre/user text, enum and login constraints.
- Migration `0003_sqlite_integer_checks` adds upper bounds for tyre quantities and minimum stock.
- Migration `0006_stock_adjustments` creates indexed adjustment history with foreign-key retention constraints.

## Next steps
- Establish CI and independent review.
- Expand concurrent SQLite coverage and complete backup/recovery and load/soak verification.
- Complete staging DAST, supply-chain and L3 assurance gates.
- Add login rate limiting and MFA if required by the final security policy.

## Evidence
- `python3 -m pytest`: 14 passed.
- `python3 -m pytest`: 18 passed after SQLite integer-overflow regression coverage.
- `python3 -m pytest`: 34 passed after text, enum, boolean and password boundary coverage.
- `python3 -m pytest`: 36 passed after SQLite login and API rate-limit coverage.
- `python3 -m pytest`: 38 passed after OpenAPI contract coverage.
- `python3 -m pytest`: 40 passed after self-hosted Swagger UI, CSP, asset and cache-header coverage.
- `.venv/bin/python -m pytest -q`: 43 passed after stock adjustment resource/history and SQLite concurrency coverage.
- `bandit -q -r app migrations && .venv/bin/python -m pip check`: exit 0; no findings or dependency conflicts.
- `pip-audit -r requirements.txt --require-hashes`: no known vulnerabilities.
- Alembic migration `0006_stock_adjustments`: upgrade/downgrade on temporary SQLite preserved existing stock and created no fabricated historical adjustments.
- Concurrent SQLite adjustment regression: passed five consecutive runs with four concurrent writers.
- `git diff --check`: exit 0.
- Alembic upgrade/downgrade to revisions `0001_create_tyres` and `0002_create_users`: passed.
- Alembic upgrade/downgrade through `0003_sqlite_integer_checks`: passed; upper-bound constraints verified in SQLite DDL.
- Alembic upgrade/downgrade through `0004_text_checks`: passed.
- No production approval, independent review, DAST, load test or recovery evidence exists.
