# CyberLens AI

**An AI-assisted cybersecurity monitoring, investigation, and risk-prioritization platform**

CyberLens AI is an educational, defensive cybersecurity project that explores how machine learning and AI can help organizations understand unusual system activity, investigate security events, and prioritize security risks.

The project brings together four areas of study:

- **Autoencoders and anomaly detection** — learn patterns in normal activity and flag records that differ from those patterns.
- **Retrieval-Augmented Generation (RAG)** — answer questions using trusted cybersecurity documents and show the supporting sources.
- **Genetic Algorithms (GA)** — search for practical vulnerability-remediation plans under limited time or resources.
- **Neural Network Sparsity** — investigate whether more efficient neural representations can reduce model complexity while maintaining useful performance.

> **Project principle:** CyberLens AI is for defensive learning and authorized use. It will use public or synthetic datasets and explicitly authorized security information. It will not perform unauthorized scanning, access, or testing.

---

## 1. The Problem

Universities and small organizations may have limited time and resources to review security alerts, understand technical guidance, and decide which reported vulnerabilities should be addressed first.

Security information can also be spread across logs, vulnerability reports, policies, and incident-response documents. This makes it difficult to connect an alert with the relevant context and choose a sensible next step.

CyberLens AI aims to bring selected defensive workflows into one platform.

## 2. Project Goals

The platform aims to:

1. Analyze supplied network-activity records and identify unusual patterns.
2. Help users understand cybersecurity policies and guidance through source-grounded answers.
3. Organize assets and reported vulnerabilities.
4. Prioritize remediation options using configurable risk and resource factors.
5. Compare model accuracy, reconstruction quality, and computational efficiency.
6. Present results in a clear dashboard that supports human review.

CyberLens AI is a decision-support and learning tool. Its outputs must be reviewed by a person; an anomaly score is not proof of an attack, and an AI-generated answer is not a substitute for professional security judgment.

## 3. Main Modules

### 3.1 Anomaly Detection — Autoencoders

**Purpose:** Learn patterns from a dataset representing normal activity and identify records with comparatively high reconstruction error.

Planned workflow:

1. Load a public or synthetic dataset.
2. Validate and preprocess its features.
3. Train an autoencoder using the training partition.
4. Use validation data to select model settings and an anomaly threshold.
5. Evaluate once on held-out test data.
6. Display anomaly scores and explain which records were flagged.

The handwritten-digit autoencoder assignment is a learning exercise for the core concepts of encoding, bottleneck size, reconstruction loss, validation, and model comparison. Digit images are not cybersecurity data. A separate network or system-activity dataset is required for the cybersecurity module.

Research questions:

- How does bottleneck size affect reconstruction quality?
- What information is lost when the representation is smaller?
- Can reconstruction error help distinguish unusual activity?
- How do sparsity techniques affect model size, speed, and detection quality?

### 3.2 Security Knowledge Assistant — RAG

**Purpose:** Let users ask questions about a curated collection of cybersecurity documents.

Planned workflow:

1. Add approved documents, such as security policies, incident-response guides, and vulnerability-management documentation.
2. Extract and split document text into searchable chunks.
3. Create embeddings and store them in a vector index.
4. Retrieve relevant passages for a user's question.
5. Generate an answer grounded in the retrieved passages.
6. Display document references so users can verify the answer.

The assistant should state when the available documents do not provide enough evidence. It should not invent policy requirements or claim that a vulnerability affects an asset without supporting information.

### 3.3 Vulnerability Remediation Optimization — Genetic Algorithms

**Purpose:** Explore remediation plans when an organization cannot address every reported issue at once.

The optimizer will work with vulnerability records entered by a user or imported from an authorized report. It will not need to discover or exploit vulnerabilities itself.

Possible planning factors:

- Reported severity
- Asset importance
- Business impact
- Estimated remediation effort
- Available staff time or budget
- Dependencies and scheduling constraints

A genetic algorithm can represent candidate remediation plans as chromosomes, evaluate them with a fitness function, and evolve candidate solutions through selection, crossover, and mutation.

The output is a suggested plan with its assumptions and trade-offs — not an automatic authorization to make changes.

