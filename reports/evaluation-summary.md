# Evaluation Summary & Limitations — CyberLens AI

**Generated:** 2026-12-30  
**Random seed:** `42`  
**Stack:** Python 3.11.9 · PyTorch `2.16.0+cpu` · Django `5.2.20` · React 18 / Recharts

---

## 1. Phase 1 — Digits Autoencoder Foundation Exercise

> **Important boundary:** Handwritten digit images are strictly a learning exercise for encoding, bottleneck compression, reconstruction loss, validation, and model comparison. They are **not** cybersecurity data.

- **Dataset source:** `sklearn.datasets.load_digits` (1,797 8×8 grayscale digits), exported locally to `ml/autoencoder_assignment/data/digits_autoencoder.csv` (gitignored) because an external assignment CSV was not supplied.
- **Split:** 70% train / 15% validation / 15% test (strictly isolated; scaling fitted on train only).
- **Outputs:** [phase1_digits_autoencoder.json](evaluations/phase1_digits_autoencoder.json), [phase1_loss_curves.png](figures/phase1_loss_curves.png), [phase1_reconstructions.png](figures/phase1_reconstructions.png).

| Bottleneck | Parameters | Best Val MSE | Held-Out Test MSE | Train Time (s) |
| --- | ---: | ---: | ---: | ---: |
| `b = 2` | 12,674 | 0.04283 | 0.03857 | 6.70 |
| `b = 8` | 13,064 | 0.02675 | 0.02522 | 8.55 |
| `b = 16` | 13,584 | 0.02681 | 0.02524 | 8.50 |

**Takeaway:** Increasing the bottleneck from 2 → 8 dramatically reduces reconstruction loss (~35% drop in test MSE), while 8 → 16 plateaus under this fixed 50-epoch schedule and architecture.

---

## 2. Phase 2 — Cybersecurity Anomaly Detection & Sparsity Study

- **Dataset:** `synthetic_network_activity_v1` (3,600 normal + 360 synthetic anomalous flow summaries generated deterministically by [run_experiment.py](../ml/anomaly_detection/src/run_experiment.py)).
- **Protocol:** Trained on **normal-only** training records; scaler fitted on train only; best checkpoint and anomaly threshold (`97th percentile of normal validation errors`) selected **strictly on validation data**; held-out test set evaluated once per frozen model.
- **Outputs:** [phase2_anomaly_experiments.json](evaluations/phase2_anomaly_experiments.json), [phase2_error_distribution.png](figures/phase2_error_distribution.png), [phase2_sparsity_comparison.png](figures/phase2_sparsity_comparison.png).

| Variant | Bottleneck | Params | Val Threshold | F1 | PR-AUC | ROC-AUC | FPR | Latent Near-Zero Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dense_b8` | 8 | 2,034 | 0.140 | 0.921 | 0.997 | 0.999 | 0.043 | 0.009 |
| `dense_b3` | 3 | 1,869 | 1.112 | 0.909 | 1.000 | 1.000 | 0.050 | 0.020 |
| `dropout_b8` (`p=0.2`) | 8 | 2,034 | 0.666 | 0.928 | 1.000 | 1.000 | 0.039 | 0.045 |
| `sparse_l1_b8` (`λ=1e-2`) | 8 | 2,034 | 0.107 | 0.930 | 0.996 | 0.999 | 0.037 | 0.041 |

**Key Observations & Limitations:**
- Near-perfect ROC-AUC/PR-AUC scores reflect clean statistical separation in the **synthetic** generator and must **not** be extrapolated to noisy real-world enterprise networks.
- Even on clean synthetic traffic, the 97th-percentile validation threshold yields ~3.7%–5.0% false positives (e.g., occasional large benign backups).
- `dropout_b8` and `sparse_l1_b8` modestly increased latent sparsity and F1 while lowering FPR compared to `dense_b8`, while `dense_b3` reduced parameters at a slight F1/FPR trade-off.
- Real-world validation requires testing on a documented public benchmark (e.g., NSL-KDD, UNSW-NB15, or cleaned CIC-IDS2017 subset) or explicitly authorized institutional logs.

---

## 3. Verification Status

- Automated backend tests (`pytest`): auth/RBAC, CSV vulnerability import validation, anomaly human-review status update, RAG grounding & unsupported-question abstention, and GA budget/dependency/repeatability checks.
- Frontend production build (`vite build`): verified green.
- RAG backend currently uses deterministic TF-IDF + cosine similarity (`rag_service.py`) behind a replaceable interface; upgrading to dense neural embeddings (`sentence-transformers` + `pgvector`) is a documented next iteration.
