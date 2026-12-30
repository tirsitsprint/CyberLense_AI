# Software Requirements Specification (SRS) — CyberLens AI

**Version:** 0.1 (Draft for Phase 0 Review)  
**Date:** 2026-12-30  
**Status:** Draft

---

## 1. Purpose and Scope

### 1.1 Purpose
CyberLens AI is an educational, defensive cybersecurity decision-support platform designed to help universities and small organizations understand unusual system activity, query trusted security documentation, manage asset and vulnerability records, and explore resource-constrained remediation plans.

### 1.2 In Scope (MVP)
- User authentication and role-based access to workspace data.
- Asset inventory management (CRUD + basic categorization/importance).
- Manual entry and validated import (CSV/JSON) of authorized vulnerability findings.
- Viewing anomaly-detection results, reconstruction errors, thresholds, and model metrics produced from documented public or synthetic datasets.
- Uploading/ingesting curated cybersecurity documents and querying them through a source-grounded RAG assistant that cites retrieved passages and explicitly declines unsupported claims.
- Running a configurable Genetic Algorithm (GA) remediation optimizer against supplied vulnerability records and comparing it with a simple baseline strategy.
- Displaying consolidated results, assumptions, and limitations in a React dashboard.

### 1.3 Out of Scope
- Active network scanning, exploitation, penetration testing, or unauthorized access.
- Automated remediation or configuration changes on live systems.
- Treating anomaly scores as confirmed incidents without human review.
- Storing private, confidential, or production credentials/logs inside the source repository.
- Large-scale multi-tenant SaaS deployment or real-time SIEM streaming in v1.

---

## 2. User Roles

| Role | Description | Primary Permissions |
| --- | --- | --- |
| **Security Analyst / Student** | Primary user reviewing alerts, findings, docs, and remediation options. | Read/write assets & findings, run RAG queries, inspect anomaly runs, generate remediation plans. |
| **Instructor / Admin** | Manages approved users, curated knowledge documents, and experiment baselines. | Full analyst permissions plus user management and approval/removal of RAG documents. |
| **Reviewer (Read-Only)** | Observes dashboard metrics, cited answers, and experiment reports. | Read-only access to dashboards, reports, and saved plans. |

---

## 3. Main Use Cases

1. **UC-1 — Manage Assets:** An authenticated user creates, updates, filters, and assigns importance levels to organizational assets.
2. **UC-2 — Import Vulnerability Findings:** A user imports a CSV/JSON report of authorized vulnerability findings, reviews validation errors, and tracks remediation status (`open`, `in_progress`, `mitigated`, `accepted_risk`).
3. **UC-3 — Review Anomaly Detection Results:** A user selects a completed autoencoder experiment run, inspects anomaly scores and flagged records against the validation-selected threshold, and reviews metrics and false-positive notes.
4. **UC-4 — Ask the Knowledge Assistant (RAG):** A user asks a policy or incident-response question; the system retrieves relevant passages, produces a grounded answer with document/chunk citations, or states that insufficient evidence exists.
5. **UC-5 — Generate Remediation Plan (GA):** A user sets budget/staff-hour limits, risk weights, and optional dependencies, executes the GA optimizer, compares its output with a greedy/severity-first baseline, and reviews included/deferred items with assumptions.
6. **UC-6 — Compare ML & Sparsity Experiments:** A user compares dense vs. sparse autoencoder runs by bottleneck size, parameter count, reconstruction loss, detection metrics, and timing.

---

## 4. Functional Requirements

### 4.1 Accounts & Access Control (`accounts`)
- **FR-ACC-1:** Users must authenticate before accessing protected API endpoints or dashboard screens.
- **FR-ACC-2:** The API must enforce role-based authorization separating read-only viewers, analysts, and admins.

### 4.2 Asset Management (`assets`)
- **FR-AST-1:** Users can create, view, edit, and archive assets with name, type, owner/group, criticality score, environment, and notes.
- **FR-AST-2:** Asset records must support filtering by type, environment, and criticality.

### 4.3 Vulnerability Management (`vulnerabilities`)
- **FR-VUL-1:** Users can add findings manually or import structured CSV/JSON files tied to existing or newly created assets.
- **FR-VUL-2:** Imports must validate required fields, severity ranges, effort estimates, and malformed rows, returning clear row-level error feedback without partial silent corruption.
- **FR-VUL-3:** Users can update finding status, add remediation notes, and record review timestamps.