### 3.4 Neural Network Sparsity

**Purpose:** Study how sparse representations and regularization affect neural-network efficiency and performance.

Experiments may include:

- Dropout regularization
- Sparse activations or representations
- Different autoencoder bottleneck sizes
- Parameter counts
- Reconstruction or detection metrics
- Training time and inference time

Results will be reported rather than assuming that a sparse model is always better. A smaller model may be more efficient but can also lose useful information.

### 3.5 Security Dashboard

The dashboard will bring together the results of the modules:

- Asset inventory
- Imported vulnerability records and remediation status
- Anomaly scores and flagged records
- RAG answers with document references
- Suggested remediation plans
- Model evaluation metrics and experiment history

The dashboard will support review and explanation. It will not label every unusual record as a confirmed security incident.

## 4. Planned Technology Stack

| Area | Technology | Responsibility |
| --- | --- | --- |
| Backend | Python, Django, Django REST Framework | API and application logic |
| Frontend | React, JavaScript | User interface |
| Machine learning | PyTorch | Autoencoders and model experiments |
| RAG | Embedding model and retrieval pipeline | Document search and grounded answers |
| Database | PostgreSQL | Users, assets, findings, and records |
| Vector search | pgvector or another compatible vector store | Document embeddings |
| Charts | Recharts, Matplotlib | Dashboard and experiment plots |
| Testing | Pytest and Django testing tools | Automated tests |
| Version control | Git and GitHub | Source history and collaboration |

*Implementation note:* Technologies may be adjusted after the requirements and architecture are reviewed. Keep the first version small; do not add infrastructure before a working feature needs it.

## 5. High-Level Architecture

```text
                    CyberLens AI
                         |
          +--------------+--------------+
          |              |              |
       React UI      Django REST API    |
          |              |              |
          +--------------+--------------+
                         |
        +----------------+----------------+
        |                |                |
   Anomaly Detection  RAG Assistant   Risk Optimizer
      (PyTorch)       (Retrieval)        (GA)
        |                |                |
        +----------------+----------------+
                         |
                    PostgreSQL
               + pgvector when needed
```

The frontend communicates with the backend through API endpoints. The backend manages application data and coordinates the AI modules. Model training and evaluation should be reproducible and kept separate from ordinary API request handling where practical.

See [docs/architecture.md](docs/architecture.md) and [docs/database-design.md](docs/database-design.md) for the initial detailed design.

## 6. Development Roadmap

Build the project in stages. Each stage should have a clear result and tests before moving on.

### Phase 0 — Requirements and Planning

- [x] Confirm the problem statement and project scope.
- [x] Draft the Software Requirements Specification ([docs/SRS.md](docs/SRS.md)).
- [x] Identify user roles and main use cases.
- [x] Define functional and non-functional requirements.
- [x] Design the initial database schema ([docs/database-design.md](docs/database-design.md)).
- [x] Draw the system architecture and module boundaries ([docs/architecture.md](docs/architecture.md)).
- [x] Document candidate public/synthetic datasets and experiment protocol ([docs/experiment-plan.md](docs/experiment-plan.md)).
- [ ] Review and approve Phase 0 docs and finalize the primary cybersecurity dataset.

**Deliverable:** Approved SRS, architecture, and development plan.

### Phase 1 — Autoencoder Foundations

- [x] Inspect and validate `digits_autoencoder.csv` (transparently exported from `sklearn.datasets.load_digits` when external CSV is absent).
- [x] Implement preprocessing (train-only scaling, 70/15/15 split).
- [x] Build a fully connected autoencoder in PyTorch (`ml/autoencoder_assignment/src/run_experiment.py`).
- [x] Train bottleneck sizes 2, 8, and 16 under identical conditions.
- [x] Record training and validation loss.
- [x] Select checkpoints using validation loss.
- [x] Evaluate the test set once after the setup is frozen.
- [x] Save plots, reconstruction examples, metrics, and analysis ([reports/evaluation-summary.md](reports/evaluation-summary.md)).

**Deliverable:** Reproducible autoencoder experiment and documented findings.

