# Roadmap

All items are planned or in progress.

- [x] Inventory actual repository, runtime and deployment baseline.
- [x] Establish Flask architecture boundaries and initial ADR.
- [x] Implement tyre CRUD and stock adjustment milestone.
- [x] Expose stock adjustments as immutable resources with actor-attributed history.
- [x] Implement JWT authentication and role authorization.
- [x] Prevent Python/SQLite signed 64-bit integer overflow in tyre and auth boundaries.
- [x] Validate text, enum, boolean, password and request-size boundaries.
- [x] Implement login and API abuse limits.
- [x] Publish OpenAPI 3.1 contract and compatibility policy.
- [x] Add production-oriented, self-hosted Swagger UI.
- [ ] Establish real CI and release evidence gates.
- [x] Implement database migration upgrade/downgrade verification.
- [ ] Verify concurrent SQLite behavior and database invariants.
- [ ] Measure performance, verify recovery and deployment.
- [ ] Obtain required independent review and release approval.
