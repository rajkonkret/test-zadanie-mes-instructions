# Tyre Warehouse REST API

REST API for a single-tenant tyre warehouse. The first release supports tyre CRUD and audited stock adjustment resources.

## Requirements

- Python 3.14
- SQLite
- Linux/macOS shell

## Setup

Prepare the environment once:

```bash
python3 -m venv .venv
.venv/bin/pip install --require-hashes -r requirements.txt
```

Start the application:

```bash
./run.sh
```

`run.sh` applies pending Alembic migrations and starts Gunicorn on `127.0.0.1:8000`.
It generates a random JWT signing key on first run and stores it in `.secrets/jwt_secret`
with restricted permissions; later starts reuse it. On the first run, it prompts for an
administrator login and password without echoing the password. The administrator password
must contain at least 12 characters. Environment-provided bootstrap passwords are validated
before Gunicorn starts.
Set `HOST`, `PORT` or `DATABASE_URL` to override defaults. The key is git-ignored; back it
up securely and do not delete or regenerate it unless intentionally rotating the signing key.

## API

The machine-readable OpenAPI 3.1 contract is available at:

- Swagger UI: `/docs/`
- `/openapi.json`
- `/api/v1/openapi.json`

API compatibility rules are documented in `docs/API_COMPATIBILITY.md`.

Most endpoints require `Authorization: Bearer <access_token>`.
Authenticate with `POST /api/v1/auth/login`.

Role permissions:

- `viewer`: list and read tyres and stock adjustment history
- `operator`: create, update and adjust tyre stock
- `admin`: all operator actions, delete tyres and manage users

- `POST /api/v1/auth/login`
- `GET /api/v1/users`
- `POST /api/v1/users`
- `PATCH /api/v1/users/<id>`
- `POST /api/v1/tyres`
- `GET /api/v1/tyres?limit=50&offset=0`
- `GET /api/v1/tyres/<id>`
- `PATCH /api/v1/tyres/<id>`
- `DELETE /api/v1/tyres/<id>`
- `POST /api/v1/tyres/<id>/stock-adjustments`
- `GET /api/v1/tyres/<id>/stock-adjustments?limit=50&offset=0`
- `GET /api/v1/tyres/<id>/stock-adjustments/<adjustment_id>`

Create tyre payload:

```json
{
  "sku": "TYRE-001",
  "brand": "Example",
  "model": "Road",
  "size": "225/45R17",
  "season": "summer",
  "quantity": 10,
  "minimum_stock": 2
}
```

Stock adjustment payload:

```json
{"delta": 5}
```

Stock adjustment creation returns `201 Created` with a `Location` header and a
read-only resource containing the actor, delta, before/after quantities and creation time. A
non-zero initial quantity is also recorded as an opening stock adjustment. History starts after
migration `0006_stock_adjustments`; existing quantities are not represented as synthetic
historical events. Tyres with adjustment history cannot be deleted, preserving the audit trail.

## Test

```bash
python3 -m pip install --require-hashes -r requirements-dev.txt
pytest
```
