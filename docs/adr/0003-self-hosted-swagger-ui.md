# ADR: Self-hosted Swagger UI

Status: accepted
Owner / reviewers / date: Project owner / independent review required / 2026-12-15

## Context

The API publishes an OpenAPI 3.1 JSON document but did not provide an interactive UI for
developers and operators to inspect the contract or try authorized requests.

## Alternatives

1. Use Swagger UI from a third-party CDN: rejected because the UI would load executable code
   from an external origin in a production browser.
2. Vendor a package-managed Swagger UI build and serve it from this application: selected.
3. Implement a custom API explorer: rejected as unnecessary and harder to maintain.

## Decision

Pin `swagger-ui-py==25.7.1` (Apache-2.0) in hashed dependency locks. Serve only the Swagger UI
JS, CSS and favicon assets from the installed package, with versioned URLs and one-year immutable caching.
Expose the interface at `/docs/` and keep the OpenAPI contract at `/openapi.json`.

## Security and operations

- No CDN or other external browser requests are required.
- A restrictive CSP uses a per-response nonce for the configuration script and allows
  same-origin API calls only.
- Authorization is not persisted in browser local storage.
- The docs HTML and OpenAPI endpoints are unauthenticated; API operations remain protected by
  JWT and role authorization.
- Documentation and static asset paths participate in the per-IP general rate limit.
- Dependency hash lock and pip-audit protect the bundled distribution; update the URL asset
  version when upgrading the UI package.

## Verification

pytest checks both docs routes, all self-hosted assets, caching/security headers and rejected
asset traversal. Dependency audit and Bandit are run as normal project checks.

## Residual risks

No browser automation or manual UI accessibility review has been performed. Independent
review and release approval remain required.
