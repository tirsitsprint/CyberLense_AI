"""Phase 1: Reproducible PyTorch Autoencoder Experiment on Handwritten Digits.

Compares bottleneck sizes 2, 8, and 16 under identical training conditions.
NOTE: Handwritten digit images are strictly a foundational ML exercise and are
NOT cybersecurity data.

Usage:
    python ml/autoencoder_assignment/src/run_experiment.py --allow-sklearn-fallback
"""

from __future__ import annotations

import argparse
import hashlib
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
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = ROOT / "ml" / "autoencoder_assignment" / "data" / "digits_autoencoder.csv"
OUTPUT_DIR = ROOT / "ml" / "autoencoder_assignment" / "outputs"
REPORT_EVAL = ROOT / "reports" / "evaluations" / "phase1_digits_autoencoder.json"
REPORT_FIGS = ROOT / "reports" / "figures"


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class DigitsAutoencoder(nn.Module):
    def __init__(self, input_dim: int, bottleneck: int) -> None:
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, bottleneck),
        )
        self.decoder = nn.Sequential(
            nn.Linear(bottleneck, 32),
            nn.ReLU(),
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.Linear(64, input_dim),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        z = self.encoder(x)
        x_hat = self.decoder(z)
        return x_hat, z


def load_or_prepare_dataset(allow_fallback: bool) -> tuple[np.ndarray, np.ndarray, str, dict]:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    source = "local_digits_autoencoder_csv"

    if not DATA_PATH.exists():
        if not allow_fallback:
            raise FileNotFoundError(
                f"Expected dataset at {DATA_PATH}. Supply digits_autoencoder.csv "
                "or pass --allow-sklearn-fallback to export sklearn.datasets.load_digits()."
            )
        digits = load_digits()
        df = pd.DataFrame(digits.data, columns=[f"pixel_{i}" for i in range(digits.data.shape[1])])
        df["label"] = digits.target
        df.to_csv(DATA_PATH, index=False)
        source = "sklearn.datasets.load_digits (exported locally because external CSV was not supplied)"

    df = pd.read_csv(DATA_PATH)
    inspection = {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "missing_values": int(df.isna().sum().sum()),
        "has_label_column": "label" in df.columns,
        "sha256": sha256_file(DATA_PATH),
    }

    if "label" in df.columns:
        y = df["label"].to_numpy()
        X_df = df.drop(columns=["label"])
    else:
        y = np.zeros(len(df), dtype=int)
        X_df = df

    X = X_df.apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy(dtype=np.float32)
    inspection["feature_dim"] = int(X.shape[1])
    inspection["raw_min"] = float(X.min())
    inspection["raw_max"] = float(X.max())
    return X, y, source, inspection


def train_one_bottleneck(
    bottleneck: int,
    X_train: np.ndarray,
    X_val: np.ndarray,
    X_test: np.ndarray,
    epochs: int,
    batch_size: int,
    lr: float,
    seed: int,
) -> dict:
    set_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = DigitsAutoencoder(X_train.shape[1], bottleneck).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.MSELoss()

    train_loader = DataLoader(TensorDataset(torch.from_numpy(X_train)), batch_size=batch_size, shuffle=True)
    X_val_t = torch.from_numpy(X_val).to(device)
    X_test_t = torch.from_numpy(X_test).to(device)

    train_losses: list[float] = []
    val_losses: list[float] = []
    best_val_loss = float("inf")
    best_epoch = 0
    best_state = None

    t0 = time.perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        running = 0.0
        count = 0
        for (batch_x,) in train_loader:
            batch_x = batch_x.to(device)
            optimizer.zero_grad()
            recon, _ = model(batch_x)
            loss = criterion(recon, batch_x)
            loss.backward()
            optimizer.step()
            running += loss.item() * len(batch_x)
            count += len(batch_x)
        train_loss = running / max(count, 1)

        model.eval()
        with torch.no_grad():
            val_recon, _ = model(X_val_t)
            val_loss = criterion(val_recon, X_val_t).item()

        train_losses.append(float(train_loss))
        val_losses.append(float(val_loss))
        if val_loss < best_val_loss:
            best_val_loss = float(val_loss)
            best_epoch = epoch
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    train_seconds = time.perf_counter() - t0
    assert best_state is not None
    model.load_state_dict(best_state)
    torch.save(best_state, OUTPUT_DIR / f"digits_ae_b{bottleneck}.pt")

    # Single held-out test evaluation using the validation-selected checkpoint
    model.eval()
    t_inf0 = time.perf_counter()
    with torch.no_grad():
        test_recon, _ = model(X_test_t)
    inf_ms_per_sample = ((time.perf_counter() - t_inf0) * 1000.0) / max(len(X_test), 1)
    test_recon_np = test_recon.cpu().numpy()

    test_mse = float(np.mean((X_test - test_recon_np) ** 2))
    test_mae = float(np.mean(np.abs(X_test - test_recon_np)))
    param_count = int(sum(p.numel() for p in model.parameters()))

    return {
        "bottleneck_size": bottleneck,
        "parameter_count": param_count,
        "best_epoch": best_epoch,
        "best_val_mse": best_val_loss,
        "test_mse": test_mse,
        "test_mae": test_mae,
        "train_seconds": round(train_seconds, 4),
        "inference_ms_per_sample": round(inf_ms_per_sample, 6),
        "train_losses": train_losses,
        "val_losses": val_losses,
        "sample_reconstructions": test_recon_np[:8],
    }


def save_plots(results: list[dict], X_test: np.ndarray) -> None:
    REPORT_FIGS.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Loss curves
    fig, axes = plt.subplots(1, len(results), figsize=(14, 4), sharey=True)
    for ax, res in zip(axes, results):
        epochs = range(1, len(res["train_losses"]) + 1)
        ax.plot(epochs, res["train_losses"], label="Train MSE")
        ax.plot(epochs, res["val_losses"], label="Validation MSE")
        ax.axvline(res["best_epoch"], color="gray", linestyle="--", linewidth=1, label=f"Best epoch ({res['best_epoch']})")
        ax.set_title(f"Bottleneck = {res['bottleneck_size']}")
        ax.set_xlabel("Epoch")
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Reconstruction MSE")
    axes[0].legend()
    fig.suptitle("Phase 1: Autoencoder Train vs. Validation Loss (Digits Exercise)")
    fig.tight_layout()
    fig.savefig(REPORT_FIGS / "phase1_loss_curves.png", dpi=140)
    plt.close(fig)

    # 2. Reconstruction grid
    side = int(np.sqrt(X_test.shape[1]))
    if side * side == X_test.shape[1]:
        n_show = 8
        fig, axes = plt.subplots(1 + len(results), n_show, figsize=(12, 6))
        for j in range(n_show):
            axes[0, j].imshow(X_test[j].reshape(side, side), cmap="gray")
            axes[0, j].axis("off")
            if j == 0:
                axes[0, j].set_title("Orig", fontsize=9)
        for i, res in enumerate(results, start=1):
            for j in range(n_show):
                axes[i, j].imshow(res["sample_reconstructions"][j].reshape(side, side), cmap="gray")
                axes[i, j].axis("off")
                if j == 0:
                    axes[i, j].set_title(f"b={res['bottleneck_size']}", fontsize=9)
        fig.suptitle("Phase 1: Held-Out Test Reconstructions by Bottleneck Size")
        fig.tight_layout()
        fig.savefig(REPORT_FIGS / "phase1_reconstructions.png", dpi=140)
        plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 1 digits autoencoder experiment.")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--allow-sklearn-fallback", action="store_true")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_EVAL.parent.mkdir(parents=True, exist_ok=True)

    X, y, source, inspection = load_or_prepare_dataset(args.allow_sklearn_fallback)

    # Strict 70 / 15 / 15 split
    stratify_y = y if len(np.unique(y)) > 1 else None
    X_train, X_temp, _, y_temp = train_test_split(X, y, test_size=0.30, random_state=args.seed, stratify=stratify_y)
    stratify_temp = y_temp if stratify_y is not None else None
    X_val, X_test = train_test_split(X_temp, test_size=0.50, random_state=args.seed, stratify=stratify_temp)

    # Fit scaling strictly on train partition
    train_max = float(max(X_train.max(), 1e-8))
    X_train_s = (X_train / train_max).astype(np.float32)
    X_val_s = np.clip(X_val / train_max, 0.0, 1.0).astype(np.float32)
    X_test_s = np.clip(X_test / train_max, 0.0, 1.0).astype(np.float32)

    results = []
    for b in (2, 8, 16):
        res = train_one_bottleneck(b, X_train_s, X_val_s, X_test_s, args.epochs, args.batch_size, args.lr, args.seed)
        results.append(res)

    save_plots(results, X_test_s)

    summary = {
        "experiment_group": "phase1_digits_autoencoder",
        "disclaimer": "Handwritten digit images are an educational foundation exercise, not cybersecurity data.",
        "dataset_source": source,
        "dataset_inspection": inspection,
        "splits": {"train": len(X_train), "validation": len(X_val), "test": len(X_test)},
        "config": {
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "learning_rate": args.lr,
            "seed": args.seed,
            "bottlenecks": [2, 8, 16],
        },
        "package_versions": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "numpy": np.__version__,
        },
        "runs": [
            {k: v for k, v in r.items() if k not in {"sample_reconstructions"}}
            for r in results
        ],
    }

    with (OUTPUT_DIR / "metrics.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    with REPORT_EVAL.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"Saved Phase 1 evaluation to {REPORT_EVAL}")
    for r in summary["runs"]:
        print(
            f"  bottleneck={r['bottleneck_size']:2d} | params={r['parameter_count']:5d} | "
            f"best_val_mse={r['best_val_mse']:.5f} | test_mse={r['test_mse']:.5f} | "
            f"train_s={r['train_seconds']:.2f}"
        )


if __name__ == "__main__":
    main()
