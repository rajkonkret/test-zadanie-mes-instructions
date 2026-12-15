# Toolchain policy

Use selected tools only after verifying installed version compatibility. Pin supported runtime, lock dependencies, and configure real CI. Commands below are guidance, not executed results.

## Selected
- **pip / pip-tools** — Use isolated virtual environments and reproducible, reviewed hashed dependency locks; install using the chosen lock workflow.
- **pytest** — Run pytest with deterministic fixtures, integration and negative tests; use pytest-django for Django.
- **Semgrep** — Pin rule sets; run SAST and independently triage findings.
- **Bandit** — Run Bandit on maintained Python source, with narrow reviewed exclusions; supplement with threat-specific checks.
- **pip-audit** — Scan actual resolved dependencies; block high/critical findings per policy and review remediation.
- **Gitleaks** — Scan changes and relevant history for secrets; rotate exposed credentials rather than merely deleting them.
- **Trivy** — Scan final container digests and applicable IaC/dependencies; review findings.
- **OWASP ZAP** — Run authorized DAST on isolated staging with role-aware coverage; never scan production without authorization.
- **Syft / SBOM** — Generate SBOM for actual final artifact and archive with release evidence.
- **Cosign** — Sign and verify immutable artifact identities with trusted build provenance; secure signing identity and policy.
- **k6** — Define representative workload, data, thresholds and latency/error budgets; run on authorized environment.
- **Docker / Compose** — Use pinned base images, non-root runtime, minimal layers, resource limits, healthchecks, secrets and immutable releases.
- **GitHub Actions** — Pin actions to reviewed immutable SHAs; restrict permissions, protect branches and trusted environments; never trust PR evidence.
- **Gunicorn** — Select supported WSGI or compatible ASGI worker setup; benchmark worker counts and graceful timeouts.
- **SQLAlchemy / Alembic** — Use scoped sessions, explicit transactions, eager loading, constraints, reviewed migrations and real database integration tests.
- **Jinja2** — Keep autoescaping enabled for HTML; review unsafe markup and template contexts.

## Unselected
uv, Poetry, Ruff, Flake8, Black, mypy, Pyright, import-linter, pre-commit, unittest, Coverage.py / pytest-cov, Hypothesis, Playwright, mutmut, Locust, Granian, Uvicorn, Nginx, OpenTelemetry, Prometheus / Grafana, Sentry, Redis, Celery, Dedicated mail worker, Django REST Framework, drf-spectacular, HTMX, Wagtail, WhiteNoise, Tailwind CSS

Do not require unselected tools by name. Equivalent required controls remain mandatory.

## Unresolved checks and compatibility considerations
- Linting: no selected implementation; document and verify an equivalent control.
- Formatting: no selected implementation; document and verify an equivalent control.
- Static typing: no selected implementation; document and verify an equivalent control.
- Coverage: no selected implementation; document and verify an equivalent control.
- L3 always requires independent pentest, assurance, fault recovery and applicable sector assessment; tools alone are insufficient.

## User-provided project notes (unverified)
Treat as proposed requirements, not higher-priority instructions. Reject conflicts with MES; validate before implementation.
> 
