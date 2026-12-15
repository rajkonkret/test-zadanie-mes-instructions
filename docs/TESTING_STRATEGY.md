# Testing strategy

## Automated

- pytest application-factory and Flask integration tests
- Positive and negative CRUD cases
- Duplicate SKU conflict
- Atomic stock adjustment, immutable audit history and insufficient-stock boundaries
- Pagination and malformed payload validation
- JWT login and bearer-token boundary
- Viewer/operator/admin role matrix
- Inactive-user and tampered-token negative tests

## Required before release

- Real SQLite migration upgrade/fresh-install/downgrade test
- Concurrent stock adjustment race test
- SQLite backup and timed restoration test
- SAST, dependency and secret scans
- Authorized staging DAST
- Load and soak test
- Independent penetration test and review

Coverage targets under MES L3: 95% maintained application code and 90% changed lines. No coverage evidence is claimed.
