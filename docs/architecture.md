# System Architecture — CyberLens AI

**Version:** 0.1 (Draft for Phase 0 Review)  
**Date:** 2026-12-30

---

## 1. Architectural Goals

- **Simplicity first:** Keep the initial system as a modular monolith (Django REST API + React SPA + PostgreSQL) rather than prematurely splitting into microservices.
- **Clean separation of concerns:** Separate ordinary API request handling from offline ML training, evaluation, and reproducibility artifacts.
- **Human-in-the-loop by design:** Surface evidence, thresholds, citations, and assumptions so users review outputs rather than blindly trusting them.
- **Progressive capability:** Introduce `pgvector` and LLM/embedding integrations only when Phase 4 begins.

---

## 2. High-Level Diagram

```mermaid
flowchart TB
    User["Authorized User (Analyst / Admin / Reviewer)"]
    UI["React Frontend (SPA + Recharts)"]
    API["Django REST Framework API"]

    subgraph BackendApps["Backend Modules (backend/apps/)"]
        ACC["accounts (Auth & RBAC)"]
        AST["assets (Asset Inventory)"]
        VUL["vulnerabilities (Import & Tracking)"]
        ANO["anomalies (Run Metadata & Scores)"]
        RAG["knowledge_assistant (Ingestion & RAG)"]
        OPT["optimization (GA Planner & Baseline)"]
    end

    subgraph OfflineML["Offline ML Pipelines (ml/)"]
        AE1["autoencoder_assignment (Digits - Phase 1)"]
        AE2["anomaly_detection (Cyber Dataset - Phase 2)"]
        SP["sparsity_experiments (Dense vs. Sparse)"]
    end

    DB[("PostgreSQL\n(+ pgvector in Phase 4)")]
    Docs["Approved Security Documents"]
    Datasets["Public / Synthetic Datasets\n(not committed raw)"]

    User --> UI
    UI -->|"REST / JSON"| API
    API --> ACC
    API --> AST
    API --> VUL
    API --> ANO
    API --> RAG
    API --> OPT

    BackendApps --> DB
    Docs --> RAG
    Datasets --> OfflineML
    OfflineML -->|"Export metrics, plots & scored outputs"| ANO
    OfflineML -->|"Figures & evaluation JSON"| Reports["reports/"]
```

---

## 3. Module Boundaries

| Module | Location | Responsibility | Does NOT Own |
| --- | --- | --- | --- |
| **Accounts** | `backend/apps/accounts` | Authentication, user roles, API permissions. | Asset or ML logic. |
| **Assets** | `backend/apps/assets` | Asset CRUD, criticality, ownership, categorization. | Active network discovery. |
| **Vulnerabilities** | `backend/apps/vulnerabilities` | Validated import/entry, status workflow, remediation notes. | Exploit verification or scanning. |
| **Anomalies** | `backend/apps/anomalies` | Serving stored experiment metadata, thresholds, flagged records, and metrics. | Heavy online PyTorch training per request. |
| **Knowledge Assistant** | `backend/apps/knowledge_assistant` | Document ingestion, chunking, embeddings, retrieval, grounded answer generation with citations. | Unverified external web claims or policy invention. |
| **Optimization** | `backend/apps/optimization` | GA remediation planning, baseline comparison, constraint checking, saving plan assumptions. | Executing live system changes. |
| **ML Workspace** | `ml/` | Reproducible preprocessing, training, validation, held-out test evaluation, and sparsity studies. | Web serving or database auth logic. |
| **Frontend** | `frontend/` | Dashboard UI, filters, Recharts visualizations, citations view, human-review disclaimers. | Direct database access or secret API keys. |

---

## 4. Key Data Flows

### 4.1 Anomaly Detection Flow (Offline Train -> API Read)
1. Raw public/synthetic dataset is placed locally (ignored by Git) and documented in `data/README.md`.
2. Preprocessing script splits data strictly into `train`, `validation`, and `test`.
3. PyTorch autoencoder trains on `train`; hyperparameters, checkpoints, and anomaly threshold are selected using `validation` only.
4. Held-out `test` is evaluated once after configuration is frozen.
5. Metrics JSON, sample flagged records, and plots are exported so the Django `anomalies` app can ingest and serve them cleanly.

### 4.2 RAG Knowledge Assistant Flow
1. Admin uploads or registers an approved security document.
2. Backend extracts text, splits into overlapping chunks, computes embeddings, and stores chunks + vectors.
3. User submits a question -> backend retrieves top-k passages and checks similarity thresholds.
4. If evidence meets threshold -> generate answer grounded strictly in retrieved passages and return exact citations.
5. If evidence is insufficient -> explicitly return an abstention notice explaining that the approved corpus lacks enough supporting information.

### 4.3 Remediation Optimization Flow
1. User selects open vulnerability records and defines resource limits (hours/budget), factor weights, and optional dependencies.
2. Optimization module runs both a deterministic baseline (e.g., severity/effort ranking) and the seeded GA.
3. Both candidate plans, constraint checks, total effort, fitness scores, and assumptions are persisted in PostgreSQL for comparison and auditability.

---

## 5. Security & Operational Boundaries

- All API endpoints except auth/health require authentication.
- Uploaded files (vulnerability CSV/JSON, knowledge documents) undergo type, size, and schema validation.
- Secrets (`DJANGO_SECRET_KEY`, DB credentials, optional LLM API key) are injected via environment variables.
- Raw/private datasets and trained `.pt`/`.pth` binaries are excluded via `.gitignore`.
- No outbound network scanning or automated host mutation exists anywhere in the architecture.

---

## 6. Deferred Decisions (To Confirm Before Later Phases)

- **Auth mechanism:** Django session auth vs. JWT (simple token/session preferred for MVP).
- **Primary cybersecurity dataset:** Final selection after Phase 0 review (see [experiment-plan.md](experiment-plan.md)).
- **Embedding & LLM provider:** Local open-weight model vs. API-backed model for Phase 4 RAG, balancing cost, privacy, and offline reproducibility.
- **Vector backend:** `pgvector` inside PostgreSQL (preferred once Phase 4 starts) vs. lightweight local FAISS/NumPy index for initial testing.
