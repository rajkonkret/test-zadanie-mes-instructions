# ADR: Stock adjustment resources and audit history

Status: accepted
Owner / reviewers / date: Project owner / independent review required / 2026-12-15

## Context

Stock changes previously used an action-shaped `POST /tyres/{id}/adjust` endpoint and did not
leave a durable record identifying each stock operation. Inventory changes need a stable resource
identity and attributable history.

## Alternatives

1. Keep the action endpoint and only update the tyre quantity: rejected because the operation is
   not a retrievable resource and leaves no history.
2. Add `POST /tyres/{id}/stock-adjustments`, plus list and detail reads: selected.
3. Use a top-level adjustment collection: rejected for this single-tenant model because
   adjustments are created for and queried in the context of one tyre.

## Decision

`POST /api/v1/tyres/{tyre_id}/stock-adjustments` creates and applies a non-zero delta, returning
`201 Created`, a `Location` header and an immutable resource. The resource stores its ID, tyre,
actor, delta, before/after quantities and UTC creation timestamp. Creation and the conditional
quantity update run in one database transaction. Creating a tyre with a non-zero opening quantity
also records an adjustment in that transaction. `GET` collection/detail routes expose this
history to authenticated inventory readers; writes require operator or admin roles.

History is protected by foreign keys and cannot be changed or deleted through the API. Tyres with
adjustment history cannot be deleted. Existing stock is not backfilled as an adjustment because
the prior actor and event time are unknown. History therefore starts when migration
`0006_stock_adjustments` is applied.

The old `/api/v1/tyres/{tyre_id}/adjust` endpoint is removed. This breaking change is explicitly
approved for the pre-release API; `docs/API_COMPATIBILITY.md` records the exception. Once adopted,
breaking API changes follow the new-major-version rule.

## Security and reliability impact

- Every successful stock change is attributable to an authenticated user and captures the
  resulting state transition.
- SQL conditional updates enforce non-negative and signed 64-bit quantity bounds under concurrent
  writes; the update and audit insert commit atomically.
- History queries are parent-scoped, bounded to 100 rows and indexed for tyre/time ordering.
- Foreign keys use `RESTRICT` to prevent deleting referenced tyres/users and losing attribution.
- POST remains non-idempotent; clients must not blindly retry after an indeterminate response.

## Verification

Local verification: 43 pytest tests pass, including creation, history reads, parent scoping,
authorization, failed adjustments, deletion restriction, and OpenAPI contract. A four-writer
SQLite concurrency regression passed five consecutive runs. Migration upgrade/downgrade was
verified on a temporary SQLite database; existing stock was preserved without synthetic history.
These checks do not replace independent L3 review or release assurance.

## Residual risks

Historical events before the migration cannot be reconstructed. Broader SQLite load/soak and
failure-recovery testing, independent review and release approval remain required.
