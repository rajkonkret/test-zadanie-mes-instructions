# API compatibility policy

The public REST API is versioned through the URL prefix `/api/v1`.

## Backward-compatible changes

The following changes may be released without a new major API prefix:

- adding optional request fields;
- adding response fields to existing JSON objects;
- adding new endpoints;
- adding additional HTTP methods to a new or existing resource;
- strengthening server validation when existing valid requests remain valid;
- adding a new response code for an existing operation when callers must handle it safely;
- improving error messages while preserving `error.code` and response status semantics.

Clients must ignore unknown response fields and must not depend on response object field order.

## Breaking changes

The following changes require a new major API prefix, such as `/api/v2`:

- removing or renaming a request or response field;
- changing a field type or narrowing an existing enum;
- changing the meaning or required set of existing fields;
- changing authentication or authorization semantics;
- removing an endpoint or HTTP method;
- changing an existing status code contract;
- changing pagination semantics or resource identity behavior.

Breaking changes require migration guidance, a deprecation period and compatibility tests.

## Pre-release exception

Before the first stable release or external client adoption, the project owner may approve a
breaking change within `/api/v1` when the affected contract is explicitly recorded here and in
an ADR. On 2026-12-15, `/api/v1/tyres/{tyre_id}/adjust` was removed and replaced by the
stock-adjustment resource endpoints. This exception is limited to the pre-release API; once
the API is adopted, the normal new-major-version rule applies.

## Deprecation

Deprecated fields or endpoints must remain documented for at least one released minor version
or the project-approved deprecation period, whichever is longer. Before removal:

- mark the element as deprecated in OpenAPI;
- document replacement behavior;
- announce the sunset date;
- test old and replacement contracts together;
- measure whether old consumers remain in use.

## Contract evidence

- The interactive Swagger UI is `/docs/`.
- The machine-readable contract is `/openapi.json` and `/api/v1/openapi.json`.
- OpenAPI 3.1 is generated and archived with each release.
- Contract tests compare actual routes and representative JSON responses with OpenAPI.
- Compatibility changes are reviewed through API contract tests and independent code review.
