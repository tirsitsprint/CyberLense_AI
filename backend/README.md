# Backend (Planned — Phase 3)

Django and Django REST Framework API for CyberLens AI.

Planned structure:

- `config/` — Django project settings, URLs, WSGI/ASGI
- `apps/accounts/` — Authentication and role-based access control
- `apps/assets/` — Asset inventory CRUD and filtering
- `apps/vulnerabilities/` — Authorized vulnerability import, validation, and status tracking
- `apps/anomalies/` — Stored ML experiment metrics, thresholds, and anomaly records
- `apps/knowledge_assistant/` — Approved document ingestion, retrieval, and cited RAG responses
- `apps/optimization/` — Genetic Algorithm remediation planner and baseline comparisons
- `tests/` — Automated backend unit and integration tests

*Intentionally deferred until Phase 0 approval and Phases 1–2 foundations are complete.*
