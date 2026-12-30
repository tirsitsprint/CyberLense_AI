# Data Directory

Do **not** commit private, confidential, or large raw datasets to this repository.

- `sample/` — Small, non-sensitive synthetic samples suitable for demos and automated tests.
- Document here how to obtain any permitted public dataset, its license, version/checksum, features, labels (if available), and known limitations.

## Permitted Datasets

| Dataset | Module | Status | Source & License | Notes |
| --- | --- | --- | --- | --- |
| `digits_autoencoder.csv` | Phase 1 (`ml/autoencoder_assignment/data/`) | Generated locally (gitignored) | `sklearn.datasets.load_digits` fallback | Learning exercise only — not cybersecurity data. |
| `synthetic_network_activity.csv` | Phase 2 (`data/sample/`) | Committed synthetic sample | Deterministic generator (`seed=42`) | Clean synthetic flows for testing & demos; not real-world traffic. |
| `sample_vulnerabilities.csv` | Phase 3 & 5 (`data/sample/`) | Committed synthetic sample | Authored educational sample | 12 synthetic findings including one dependency (`SYN-VULN-008 -> SYN-VULN-007`). |
| `knowledge_docs/*.md` | Phase 4 (`data/sample/knowledge_docs/`) | Committed sample corpus | Original educational Markdown guides | 4 defensive policy/IR/VM/anomaly guides for RAG grounding. |
