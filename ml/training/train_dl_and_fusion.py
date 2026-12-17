"""Train Character-Level Deep Learning (CharCNN-BiLSTM) and Hybrid Fusion Meta-Model.

Also runs full experimental evaluation, ablation study, ROC/PR curves,
temporal holdout evaluation, and error analysis.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    auc,
    precision_recall_curve,
    roc_curve,
)
from torch.utils.data import DataLoader, TensorDataset

from ml.feature_extraction.lexical import extract_lexical_dataframe
from ml.training.char_cnn import CharCNNBiLSTM, encode_urls
from ml.training.train_classical import compute_metrics

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("train_dl_and_fusion")

BASE_DIR = Path(__file__).resolve().parents[1]
PROC_DIR = BASE_DIR / "datasets" / "processed"
SAVED_DIR = BASE_DIR / "saved_models"
METRICS_DIR = BASE_DIR.parent / "research" / "metrics"
PLOTS_DIR = BASE_DIR.parent / "research" / "plots"


def get_device() -> torch.device:
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def predict_dl(model: nn.Module, urls: list[str] | pd.Series, device: torch.device, batch_size: int = 512) -> np.ndarray:
    model.eval()
    tokens = encode_urls(urls)
    probs: list[np.ndarray] = []
    with torch.no_grad():
        for i in range(0, len(tokens), batch_size):
            batch = tokens[i : i + batch_size].to(device)
            logits = model(batch)
            p = torch.sigmoid(logits).cpu().numpy()
            probs.append(p)
    return np.concatenate(probs, axis=0)


def build_fusion_features(ml_prob: np.ndarray, dl_prob: np.ndarray) -> np.ndarray:
    return np.column_stack([
        ml_prob,
        dl_prob,
        ml_prob * dl_prob,
        np.abs(ml_prob - dl_prob),
    ])


def train_char_dl(
    df_train: pd.DataFrame,
    df_val: pd.DataFrame,
    epochs: int = 8,
    batch_size: int = 256,
    lr: float = 1e-3,
) -> tuple[CharCNNBiLSTM, dict[str, Any]]:
    device = get_device()
    logger.info("Training CharCNN-BiLSTM on device=%s ...", device)

    X_tr = encode_urls(df_train["url"])
    y_tr = torch.tensor(df_train["label"].to_numpy(dtype=np.float32))
    X_va = encode_urls(df_val["url"])
    y_va = df_val["label"].to_numpy(dtype=np.int64)

    n_neg = float((y_tr == 0).sum())
    n_pos = float((y_tr == 1).sum())
    pos_weight = torch.tensor([n_neg / max(1.0, n_pos)], device=device)

    train_loader = DataLoader(TensorDataset(X_tr, y_tr), batch_size=batch_size, shuffle=True)

    model = CharCNNBiLSTM().to(device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)

    best_val_f1 = -1.0
    best_state = None
    history: list[dict[str, float]] = []

    t0 = time.perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for bx, by in train_loader:
            bx, by = bx.to(device), by.to(device)
            optimizer.zero_grad()
            logits = model(bx)
            loss = criterion(logits, by)
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item()) * len(bx)

        val_prob = predict_dl(model, df_val["url"], device)
        val_m = compute_metrics(y_va, val_prob)
        avg_loss = total_loss / len(X_tr)
        history.append({
            "epoch": epoch,
            "train_loss": round(avg_loss, 4),
            "val_f1": round(val_m["f1_score"], 4),
            "val_roc_auc": round(val_m["roc_auc"], 4),
        })
        logger.info(
            "Epoch %d/%d -> loss=%.4f, val_f1=%.4f, val_roc_auc=%.4f",
            epoch, epochs, avg_loss, val_m["f1_score"], val_m["roc_auc"],
        )
        if val_m["f1_score"] > best_val_f1:
            best_val_f1 = val_m["f1_score"]
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

    train_time = time.perf_counter() - t0
    if best_state is not None:
        model.load_state_dict(best_state)
    model = model.to(torch.device("cpu"))
    torch.save(model.state_dict(), SAVED_DIR / "char_cnn_bilstm.pt")

    return model, {"train_time_sec": round(train_time, 3), "history": history}


def downsample_curve(x: np.ndarray, y: np.ndarray, max_points: int = 80) -> list[dict[str, float]]:
    if len(x) > max_points:
        idx = np.linspace(0, len(x) - 1, max_points, dtype=int)
        x, y = x[idx], y[idx]
    return [{"x": round(float(xi), 4), "y": round(float(yi), 4)} for xi, yi in zip(x, y)]


def generate_plots(curves: dict[str, Any], ablation: dict[str, Any]) -> None:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. ROC Curves
    plt.figure(figsize=(7, 5))
    for name, c in curves.items():
        plt.plot(c["roc_fpr"], c["roc_tpr"], label=f"{name} (AUC={c['roc_auc']:.4f})")
    plt.plot([0, 1], [0, 1], "k--", alpha=0.4)
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("ROC Curves — Unseen-Domain Test Set")
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "roc_curve.png", dpi=150)
    plt.close()

    # 2. PR Curves
    plt.figure(figsize=(7, 5))
    for name, c in curves.items():
        plt.plot(c["pr_recall"], c["pr_precision"], label=f"{name} (AP={c['pr_auc']:.4f})")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("Precision-Recall Curves — Unseen-Domain Test Set")
    plt.legend(loc="lower left")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "pr_curve.png", dpi=150)
    plt.close()

    # 3. Ablation Bar Chart
    names = list(ablation.keys())
    f1s = [ablation[n]["f1_score"] for n in names]
    recalls = [ablation[n]["recall"] for n in names]
    x = np.arange(len(names))
    w = 0.35
    plt.figure(figsize=(8, 5))
    plt.bar(x - w / 2, f1s, width=w, label="F1-Score")
    plt.bar(x + w / 2, recalls, width=w, label="Phishing Recall")
    plt.xticks(x, names, rotation=15)
    plt.ylim(0.5, 1.02)
    plt.ylabel("Score")
    plt.title("Ablation Study: Lexical ML vs Char-DL vs Hybrid Fusion")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "ablation_study.png", dpi=150)
    plt.close()


def main() -> None:
    SAVED_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)

    df_train = pd.read_parquet(PROC_DIR / "train.parquet")
    df_val = pd.read_parquet(PROC_DIR / "val.parquet")
    df_test = pd.read_parquet(PROC_DIR / "test.parquet")
    df_temporal = pd.read_parquet(PROC_DIR / "temporal_test.parquet")

    # 1. Train CharCNN-BiLSTM
    dl_model, dl_train_info = train_char_dl(df_train, df_val, epochs=4, batch_size=512)

    # 2. Load best classical model
    best_meta = json.loads((SAVED_DIR / "best_classical_meta.json").read_text(encoding="utf-8"))
    best_ml_name = best_meta["best_model"]
    ml_model = joblib.load(SAVED_DIR / f"{best_ml_name}.joblib")

    X_val_lex = extract_lexical_dataframe(df_val["url"])
    X_test_lex = extract_lexical_dataframe(df_test["url"])
    X_temp_lex = extract_lexical_dataframe(df_temporal["url"])

    y_val = df_val["label"].to_numpy(dtype=np.int64)
    y_test = df_test["label"].to_numpy(dtype=np.int64)
    y_temp = df_temporal["label"].to_numpy(dtype=np.int64)

    val_ml_prob = ml_model.predict_proba(X_val_lex)[:, 1]
    val_dl_prob = predict_dl(dl_model, df_val["url"], torch.device("cpu"))

    # 3. Fit Validation-Tuned Hybrid Fusion Meta-Model
    fusion_meta = LogisticRegression(class_weight="balanced", max_iter=500, random_state=42)
    fusion_meta.fit(build_fusion_features(val_ml_prob, val_dl_prob), y_val)
    joblib.dump(fusion_meta, SAVED_DIR / "hybrid_fusion.joblib")

    # 4. Evaluate on Unseen-Domain Test Set + measure inference latency
    t0 = time.perf_counter()
    test_ml_prob = ml_model.predict_proba(X_test_lex)[:, 1]
    ml_lat = ((time.perf_counter() - t0) / len(df_test)) * 1000.0

    t0 = time.perf_counter()
    test_dl_prob = predict_dl(dl_model, df_test["url"], torch.device("cpu"))
    dl_lat = ((time.perf_counter() - t0) / len(df_test)) * 1000.0

    t0 = time.perf_counter()
    test_hyb_prob = fusion_meta.predict_proba(build_fusion_features(test_ml_prob, test_dl_prob))[:, 1]
    hyb_lat = ml_lat + dl_lat + ((time.perf_counter() - t0) / len(df_test)) * 1000.0

    # Temporal holdout evaluation
    temp_ml_prob = ml_model.predict_proba(X_temp_lex)[:, 1]
    temp_dl_prob = predict_dl(dl_model, df_temporal["url"], torch.device("cpu"))
    temp_hyb_prob = fusion_meta.predict_proba(build_fusion_features(temp_ml_prob, temp_dl_prob))[:, 1]

    # Curves for frontend & plots
    curves_raw: dict[str, Any] = {}
    curves_json: dict[str, Any] = {}
    for label, prob in [
        (f"Best Classical ({best_ml_name})", test_ml_prob),
        ("CharCNN-BiLSTM", test_dl_prob),
        ("Hybrid Fusion", test_hyb_prob),
    ]:
        fpr, tpr, _ = roc_curve(y_test, prob)
        prec, rec, _ = precision_recall_curve(y_test, prob)
        curves_raw[label] = {
            "roc_fpr": fpr,
            "roc_tpr": tpr,
            "roc_auc": auc(fpr, tpr),
            "pr_precision": prec,
            "pr_recall": rec,
            "pr_auc": auc(rec, prec),
        }
        curves_json[label] = {
            "roc_curve": downsample_curve(fpr, tpr),
            "pr_curve": downsample_curve(rec, prec),
        }

    ablation_test = {
        f"lexical_{best_ml_name}": {**compute_metrics(y_test, test_ml_prob), "inference_latency_ms": round(ml_lat, 4)},
        "char_cnn_bilstm": {**compute_metrics(y_test, test_dl_prob), "inference_latency_ms": round(dl_lat, 4)},
        "hybrid_fusion": {**compute_metrics(y_test, test_hyb_prob), "inference_latency_ms": round(hyb_lat, 4)},
    }

    temporal_eval = {
        f"lexical_{best_ml_name}": compute_metrics(y_temp, temp_ml_prob),
        "char_cnn_bilstm": compute_metrics(y_temp, temp_dl_prob),
        "hybrid_fusion": compute_metrics(y_temp, temp_hyb_prob),
    }

    # Error analysis on test set
    hyb_pred = (test_hyb_prob >= 0.5).astype(int)
    fp_urls = df_test.loc[(hyb_pred == 1) & (y_test == 0), "url"].head(10).tolist()
    fn_urls = df_test.loc[(hyb_pred == 0) & (y_test == 1), "url"].head(10).tolist()

    generate_plots(curves_raw, ablation_test)

    classical_metrics = json.loads((METRICS_DIR / "classical_metrics.json").read_text(encoding="utf-8"))

    full_report = {
        "model_version": "hybrid-v1.0.0",
        "best_classical_model": best_ml_name,
        "classical_comparison": classical_metrics["models"],
        "dl_training_history": dl_train_info,
        "ablation_unseen_domain_test": ablation_test,
        "temporal_holdout_evaluation": temporal_eval,
        "curves": curves_json,
        "error_analysis_samples": {
            "false_positives_count": int(((hyb_pred == 1) & (y_test == 0)).sum()),
            "false_negatives_count": int(((hyb_pred == 0) & (y_test == 1)).sum()),
            "sample_false_positives": fp_urls,
            "sample_false_negatives": fn_urls,
        },
    }
    (METRICS_DIR / "all_models_evaluation.json").write_text(json.dumps(full_report, indent=2), encoding="utf-8")
    logger.info("Full evaluation saved to %s", METRICS_DIR / "all_models_evaluation.json")
    logger.info("Hybrid Test F1=%.4f, Recall=%.4f, ROC-AUC=%.4f",
                ablation_test["hybrid_fusion"]["f1_score"],
                ablation_test["hybrid_fusion"]["recall"],
                ablation_test["hybrid_fusion"]["roc_auc"])


if __name__ == "__main__":
    main()