### 4.4 Anomaly Detection (`anomalies`)
- **FR-ANO-1:** Model training and evaluation run in reproducible ML scripts (`ml/`), keeping heavy compute separate from ordinary API requests.
- **FR-ANO-2:** The backend stores and exposes experiment metadata (dataset name/version, random seed, hyperparameters, bottleneck size, sparsity config, parameter count, train/val/test metrics, and threshold method).
- **FR-ANO-3:** Flagged records must be presented with reconstruction error, threshold used, and a clear disclaimer that an anomaly score is not proof of an attack.

### 4.5 Security Knowledge Assistant (`knowledge_assistant`)
- **FR-RAG-1:** Admins can ingest approved cybersecurity documents (Markdown, text, or PDF) with source metadata and version/date.
- **FR-RAG-2:** Documents are chunked, embedded, and indexed for semantic retrieval.
- **FR-RAG-3:** Answers must cite retrieved document titles/passages (chunk IDs and excerpts).
- **FR-RAG-4:** When retrieval similarity or coverage is insufficient, the assistant must respond that available documents do not provide enough evidence rather than fabricating guidance.

### 4.6 Remediation Optimizer (`optimization`)
- **FR-OPT-1:** Users can configure constraints (staff hours/budget, factor weights, optional dependencies) for a selected set of open findings.
- **FR-OPT-2:** The optimizer uses a documented GA chromosome representation, fitness function, selection, crossover, and mutation operators with configurable random seed.
- **FR-OPT-3:** Outputs must display selected vs. deferred findings, total estimated effort, fitness score, assumptions, trade-offs, and a comparison against a simple baseline strategy (e.g., severity-first or risk-to-effort greedy).

### 4.7 Dashboard (`frontend`)
- **FR-UI-1:** Provide unified views for assets, vulnerabilities, anomaly runs, RAG assistant, remediation planner, and experiment comparisons.
- **FR-UI-2:** Support filtering, status inspection, and visible decision-support disclaimers across AI-generated outputs.

---

## 5. Non-Functional Requirements

- **NFR-1 Reproducibility:** ML and GA runs record random seeds, package versions, configs, and dataset identifiers.
- **NFR-2 Data Separation:** Train, validation, and test partitions remain strictly isolated; thresholds and hyperparameters are chosen only on validation data.
- **NFR-3 Security & Privacy:** Secrets live in environment variables (`.env`), never in source control. Input validation protects file imports and API endpoints. No unauthorized scanning capabilities are included.
- **NFR-4 Explainability & Humility:** Every AI output (anomaly flag, RAG answer, GA plan) surfaces its basis (error/threshold, cited source passages, fitness weights/assumptions) for human review.
- **NFR-5 Testability:** Core business logic, validation, anomaly scoring, RAG abstention checks, and GA constraints have automated unit/integration tests (`pytest` / Django test runner).
- **NFR-6 Simplicity:** Avoid adding extra infrastructure (message queues, microservices, vector databases beyond PostgreSQL/pgvector or local stores) until a concrete feature requires it.

---

## 6. Assumptions and Constraints

- Datasets used in development and demonstration are public, synthetic, or explicitly authorized.
- The Phase 1 handwritten-digit autoencoder (`digits_autoencoder.csv`) is strictly a foundational ML exercise and is **not** cybersecurity data.
- Reported vulnerabilities may represent stale or unverified scanner output until reviewed by a human.
- Model performance metrics (accuracy, precision, recall, F1, ROC-AUC, PR-AUC) depend heavily on class balance and label quality.
- Phase 0 must be reviewed and signed off before full-stack platform development begins.

---

## 7. MVP Acceptance Criteria

The MVP is complete when an authorized user can end-to-end:

1. Sign in and manage a small asset inventory.
2. Import or enter authorized vulnerability findings with validation.
3. Inspect reproducible anomaly-detection results and metrics from a documented dataset.
4. Query curated security documents and verify cited passages (including safe refusal on unsupported questions).
5. Generate and explain a resource-aware remediation plan alongside a baseline comparison.
6. Review model metrics, sparsity comparisons, assumptions, and known limitations.
