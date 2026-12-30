# Anomaly Monitoring & Autoencoder Interpretation Guide (Sample — v1.0)

**Document ID:** GUI-AM-004  
**Status:** Approved Educational Sample

## 1. What Reconstruction Error Means
An autoencoder learns to compress and reconstruct patterns observed during training on normal activity. A high reconstruction error indicates that a record differs from the learned baseline pattern — it does **not** confirm malicious intent or an active cyberattack.

## 2. Common Causes of Benign False Positives
- Large authorized data backups or software update downloads.
- Seasonal traffic spikes such as exam registration or grant deadlines.
- Newly deployed services whose normal traffic profile was absent from the training partition.
- Sensor/logging glitches or missing numeric values.

## 3. Common Causes of False Negatives
- Slow, low-volume deviations that resemble normal baseline distributions.
- Poisoned training data that inadvertently contained anomalous traffic.
- Overly aggressive compression (very small bottleneck) or excessive sparsity that discards subtle diagnostic signals.

## 4. Recommended Analyst Triage Checklist
1. Check the record's reconstruction error relative to the validation-selected threshold.
2. Confirm which model experiment and dataset generated the score.
3. Inspect the underlying feature summary (bytes, duration, failed logins, hour of day).
4. Cross-check change logs, maintenance calendars, and asset criticality.
5. Record a review status (`benign`, `needs_investigation`, or `escalated`) with brief reasoning.