### Phase 2 — Cybersecurity Data and Anomaly Detection

- [x] Provide a reproducible synthetic network/auth activity dataset generator (`data/sample/synthetic_network_activity.csv`).
- [x] Document its source, features, labels, and limitations.
- [x] Build a preprocessing pipeline (train-only `StandardScaler`, normal-only train partition).
- [x] Train a baseline dense autoencoder (`dense_b8`).
- [x] Define validation-only anomaly threshold selection (`97th percentile of normal validation errors`).
- [x] Evaluate once on held-out test data (F1, PR-AUC, ROC-AUC, FPR, confusion matrix).
- [x] Compare dense, compact, dropout, and L1-sparse variants.
- [x] Expose evaluation results and human-review updates through the backend API.

**Deliverable:** Tested defensive anomaly-detection module.

### Phase 3 — Core Platform and Asset Management

- [x] Set up the Django project and React application.
- [x] Support PostgreSQL via `.env` (`USE_POSTGRES=true`) with zero-setup SQLite fallback for local dev/tests.
- [x] Implement authentication and role-based authorization (`admin`, `analyst`, `viewer`).
- [x] Create asset-management endpoints and screens.
- [x] Add vulnerability-record import and row-level validation.
- [x] Track finding status and remediation notes.
- [x] Add automated tests (`backend/tests/test_platform.py`).

**Deliverable:** A usable platform for managing assets and supplied security findings.

### Phase 4 — RAG Security Knowledge Assistant

- [x] Curate a small, original defensive document collection (`data/sample/knowledge_docs/`).
- [x] Implement section-aware Markdown/text chunking and indexing.
- [x] Implement cosine-similarity retrieval (deterministic TF-IDF interface, swappable for `pgvector`).
- [x] Generate extractive grounded answers with exact source citations.
- [x] Explicitly abstain when documents lack sufficient evidence.
- [x] Test both grounded and unsupported questions.

**Deliverable:** A source-grounded cybersecurity document assistant.

### Phase 5 — Genetic Algorithm Risk Optimizer

- [x] Define the remediation-planning problem, binary chromosome, and weighted fitness function.
- [x] Implement selection, crossover, mutation, elitism, budget repair, and dependency closure.
- [x] Compare the GA result against severity-first and risk-to-effort greedy baselines.
- [x] Test repeatability and zero-budget/dependency edge cases.

**Deliverable:** An explainable remediation-planning prototype.

### Phase 6 — Integration and Dashboard

- [x] Connect all module APIs to the React + Recharts dashboard.
- [x] Display anomaly results, bottleneck/sparsity metrics, and human-review controls.
- [x] Display RAG answers with citations and abstention status.
- [x] Display prioritized GA remediation plans, baseline comparison, and assumptions.
- [x] Verify frontend production build (`npm run build`) and end-to-end API flow.

**Deliverable:** Integrated CyberLens AI MVP.

### Phase 7 — Quality, Documentation, and Release

- [x] Run backend automated tests (`pytest`) and frontend build (`vite build`).
- [x] Review validation/test separation and authentication permissions.
- [x] Document dataset/model limitations and setup instructions.
- [x] Publish committed MVP to GitHub.

---

## Quickstart (Local Development)

```bash
# 1. Python environment
python -m venv .venv
.venv\Scripts\activate      # or: source .venv/bin/activate
pip install -r requirements.txt

# 2. Run Phase 1 & Phase 2 reproducible PyTorch experiments
python ml/autoencoder_assignment/src/run_experiment.py --allow-sklearn-fallback
python ml/anomaly_detection/src/run_experiment.py

# 3. Migrate, seed demo data, test, and start backend
cd backend
python manage.py migrate
python manage.py seed_cyberlens
pytest -v
python manage.py runserver

# 4. In another terminal, start the React dashboard
cd frontend
npm install
npm run dev
```

Local educational demo accounts created by `seed_cyberlens`:
- `admin` / `AdminDemo123!` (full access + approved RAG document management)
- `analyst` / `AnalystDemo123!` (manage assets, import findings, review anomalies, run GA planner)
- `viewer` / `ViewerDemo123!` (read-only access)

