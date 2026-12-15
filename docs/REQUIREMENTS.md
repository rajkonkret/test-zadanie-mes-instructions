# Tyre warehouse requirements

## Release 1

1. The system provides a REST API for a single-tenant tyre warehouse.
2. A tyre record has an ID, unique SKU, brand, model, size, season, quantity and minimum stock.
3. Supported seasons are `summer`, `winter` and `all_season`.
4. Quantity and minimum stock are non-negative integers.
5. The API supports create, list, read, partial update and delete operations.
6. List operations are paginated with `limit` 1-100 and non-negative `offset`.
7. Stock adjustments are immutable resources created using a non-zero integer `delta`.
8. A non-zero initial stock and every successful adjustment atomically record actor, delta, before/after values and creation time.
9. Adjustments that would produce negative stock or exceed the signed 64-bit quantity maximum are rejected.
10. Adjustment history is listable with bounded pagination and individual adjustments are readable under their tyre.
11. Tyres with stock adjustment history cannot be deleted.
12. Outside test mode, protected requests require a valid short-lived JWT bearer token.
13. Roles are `viewer`, `operator` and `admin`; each operation requires an authorized role.
14. Duplicate SKU values return HTTP 409.
15. Unknown and invalid resources return explicit JSON errors.
16. Signed 64-bit database integers are bounded by `9223372036854775807`; values above this limit are rejected.
17. Text fields must match their database lengths and contain no control characters.
18. Seasons and roles accept only documented enum strings.
19. Booleans require JSON booleans, not strings or numbers.
20. Passwords contain 12-128 characters and no control characters.
21. Request bodies are limited to 64 KB.
22. Login attempts are limited per IP and login name.
23. API requests are limited per client IP.
24. Rate-limit responses use HTTP 429 and `Retry-After`.
25. The API publishes an OpenAPI 3.1 JSON contract.
26. Contract compatibility follows `docs/API_COMPATIBILITY.md`.

## Explicit exclusions

- Password reset, MFA and external identity providers are excluded from this milestone.
- Multi-tenancy is excluded.
- Reservations, locations, suppliers and purchase orders are excluded.
- UI, exports and background jobs are excluded.

## Verification

- Unit/integration tests cover CRUD, negative inputs, duplicate SKU and stock invariants.
- A production secret must be supplied before application startup.
