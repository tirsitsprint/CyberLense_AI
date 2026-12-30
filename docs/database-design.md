# Initial Database Design — CyberLens AI

**Version:** 0.1 (Draft for Phase 0 Review)  
**Target Engine:** PostgreSQL (with `pgvector` enabled in Phase 4 when RAG storage is needed)

---

## 1. Entity-Relationship Overview

```mermaid
erDiagram
    USER ||--o{ ASSET : owns_or_manages
    USER ||--o{ VULNERABILITY_FINDING : reviews
    USER ||--o{ KNOWLEDGE_DOCUMENT : uploads
    USER ||--o{ REMEDIATION_PLAN : creates

    ASSET ||--o{ VULNERABILITY_FINDING : has

    ML_EXPERIMENT ||--o{ ANOMALY_RECORD : produces

    KNOWLEDGE_DOCUMENT ||--o{ DOCUMENT_CHUNK : split_into

    REMEDIATION_PLAN ||--o{ REMEDIATION_PLAN_ITEM : contains
    VULNERABILITY_FINDING ||--o{ REMEDIATION_PLAN_ITEM : included_in

    USER {
        uuid id PK
        string username
        string email
        string role
        datetime created_at
    }

    ASSET {
        uuid id PK
        string name
        string asset_type
        string environment
        int criticality
        string owner_group
        text notes
        uuid created_by FK
        datetime created_at
        datetime updated_at
    }

    VULNERABILITY_FINDING {
        uuid id PK
        uuid asset_id FK
        string external_ref
        string title
        string severity
        float cvss_like_score
        float business_impact
        float estimated_hours
        string status
        string source_type
        text remediation_notes
        datetime imported_at
        uuid reviewed_by FK
    }

    ML_EXPERIMENT {
        uuid id PK
        string name
        string experiment_type
        string dataset_name
        string dataset_version
        int random_seed
        int bottleneck_size
        jsonb sparsity_config
        int parameter_count
        float threshold_value
        string threshold_method
        jsonb metrics
        float train_seconds
        float inference_ms
        string status
        datetime created_at
    }

    ANOMALY_RECORD {
        uuid id PK
        uuid experiment_id FK
        string record_ref
        float reconstruction_error
        bool is_flagged
        string ground_truth_label
        jsonb feature_summary
        string review_status
        text analyst_notes
    }

    KNOWLEDGE_DOCUMENT {
        uuid id PK
        string title
        string doc_type
        string source_name
        string version_label
        bool is_approved
        uuid uploaded_by FK
        datetime uploaded_at
    }

    DOCUMENT_CHUNK {
        uuid id PK
        uuid document_id FK
        int chunk_index
        text content
        vector embedding
        jsonb metadata
    }

    REMEDIATION_PLAN {
        uuid id PK
        string name
        string strategy
        float budget_hours
        jsonb fitness_weights
        jsonb ga_config
        int random_seed
        float total_fitness
        float baseline_fitness
        float total_hours_used
        text assumptions_summary
        uuid created_by FK
        datetime created_at
    }

    REMEDIATION_PLAN_ITEM {
        uuid id PK
        uuid plan_id FK
        uuid finding_id FK
        bool selected
        int execution_order
        string rationale
    }
```

---

## 2. Table Notes & Design Decisions

### `users` (Django custom user model in `accounts`)
- **Roles:** `admin`, `analyst`, `viewer`.
- Passwords managed strictly through Django's built-in hashing; never store plaintext secrets.

### `assets` (`assets`)
- `criticality`: integer `1` (low) to `5` (mission-critical), used as an input factor for remediation prioritization.
- `asset_type`: e.g., `server`, `workstation`, `network_device`, `web_app`, `database`, `other`.
- `environment`: e.g., `production`, `staging`, `lab`, `academic`.

### `vulnerability_findings` (`vulnerabilities`)
- `external_ref`: optional CVE or authorized report ID (nullable for manually entered items).
- `source_type`: e.g., `manual`, `csv_import`, `json_import`, `synthetic_sample`.
- `status`: `open`, `in_progress`, `mitigated`, `accepted_risk`, `false_positive`.
- Dependencies between findings can be modeled via a join table (`finding_dependencies(finding_id, depends_on_finding_id)`) in Phase 5 when scheduling constraints are implemented.

### `ml_experiments` & `anomaly_records` (`anomalies`)
- `experiment_type`: `autoencoder_digits`, `anomaly_dense`, `anomaly_sparse`.
- Keeping `metrics`, `sparsity_config`, and `feature_summary` as `JSONB` allows recording evolving evaluation metrics (MSE, MAE, precision, recall, F1, ROC-AUC, PR-AUC, false-positive rate) without frequent breaking migrations.
- `ground_truth_label` is nullable because real/unlabeled activity logs may not have verified labels; when present from a benchmark dataset, it is stored solely for evaluation review.
- `review_status`: `unreviewed`, `benign`, `needs_investigation`, `escalated` — reinforcing human-in-the-loop review.

### `knowledge_documents` & `document_chunks` (`knowledge_assistant`)
- Only `is_approved = true` documents are eligible for RAG retrieval.
- `embedding` column uses `pgvector` once Phase 4 enables it; during earlier phases these tables are not required to run migrations.
- `chunk_index` and `metadata` (page number, section heading) allow exact passage citations.

### `remediation_plans` & `remediation_plan_items` (`optimization`)
- `strategy`: e.g., `genetic_algorithm`, `greedy_severity`, `greedy_risk_effort`.
- Saving both `fitness_weights`, `ga_config`, `random_seed`, and `assumptions_summary` guarantees every suggested plan can be audited and reproduced.

---

## 3. Indexing Plan (Initial)

- `assets(criticality, environment)` for inventory filtering.
- `vulnerability_findings(asset_id, status, severity)` for dashboards and optimizer input queries.
- `anomaly_records(experiment_id, is_flagged, reconstruction_error DESC)` for triage views.
- `document_chunks(document_id, chunk_index)` and a vector similarity index (e.g., HNSW/IVFFlat via `pgvector`) in Phase 4.
- `remediation_plan_items(plan_id, selected)` for plan comparison screens.
