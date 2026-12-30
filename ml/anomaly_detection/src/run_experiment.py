"""Phase 2: Cybersecurity Anomaly Detection & Sparsity Study (PyTorch).

Uses a transparent, reproducible synthetic network/auth activity dataset by
default (or an external CSV via --csv). Strictly trains on normal-only training
records, selects checkpoints and anomaly thresholds ONLY on validation data,
and evaluates held-out test data once per frozen model.

Compares dense baseline, compact bottleneck, dropout-regularized, and L1-sparse
latent representation variants.
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[3]
SAMPLE_CSV = ROOT / "data" / "sample" / "synthetic_network_activity.csv"
REPORT_EVAL = ROOT / "reports" / "evaluations" / "phase2_anomaly_experiments.json"
REPORT_FIGS = ROOT / "reports" / "figures"

FEATURE_COLS = [
    "duration_sec",
    "src_bytes",
    "dst_bytes",
    "packet_count",
    "failed_logins",
    "unique_dst_ports",
    "hour_of_day",
    "avg_packet_size",
    "internal_ratio",
    "conn_error_rate",
]


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def generate_synthetic_activity(n_normal: int = 3600, n_anom: int = 360, seed: int = 42) -> pd.DataFrame:
    """Create clearly documented synthetic network/auth flow summaries."""
    rng = np.random.default_rng(seed)
    rows = []

    # Normal office/university baseline traffic
    for i in range(n_normal):
        duration = float(np.clip(rng.lognormal(mean=2.0, sigma=0.7), 0.2, 180.0))
        packets = float(np.clip(rng.poisson(lam=28) + 2, 1, 220))
        avg_pkt = float(np.clip(rng.normal(420, 120), 60, 1400))
        src_bytes = float(packets * avg_pkt * rng.uniform(0.35, 0.7))
        dst_bytes = float(packets * avg_pkt * rng.uniform(0.5, 1.4))
        failed_logins = float(rng.choice([0, 0, 0, 0, 0, 1, 2], p=[0.62, 0.14, 0.10, 0.06, 0.04, 0.03, 0.01]))
        unique_ports = float(np.clip(rng.poisson(lam=2.2) + 1, 1, 12))
        hour = float(np.clip(rng.normal(13.0, 3.2), 0, 23.9))
        internal_ratio = float(np.clip(rng.beta(8, 2.5), 0.05, 1.0))
        err_rate = float(np.clip(rng.beta(1.2, 22.0), 0.0, 0.35))

        # Inject occasional benign backup bursts (causes realistic false positives)
        scenario = "normal"
        if rng.random() < 0.03:
            scenario = "benign_backup"
            src_bytes *= rng.uniform(2.5, 4.5)
            dst_bytes *= rng.uniform(2.0, 4.0)
            duration *= rng.uniform(2.0, 3.5)
            hour = float(rng.uniform(1.0, 4.5))

        rows.append(
            {
                "record_ref": f"NET-N-{i:05d}",
                "duration_sec": round(duration, 3),
                "src_bytes": round(src_bytes, 1),
                "dst_bytes": round(dst_bytes, 1),
                "packet_count": round(packets, 1),
                "failed_logins": failed_logins,
                "unique_dst_ports": unique_ports,
                "hour_of_day": round(hour, 2),
                "avg_packet_size": round(avg_pkt, 2),
                "internal_ratio": round(internal_ratio, 3),
                "conn_error_rate": round(err_rate, 4),
                "label": 0,
                "scenario": scenario,
            }
        )

    # Synthetic anomalous activity patterns
    scenarios = ["port_scan_burst", "auth_bruteforce_like", "outbound_spike", "subtle_offhours_drift"]
    for i in range(n_anom):
        sc = scenarios[i % len(scenarios)]
        if sc == "port_scan_burst":
            duration = float(rng.uniform(0.5, 15.0))
            packets = float(rng.uniform(120, 420))
            avg_pkt = float(rng.uniform(50, 130))
            src_bytes = packets * avg_pkt
            dst_bytes = float(rng.uniform(100, 1500))
            failed_logins = 0.0
            unique_ports = float(rng.integers(25, 140))
            hour = float(rng.uniform(0, 23.9))
            internal_ratio = float(rng.uniform(0.6, 1.0))
            err_rate = float(rng.uniform(0.45, 0.95))
        elif sc == "auth_bruteforce_like":
            duration = float(rng.uniform(5.0, 60.0))
            packets = float(rng.uniform(40, 160))
            avg_pkt = float(rng.uniform(180, 380))
            src_bytes = packets * avg_pkt * 0.7
            dst_bytes = packets * avg_pkt * 0.4
            failed_logins = float(rng.integers(12, 65))
            unique_ports = float(rng.integers(1, 3))
            hour = float(rng.choice([rng.uniform(0, 5), rng.uniform(21, 23.9)]))
            internal_ratio = float(rng.uniform(0.0, 0.35))
            err_rate = float(rng.uniform(0.3, 0.75))
        elif sc == "outbound_spike":
            duration = float(rng.uniform(60.0, 420.0))
            packets = float(rng.uniform(260, 750))
            avg_pkt = float(rng.uniform(1050, 1480))
            src_bytes = packets * avg_pkt * rng.uniform(1.8, 3.2)
            dst_bytes = float(rng.uniform(2000, 18000))
            failed_logins = 0.0
            unique_ports = float(rng.integers(1, 5))
            hour = float(rng.uniform(0.5, 4.5))
            internal_ratio = float(rng.uniform(0.0, 0.25))
            err_rate = float(rng.uniform(0.02, 0.15))
        else:  # subtle_offhours_drift (harder — illustrates false negatives)
            duration = float(rng.uniform(15.0, 95.0))
            packets = float(rng.uniform(35, 90))
            avg_pkt = float(rng.uniform(450, 750))
            src_bytes = packets * avg_pkt * 0.9
            dst_bytes = packets * avg_pkt * 0.7
            failed_logins = float(rng.integers(2, 6))
            unique_ports = float(rng.integers(5, 14))
            hour = float(rng.uniform(1.0, 5.0))
            internal_ratio = float(rng.uniform(0.15, 0.55))
            err_rate = float(rng.uniform(0.18, 0.38))

        rows.append(
            {
                "record_ref": f"NET-A-{i:05d}",
                "duration_sec": round(duration, 3),
                "src_bytes": round(src_bytes, 1),
                "dst_bytes": round(dst_bytes, 1),
                "packet_count": round(packets, 1),
                "failed_logins": failed_logins,
                "unique_dst_ports": unique_ports,
                "hour_of_day": round(hour, 2),
                "avg_packet_size": round(avg_pkt, 2),
                "internal_ratio": round(internal_ratio, 3),
                "conn_error_rate": round(err_rate, 4),
                "label": 1,
                "scenario": sc,
            }
        )

    df = pd.DataFrame(rows)
    return df.sample(frac=1.0, random_state=seed).reset_index(drop=True)


class TabularAutoencoder(nn.Module):
    def __init__(self, input_dim: int, bottleneck: int, dropout: float = 0.0) -> None:
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 32),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, bottleneck),
        )
        self.decoder = nn.Sequential(
            nn.Linear(bottleneck, 16),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(16, 32),
            nn.ReLU(),
            nn.Linear(32, input_dim),
        )

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        z = self.encoder(x)
        x_hat = self.decoder(z)
        return x_hat, z


def run_variant(
    spec: dict,
    X_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    df_test_meta: pd.DataFrame,
    epochs: int,
    seed: int,
) -> tuple[dict, np.ndarray, np.ndarray]:
    set_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = TabularAutoencoder(
        input_dim=X_train.shape[1],
        bottleneck=spec["bottleneck"],
        dropout=spec["dropout"],
    ).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=2e-3)
    criterion = nn.MSELoss()

    loader = DataLoader(TensorDataset(torch.from_numpy(X_train)), batch_size=64, shuffle=True)
    X_val_t = torch.from_numpy(X_val).to(device)
    X_test_t = torch.from_numpy(X_test).to(device)
    val_normal_mask = y_val == 0

    best_val_mse = float("inf")
    best_epoch = 0
    best_state = None
    l1_lambda = spec["l1_lambda"]

    t0 = time.perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        for (bx,) in loader:
            bx = bx.to(device)
            optimizer.zero_grad()
            recon, z = model(bx)
            loss = criterion(recon, bx)
            if l1_lambda > 0:
                loss = loss + l1_lambda * torch.mean(torch.abs(z))
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.no_grad():
            vr, _ = model(X_val_t[val_normal_mask])
            val_mse = criterion(vr, X_val_t[val_normal_mask]).item()
        if val_mse < best_val_mse:
            best_val_mse = float(val_mse)
            best_epoch = epoch
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    train_seconds = time.perf_counter() - t0
    assert best_state is not None
    model.load_state_dict(best_state)

    # Validation-only threshold selection (97th percentile of normal validation errors)
    model.eval()
    with torch.no_grad():
        val_recon, val_z = model(X_val_t)
        val_errors = torch.mean((X_val_t - val_recon) ** 2, dim=1).cpu().numpy()
        val_sparsity = float((torch.abs(val_z) < 0.05).float().mean().item())

    threshold = float(np.percentile(val_errors[val_normal_mask], 97.0))

    # Single held-out test pass after config & threshold are frozen
    t_inf0 = time.perf_counter()
    with torch.no_grad():
        test_recon, test_z = model(X_test_t)
    inf_ms_per_sample = ((time.perf_counter() - t_inf0) * 1000.0) / max(len(X_test), 1)

    test_errors = torch.mean((X_test_t - test_recon) ** 2, dim=1).cpu().numpy()
    test_sparsity = float((torch.abs(test_z) < 0.05).float().mean().item())
    preds = (test_errors >= threshold).astype(int)

    tn = int(np.sum((preds == 0) & (y_test == 0)))
    fp = int(np.sum((preds == 1) & (y_test == 0)))
    fn = int(np.sum((preds == 0) & (y_test == 1)))
    tp = int(np.sum((preds == 1) & (y_test == 1)))

    metrics = {
        "best_epoch": best_epoch,
        "val_normal_mse": round(best_val_mse, 5),
        "test_normal_mse": round(float(np.mean(test_errors[y_test == 0])), 5),
        "test_anomaly_mse": round(float(np.mean(test_errors[y_test == 1])), 5),
        "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, preds, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, test_errors)), 4),
        "pr_auc": round(float(average_precision_score(y_test, test_errors)), 4),
        "false_positive_rate": round(fp / max(fp + tn, 1), 4),
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "latent_near_zero_ratio": round(test_sparsity, 4),
        "val_latent_near_zero_ratio": round(val_sparsity, 4),
    }

    # Build a balanced, explainable subset of records for dashboard inspection
    scored_df = df_test_meta.copy()
    scored_df["reconstruction_error"] = test_errors
    scored_df["is_flagged"] = preds.astype(bool)

    flagged_sample = scored_df.sort_values("reconstruction_error", ascending=False).head(30)
    normal_sample = scored_df[scored_df["is_flagged"] == False].head(15)
    combined_sample = pd.concat([flagged_sample, normal_sample]).drop_duplicates("record_ref")

    sample_records = []
    for _, row in combined_sample.iterrows():
        sample_records.append(
            {
                "record_ref": str(row["record_ref"]),
                "reconstruction_error": round(float(row["reconstruction_error"]), 5),
                "is_flagged": bool(row["is_flagged"]),
                "ground_truth_label": "anomaly" if int(row["label"]) == 1 else "normal",
                "feature_summary": {
                    "scenario": str(row["scenario"]),
                    **{col: float(row[col]) for col in FEATURE_COLS},
                },
            }
        )

    result = {
        "name": spec["name"],
        "experiment_type": spec["experiment_type"],
        "bottleneck_size": spec["bottleneck"],
        "sparsity_config": {"dropout": spec["dropout"], "l1_lambda": spec["l1_lambda"]},
        "parameter_count": int(sum(p.numel() for p in model.parameters())),
        "threshold_value": round(threshold, 5),
        "threshold_method": "validation_normal_97th_percentile",
        "metrics": metrics,
        "train_seconds": round(train_seconds, 4),
        "inference_ms_per_sample": round(inf_ms_per_sample, 6),
        "sample_records": sample_records,
    }
    return result, test_errors, y_test


def save_plots(results: list[dict], baseline_errors: np.ndarray, y_test: np.ndarray, baseline_thr: float) -> None:
    REPORT_FIGS.mkdir(parents=True, exist_ok=True)

    # 1. Error distribution for baseline dense autoencoder
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(np.log1p(baseline_errors[y_test == 0]), bins=40, alpha=0.65, label="Normal (held-out test)")
    ax.hist(np.log1p(baseline_errors[y_test == 1]), bins=40, alpha=0.65, label="Synthetic Anomaly (test)")
    ax.axvline(np.log1p(baseline_thr), color="crimson", linestyle="--", linewidth=1.8, label=f"Val threshold ({baseline_thr:.3f})")
    ax.set_xlabel("log(1 + Reconstruction MSE)")
    ax.set_ylabel("Record Count")
    ax.set_title("Phase 2: Held-Out Reconstruction Error Distribution (dense_b8)")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(REPORT_FIGS / "phase2_error_distribution.png", dpi=140)
    plt.close(fig)

    # 2. Sparsity vs detection metrics comparison
    names = [r["name"] for r in results]
    f1s = [r["metrics"]["f1"] for r in results]
    praucs = [r["metrics"]["pr_auc"] for r in results]
    sparsity = [r["metrics"]["latent_near_zero_ratio"] for r in results]

    x = np.arange(len(names))
    w = 0.25
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(x - w, f1s, w, label="F1-Score")
    ax.bar(x, praucs, w, label="PR-AUC")
    ax.bar(x + w, sparsity, w, label="Latent Near-Zero Ratio")
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("Score / Ratio")
    ax.set_title("Phase 2: Dense vs. Compact vs. Dropout vs. L1-Sparse Autoencoders")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(REPORT_FIGS / "phase2_sparsity_comparison.png", dpi=140)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 2 anomaly detection & sparsity experiments.")
    parser.add_argument("--epochs", type=int, default=45)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    SAMPLE_CSV.parent.mkdir(parents=True, exist_ok=True)
    REPORT_EVAL.parent.mkdir(parents=True, exist_ok=True)

    df = generate_synthetic_activity(seed=args.seed)
    df.to_csv(SAMPLE_CSV, index=False)

    # Strictly separate normal vs anomaly so training sees ONLY normal activity
    df_norm = df[df["label"] == 0].reset_index(drop=True)
    df_anom = df[df["label"] == 1].reset_index(drop=True)

    # 60% normal train / 20% normal val / 20% normal test
    n_train_end = int(len(df_norm) * 0.60)
    n_val_end = int(len(df_norm) * 0.80)
    df_train = df_norm.iloc[:n_train_end]
    df_val_norm = df_norm.iloc[n_train_end:n_val_end]
    df_test_norm = df_norm.iloc[n_val_end:]

    a_val_end = len(df_anom) // 2
    df_val = pd.concat([df_val_norm, df_anom.iloc[:a_val_end]]).reset_index(drop=True)
    df_test = pd.concat([df_test_norm, df_anom.iloc[a_val_end:]]).reset_index(drop=True)

    # Fit scaler strictly on training partition
    scaler = StandardScaler()
    X_train = scaler.fit_transform(df_train[FEATURE_COLS].to_numpy(dtype=np.float32)).astype(np.float32)
    X_val = scaler.transform(df_val[FEATURE_COLS].to_numpy(dtype=np.float32)).astype(np.float32)
    X_test = scaler.transform(df_test[FEATURE_COLS].to_numpy(dtype=np.float32)).astype(np.float32)
    y_val = df_val["label"].to_numpy(dtype=int)
    y_test = df_test["label"].to_numpy(dtype=int)

    variants = [
        {"name": "dense_b8", "experiment_type": "anomaly_dense", "bottleneck": 8, "dropout": 0.0, "l1_lambda": 0.0},
        {"name": "dense_b3", "experiment_type": "anomaly_dense", "bottleneck": 3, "dropout": 0.0, "l1_lambda": 0.0},
        {"name": "dropout_b8", "experiment_type": "anomaly_sparse", "bottleneck": 8, "dropout": 0.2, "l1_lambda": 0.0},
        {"name": "sparse_l1_b8", "experiment_type": "anomaly_sparse", "bottleneck": 8, "dropout": 0.0, "l1_lambda": 1e-2},
    ]

    results = []
    baseline_errors = None
    baseline_thr = 0.0
    for spec in variants:
        res, errs, _ = run_variant(spec, X_train, X_val, y_val, X_test, y_test, df_test, args.epochs, args.seed)
        results.append(res)
        if spec["name"] == "dense_b8":
            baseline_errors = errs
            baseline_thr = res["threshold_value"]

    assert baseline_errors is not None
    save_plots(results, baseline_errors, y_test, baseline_thr)

    payload = {
        "experiment_group": "phase2_anomaly_and_sparsity",
        "dataset_name": "synthetic_network_activity_v1",
        "dataset_source": "Generated deterministically by ml/anomaly_detection/src/run_experiment.py",
        "disclaimer": (
            "Synthetic dataset for educational defensive testing. High reconstruction error "
            "indicates deviation from baseline patterns and is NOT proof of an attack."
        ),
        "random_seed": args.seed,
        "splits": {
            "train_normal_only": len(df_train),
            "validation_total": len(df_val),
            "validation_anomalies": int(y_val.sum()),
            "test_total": len(df_test),
            "test_anomalies": int(y_test.sum()),
        },
        "package_versions": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "numpy": np.__version__,
        },
        "runs": results,
    }

    with REPORT_EVAL.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"Saved Phase 2 evaluation to {REPORT_EVAL}")
    for r in results:
        m = r["metrics"]
        print(
            f"  {r['name']:13s} | params={r['parameter_count']:4d} | thr={r['threshold_value']:.3f} | "
            f"F1={m['f1']:.3f} | PR-AUC={m['pr_auc']:.3f} | ROC-AUC={m['roc_auc']:.3f} | "
            f"FPR={m['false_positive_rate']:.3f} | sparsity={m['latent_near_zero_ratio']:.3f}"
        )


if __name__ == "__main__":
    main()
