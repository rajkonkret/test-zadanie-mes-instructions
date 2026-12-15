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
export API_TOKEN='replace-with-a-secret'
export DATABASE_URL='sqlite+pysqlite:///warehouse.db'
alembic upgrade head
gunicorn --bind 127.0.0.1:8000 'app:create_app()'
```

## API

All requests require `X-API-Key` outside test mode.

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
