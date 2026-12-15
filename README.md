# Tyre Warehouse REST API

REST API for a single-tenant tyre warehouse. The first release supports tyre CRUD and stock quantity adjustments.

## Requirements

- Python 3.14
- SQLite
- Linux/macOS shell

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --require-hashes -r requirements.txt
export JWT_SECRET='replace-with-a-random-secret-at-least-32-bytes'
export BOOTSTRAP_ADMIN_LOGIN='admin@example.com'
export BOOTSTRAP_ADMIN_PASSWORD='replace-with-a-long-random-password'
export DATABASE_URL='sqlite+pysqlite:///warehouse.db'
alembic upgrade head
gunicorn --bind 127.0.0.1:8000 'app:create_app()'
```

## API

The machine-readable OpenAPI 3.1 contract is available at:

- `/openapi.json`
- `/api/v1/openapi.json`

API compatibility rules are documented in `docs/API_COMPATIBILITY.md`.

Most endpoints require `Authorization: Bearer <access_token>`.
Authenticate with `POST /api/v1/auth/login`.

Role permissions:

- `viewer`: list and read tyres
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
- `POST /api/v1/tyres/<id>/adjust`

Create or adjust payload examples:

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

```json
{"delta": 5}
```

## Test

```bash
python3 -m pip install --require-hashes -r requirements-dev.txt
pytest
```
