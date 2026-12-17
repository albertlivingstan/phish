"""Train and compare 5 classical ML models on lexical URL features."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from xgboost import XGBClassifier

from ml.feature_extraction.lexical import LEXICAL_FEATURE_NAMES, extract_lexical_dataframe

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("train_classical")

BASE_DIR = Path(__file__).resolve().parents[1]
PROC_DIR = BASE_DIR / "datasets" / "processed"
SAVED_DIR = BASE_DIR / "saved_models"
METRICS_DIR = BASE_DIR.parent / "research" / "metrics"


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
        "pr_auc": float(average_precision_score(y_true, y_prob)),
        "fpr": fpr,
        "fnr": fnr,
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def build_models(pos_weight: float) -> dict[str, Any]:
    return {
        "logistic_regression": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)),
        ]),
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=20,
            class_weight="balanced",
            n_jobs=-1,
            random_state=42,
        ),
        "xgboost": XGBClassifier(
            n_estimators=250,
            max_depth=6,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            scale_pos_weight=pos_weight,
            eval_metric="logloss",
            n_jobs=-1,
            random_state=42,
        ),
        "lightgbm": LGBMClassifier(
            n_estimators=250,
            max_depth=8,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            class_weight="balanced",
            n_jobs=-1,
            random_state=42,
            verbose=-1,
        ),
        "svm": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", CalibratedClassifierCV(
                LinearSVC(class_weight="balanced", max_iter=5000, random_state=42),
                cv=3,
            )),
        ]),
    }


def main() -> None:
    SAVED_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)

    df_train = pd.read_parquet(PROC_DIR / "train.parquet")
    df_val = pd.read_parquet(PROC_DIR / "val.parquet")
    df_test = pd.read_parquet(PROC_DIR / "test.parquet")

    logger.info("Extracting lexical features for train=%d, val=%d, test=%d...", len(df_train), len(df_val), len(df_test))
    X_train = extract_lexical_dataframe(df_train["url"])
    y_train = df_train["label"].to_numpy(dtype=np.int64)

    X_val = extract_lexical_dataframe(df_val["url"])
    y_val = df_val["label"].to_numpy(dtype=np.int64)

    X_test = extract_lexical_dataframe(df_test["url"])
    y_test = df_test["label"].to_numpy(dtype=np.int64)

    n_neg = int((y_train == 0).sum())
    n_pos = int((y_train == 1).sum())
    pos_weight = n_neg / max(1, n_pos)

    models = build_models(pos_weight)
    results: dict[str, Any] = {}
    best_name = ""
    best_val_f1 = -1.0

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    for name, model in models.items():
        logger.info("Training %s...", name)
        t0 = time.perf_counter()
        cv_scores = []
        for tr_idx, va_idx in cv.split(X_train, y_train):
            fold_model = clone(model)
            fold_model.fit(X_train.iloc[tr_idx], y_train[tr_idx])
            fold_pred = (fold_model.predict_proba(X_train.iloc[va_idx])[:, 1] >= 0.5).astype(int)
            cv_scores.append(float(f1_score(y_train[va_idx], fold_pred, zero_division=0)))
        model.fit(X_train, y_train)
        train_time = time.perf_counter() - t0

        t_inf0 = time.perf_counter()
        val_prob = model.predict_proba(X_val)[:, 1]
        test_prob = model.predict_proba(X_test)[:, 1]
        inf_ms = ((time.perf_counter() - t_inf0) / (len(X_val) + len(X_test))) * 1000.0

        val_metrics = compute_metrics(y_val, val_prob)
        test_metrics = compute_metrics(y_test, test_prob)

        results[name] = {
            "cv_f1_mean": float(np.mean(cv_scores)),
            "cv_f1_std": float(np.std(cv_scores)),
            "train_time_sec": round(train_time, 3),
            "inference_latency_ms": round(inf_ms, 4),
            "val": val_metrics,
            "test": test_metrics,
        }

        joblib.dump(model, SAVED_DIR / f"{name}.joblib")
        logger.info(
            "%s -> Val F1=%.4f, Test F1=%.4f, Test Recall=%.4f, Test ROC-AUC=%.4f",
            name,
            val_metrics["f1_score"],
            test_metrics["f1_score"],
            test_metrics["recall"],
            test_metrics["roc_auc"],
        )

        if val_metrics["f1_score"] > best_val_f1:
            best_val_f1 = val_metrics["f1_score"]
            best_name = name

    # Save background sample for SHAP/LIME explainability
    bg_sample = X_train.sample(n=min(200, len(X_train)), random_state=42)
    bg_sample.to_parquet(SAVED_DIR / "shap_background.parquet", index=False)

    summary = {
        "best_classical_model": best_name,
        "feature_names": LEXICAL_FEATURE_NAMES,
        "models": results,
    }
    (METRICS_DIR / "classical_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (SAVED_DIR / "best_classical_meta.json").write_text(
        json.dumps({"best_model": best_name, "feature_names": LEXICAL_FEATURE_NAMES}, indent=2),
        encoding="utf-8",
    )
    logger.info("Best classical model selected on validation F1: %s (%.4f)", best_name, best_val_f1)


if __name__ == "__main__":
    main()
