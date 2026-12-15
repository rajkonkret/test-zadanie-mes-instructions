# Flask profile
- Use application factory and explicit domain Blueprints; compose routes centrally, use endpoint names and url_for, preserve contracts.
- Initialize extensions in factory; explicit environment settings, fail closed on missing production secrets, DEBUG off. Never use development server in production.
- Validate input at boundaries, use CSRF for cookie-based state changes, secure cookies and session rotation, restrictive CSP, safe redirects and trusted proxy hops. Do not assume extensions are installed or protections automatic.
- Keep business rules outside routes; scope reads and writes to authenticated actor and tenant. Use explicit transaction and session lifecycle, migrations, constraints and query budgets.
- Test factory configuration, routing, authorization, error handlers, CSRF, upload limits, real database behavior and deployment WSGI settings. Async views alone do not provide ASGI scalability.

## Project-specific data and interface
- Database: SQLite. Test actual SQLite concurrency and backup behavior; do not assume production scalability.
- Verify actual trust boundaries and object permissions; do not infer isolation from the selected model.
- Assess UI controls for applicability and document rationale.
- Version public API contracts, validate OpenAPI when applicable, test pagination, errors, authorization and compatibility.
