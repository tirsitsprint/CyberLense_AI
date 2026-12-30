# Experiment and Evaluation Plan — CyberLens AI

**Version:** 0.1 (Draft for Phase 0 Review)  
**Date:** 2026-12-30

---

## 1. Core Experimental Rules

All CyberLens AI experiments must follow these rules:

1. **Strict split isolation:** Partition data into `train`, `validation`, and `test`. Never leak test rows into preprocessing statistics (scalers, encoders, imputers), model selection, or threshold tuning.
2. **Validation-only decisions:** Select checkpoints, hyperparameters, sparsity settings, and anomaly thresholds using the validation split only.
3. **Single held-out test pass:** Evaluate the test set once after the configuration is frozen.
4. **Reproducibility log:** Record random seed, Python/PyTorch/package versions, dataset source & version, preprocessing steps, and exact CLI parameters.
5. **Fair comparisons:** Compare bottleneck sizes and dense vs. sparse variants under identical splits, optimizers, epochs (or identical early-stopping rules), and hardware.
6. **Honest reporting:** Report weaknesses, false positives, false negatives, and cases where a smaller/sparse model degrades performance.

---

## 2. Phase 1 — Autoencoder Foundations (`digits_autoencoder.csv`)

> **Important boundary:** Handwritten digit images are strictly a learning exercise for encoding, bottleneck compression, reconstruction loss, validation, and model comparison. They are **not** cybersecurity data.

- **Status:** Dataset inspection pending (waiting for `digits_autoencoder.csv` to be supplied locally in `ml/autoencoder_assignment/data/` — excluded from Git).
- **Planned architecture:** Fully connected PyTorch autoencoder evaluated under identical training conditions.
- **Controlled variable:** Bottleneck sizes `2`, `8`, and `16`.
- **Selection criterion:** Best validation reconstruction loss checkpoint.
- **Reported outputs:**
  - Train/validation loss curves per bottleneck size
  - Side-by-side original vs. reconstructed examples from held-out test data
  - Final test MSE/MAE (computed once after setup is frozen)
  - Parameter count, training time, and inference latency
  - Qualitative analysis of information lost at smaller bottlenecks

---

## 3. Phase 2 — Cybersecurity Dataset Selection & Anomaly Detection

### 3.1 Candidate Public / Synthetic Datasets

| Dataset | Type | Strengths | Limitations / Risks | Status |
| --- | --- | --- | --- | --- |
| **Synthetic Network/Auth Log Generator** | Synthetic | Fully transparent ground truth, zero licensing/privacy risk, controllable anomaly rate. | May oversimplify real-world noise and correlations. | Candidate (good for smoke tests & unit tests) |
| **NSL-KDD** | Public benchmark (tabular network flows) | Clean train/test split, widely cited for educational anomaly detection, manageable size. | Older traffic patterns (derived from KDD'99); does not reflect modern encrypted traffic. | Candidate |
| **UNSW-NB15** | Public benchmark (tabular network flows) | More modern attack families and realistic benign traffic than NSL-KDD. | Larger, mixed categorical/numeric features requiring careful preprocessing and licensing review. | Candidate |
| **CIC-IDS2017 (sampled subset)** | Public benchmark (flow features) | Realistic multi-day enterprise-like flows. | Known labeling quirks and large file size; requires careful cleaning and documenting limitations. | Candidate (if scoped carefully) |

*Decision gate:* Final primary dataset choice will be confirmed before Phase 2 implementation. Do **not** commit large raw datasets into Git; document download instructions and checksums in `data/README.md`.

### 3.2 Anomaly Scoring & Threshold Selection
- Train the autoencoder primarily on normal/benign records from `train` (or clearly document if training data is semi-supervised/unlabeled).
- Compute per-record reconstruction error on `validation`.
- Select the anomaly threshold using a documented validation-only rule (e.g., validation percentile for unsupervised setup, or F1/recall-targeted threshold when reliable validation labels exist).
- Evaluate once on held-out `test` using:
  - Precision, Recall, F1-score
  - ROC-AUC and PR-AUC (especially important when anomalies are rare)
  - False-positive rate and concrete examples of false positives/negatives
  - Explicit reminder that accuracy alone is misleading under class imbalance

---

## 4. Sparsity Experiments (Phase 2 / Ongoing)

Compare baseline dense autoencoder against controlled variants:
- Dropout regularization (e.g., `p = 0.1, 0.2`)
- L1 / KL-divergence sparsity penalty on latent activations
- Reduced bottleneck dimensions
- Structured parameter count vs. performance trade-offs

Metrics recorded per run:
- Reconstruction loss (validation & held-out test)
- Downstream anomaly detection metrics (PR-AUC, ROC-AUC, F1 at validation-chosen threshold)
- Total and active/effective parameter count (and activation sparsity % where applicable)
- Training wall-clock time and inference time per batch (noting hardware used; sparse models are not automatically faster on every device/framework)

---

## 5. Phase 4 — RAG Evaluation Plan

Test the knowledge assistant against a small curated evaluation set containing:
1. **Answerable policy/procedure questions** — check whether the expected source document/passage is retrieved (hit@k) and cited accurately.
2. **Multi-passage synthesis questions** — check factual grounding with no unsupported extrapolation.
3. **Unsupported / out-of-scope questions** — verify the assistant explicitly states insufficient evidence instead of inventing policy requirements or claiming an asset is affected.

---

## 6. Phase 5 — Genetic Algorithm Evaluation Plan

Compare the GA optimizer against deterministic baselines on reproducible synthetic/sample vulnerability sets:
- **Baselines:** (a) Severity-first greedy, (b) Risk-to-effort ratio greedy.
- **Checks:**
  - Hard constraint compliance (budget/staff hours never exceeded; dependencies respected).
  - Repeatability across multiple random seeds (report mean, std, min, max fitness).
  - Runtime scaling with increasing numbers of findings.
  - Sensitivity analysis showing how changing weights shifts the recommended plan.
  - Edge cases: zero budget, infeasible dependencies, duplicate findings, missing optional fields.

---

## 7. Experiment Metadata Template

Every recorded experiment should save a JSON record matching:

```json
{
  "experiment_id": "ae-digits-b8-seed42",
  "phase": "phase-1",
  "dataset": "digits_autoencoder.csv",
  "dataset_sha256": "<record-when-inspected>",
  "random_seed": 42,
  "package_versions": {
    "python": "<version>",
    "torch": "<version>"
  },
  "model_config": {
    "bottleneck_size": 8,
    "dropout": 0.0,
    "sparsity_penalty": null
  },
  "threshold_method": null,
  "validation_metrics": {},
  "test_metrics": {},
  "timing": {
    "train_seconds": null,
    "inference_ms_per_sample": null
  },
  "notes": "Frozen setup before single test evaluation."
}
```