> Set `USE_POSTGRES=true` and configure `POSTGRES_*` variables in `.env` (copied from `.env.example`) to connect to PostgreSQL instead of the default local SQLite dev database.

## 7. Experiment and Evaluation Principles

To make the results credible:

- Keep training, validation, and test data separate.
- Use validation data for model selection and threshold decisions.
- Do not tune a model using test results.
- Record random seeds, configurations, package versions, and dataset sources.
- Compare models under equivalent conditions.
- Report both strengths and failures.
- Use suitable metrics; accuracy alone may be misleading when anomalous records are rare.
- Do not claim that latent representations improve classification or retrieval without a separate downstream evaluation.

For anomaly detection, possible metrics include precision, recall, F1-score, ROC-AUC, and PR-AUC when reliable labels are available. Also report false-positive behavior and the threshold-selection method.

## 8. Repository Structure

```text
cyberlens-ai/
|
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
|
├── docs/
│   ├── SRS.md
│   ├── architecture.md
│   ├── database-design.md
│   └── experiment-plan.md
|
├── backend/
│   ├── manage.py
│   ├── config/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── assets/
│   │   ├── vulnerabilities/
│   │   ├── anomalies/
│   │   ├── knowledge_assistant/
│   │   └── optimization/
│   └── tests/
|
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
|
├── ml/
│   ├── autoencoder_assignment/
│   │   ├── data/
│   │   ├── notebooks/
│   │   ├── src/
│   │   ├── outputs/
│   │   └── README.md
│   ├── anomaly_detection/
│   └── sparsity_experiments/
|
├── data/
│   ├── sample/
│   └── README.md
|
└── reports/
    ├── figures/
    └── evaluations/
```

Do not commit private, confidential, or large raw datasets. Document how to obtain permitted datasets and keep credentials in environment variables rather than source control.

## 9. Reproducibility and Git Workflow

Use meaningful commits that describe actual completed work. Examples:

```text
docs: define CyberLens AI problem and project scope
docs: add initial software requirements specification
chore: initialize Django and React applications
feat: add asset management models and API
feat: add vulnerability record import
feat: implement autoencoder training pipeline
feat: compare autoencoder bottleneck dimensions
test: add anomaly scoring tests
feat: add security document ingestion
feat: implement source-grounded document retrieval
feat: add genetic algorithm remediation optimizer
feat: compare sparse and dense model variants
feat: add security analytics dashboard
docs: document model evaluation and limitations
```

Before committing:

1. Run the relevant tests.
2. Review the changed files.
3. Make sure no credentials or private data are included.
4. Commit one coherent unit of work.

## 10. Project Limitations and Responsible Use

- Use only public, synthetic, or explicitly authorized data.
- Do not scan, access, or test systems without permission.
- Imported vulnerability records are not proof that a system is currently vulnerable.
- Anomaly detection can produce false positives and false negatives.
- RAG answers depend on document quality and retrieval coverage.
- Genetic algorithm recommendations depend on the assumptions and weights in the fitness function.
- Sparse models are not automatically faster on every device or framework.
- Human review is required before any real security or remediation decision.

## 11. Definition of a Successful MVP

The first complete version should allow an authorized user to:

1. Sign in and manage a small inventory of assets.
2. Import or enter vulnerability findings from an authorized source.
3. View anomaly-detection results from a documented dataset.
4. Ask questions about a curated security document collection and inspect the cited passages.
5. Generate a resource-aware remediation plan and understand why items were prioritized.
6. Review model metrics, assumptions, and known limitations.

The MVP is successful when these workflows work end to end, are tested, and can be demonstrated with reproducible sample data.

## 12. First Action

Do not start by building every module at once.

Begin with Phase 0:

1. Confirm this README as the project direction.
2. Write the SRS and define the MVP requirements.
3. Inspect the autoencoder assignment dataset.
4. Complete and document the three-bottleneck experiment.
5. Use those foundations to build the cybersecurity anomaly-detection module.

The goal is not just to make an AI dashboard. The goal is to build a defensible, testable system and understand the reasoning behind every component.
